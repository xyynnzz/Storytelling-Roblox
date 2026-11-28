"""Cinematic Camera Director V11. Compiles scene cues into random-access camera shots."""
from bisect import bisect_right
from dataclasses import dataclass, field, replace
from functools import lru_cache
from math import hypot, isfinite, pi, sin

from camera_geometry import Box, actor_box, bound_camera, framing, interpolate_camera, overlap_face, project_box, prop_box
from camera_transitions import KINDS, transition
from living import BOUNDS
from stik import Cam, Canvas, clamp, e_in, e_io, e_out, lerp


SHOTS = {
    "extreme_wide": ("body", .40), "establishing": ("body", .54), "wide": ("body", .72),
    "full_body": ("body", .98), "medium": ("waist", .92), "medium_close_up": ("chest", .96),
    "close_up": ("head", .97), "extreme_close_up": ("eyes", .81),
    "two_shot": ("waist", .83), "group_shot": ("body", .83), "reaction": ("head", .92),
    "over_the_shoulder": ("chest", .87), "point_of_view": ("body", .80),
    "insert": ("object", .73), "detail": ("object", .93),
    "low_angle": ("body", .83), "high_angle": ("body", .77), "dutch_angle": ("waist", .76),
}
MOVES = {"hold", "pan", "tilt", "tracking", "follow", "dolly_in", "dolly_out", "push_in",
         "pull_back", "zoom", "shake", "roll", "character_focus", "object_focus",
         "group_tracking", "dynamic_reframing", "punchline_zoom"}
EASINGS = {"smooth": e_io, "ease_in": e_in, "ease_out": e_out, "linear": lambda t: clamp(t)}
GENRES = {"comedy", "horror", "adventure", "drama", "daily_life"}
MOTIVE = {
    "establish": "Orientasikan penonton sebelum berpindah ke detail.",
    "action": "Ikuti perpindahan dan sisakan ruang ke arah gerak.",
    "reveal": "Buka konteks ruang setelah perubahan dalam cerita.",
    "object": "Perlihatkan benda yang mengubah perhatian tokoh.",
    "reaction": "Beri waktu membaca respons pendengar.",
    "punchline": "Tahan ekspresi sebelum berpindah ke beat berikutnya.",
    "emotion": "Dekatkan penonton ke perubahan ekspresi.",
    "suspense": "Sisakan ruang kosong dan dekatkan kamera perlahan.",
    "dialogue": "Jaga giliran bicara dan posisi layar pasangan dialog.",
}
POV_TYPES = {"point_of_view", "over_the_shoulder"}


@dataclass(frozen=True)
class Shot:
    id: str
    start: float
    end: float
    type: str
    targets: tuple
    movement: dict
    easing: str
    focus: dict
    transition: dict
    reason: str
    position: tuple | None = None
    zoom: float | None = None
    foreground: str | None = None
    offset: tuple = (0., 0.)
    locked: bool = False
    keyframes: tuple = field(default_factory=tuple)


@dataclass
class View:
    camera: Cam
    shot: Shot
    focus: dict


def numeric(value, low, high, name):
    if isinstance(value, bool) or not isinstance(value, (int,float)) or not isfinite(value) or not low <= value <= high:
        raise ValueError(f"{name} harus berupa angka {low}–{high}")
    return float(value)


def vector(value, size, low, high, name):
    if not isinstance(value, (list,tuple)) or len(value) != size:
        raise ValueError(f"{name} memerlukan {size} angka")
    return tuple(numeric(v,low,high,name) for v in value)


def transition_spec(value, limit=2.):
    spec = {"type":value} if isinstance(value,str) else dict(value or {})
    kind = spec.setdefault("type","hard_cut")
    if kind not in KINDS:
        raise ValueError(f"transisi kamera tidak dikenal: {kind}")
    default = 0. if kind in ("hard_cut","match_cut") else .55
    spec["duration"] = numeric(spec.get("duration",default),0,min(2.,limit),"durasi transisi")
    if kind in ("hard_cut", "match_cut"):
        spec["duration"] = 0.
    if "anchor" in spec:
        spec["anchor"] = vector(spec["anchor"],2,0,1,"anchor transisi")
    if "color" in spec:
        spec["color"] = tuple(int(v) for v in vector(spec["color"],3,0,255,"warna transisi"))
    if "intensity" in spec:
        spec["intensity"] = numeric(spec["intensity"],0,3,"intensitas transisi")
    return spec


class CinematicCamera:
    def __init__(self, scene, config):
        self.scene = scene
        self.config = config
        self.actors = tuple(scene.by_id)
        self.props = {p["id"]: p for p in scene.props if "id" in p}
        self.items = scene.director.items if scene.director else {}
        self.ids = set(self.actors) | set(self.props) | set(self.items)
        world_bounds = BOUNDS.get(scene.world_name,(-3200,3200,-1700,1300)) if scene.living else (-3200,3200,-1700,1300)
        self.bounds = vector(config.get("bounds",world_bounds),4,-40000,40000,"bounds")
        if len(self.bounds) != 4 or self.bounds[0] >= self.bounds[1] or self.bounds[2] >= self.bounds[3]:
            raise ValueError("batas kamera tidak valid")
        self.genre = config.get("genre",scene.s.get("genre","daily_life"))
        if self.genre not in GENRES:
            raise ValueError(f"genre kamera tidak dikenal: {self.genre}")
        self.portrait = scene.H > scene.W
        self.scene_transition = transition_spec(config["scene_transition"]) if "scene_transition" in config else None
        self.foreground = set(config.get("foreground",[]))
        self.foreground.update(name for name,p in self.props.items() if p.get("lapis") == "foreground")
        if not self.foreground <= set(self.props):
            raise ValueError("ID foreground harus merujuk ke benda adegan yang tidak dikelola")
        self.effects = config.get("depth",True)
        self.fade_out = numeric(config.get("fade_out",0),0,scene.dur,"fade_out")
        self.pin = {}
        self.atmosphere = numeric(config.get("atmosphere",0.),0,.35,"atmosphere") if self.effects else 0.
        self.depth = numeric(config.get("intensity",1),0,2,"intensitas depth") if self.effects else 0.
        self.neg_space = numeric(config.get("negative_space",.09),0,.20,"negative_space")
        self.dialogue = self.speaker_windows(config.get("dialogue", []), config.get("audio_dialogue_authoritative", False))
        rows = config.get("shots")
        self.shots = self.compile(rows if rows is not None else self.automatic())
        self.starts = [s.start for s in self.shots]
        self.align_matches()
        if rows is None:
            self.correct_edit_jumps()
        self.flags = self.audit()

    def timestamp(self, value):
        if not isinstance(value,(str,int,float,dict)) or isinstance(value,bool):
            raise ValueError("timestamp perlu detik atau cue kata")
        if isinstance(value,dict) and not ("t" in value or "kata" in value):
            raise ValueError("timestamp perlu t atau kata")
        return numeric(self.scene.when(value),0,self.scene.dur,"waktu kamera")

    def speaker_windows(self, declared, authoritative=False):
        sc = self.scene
        rows = []
        for cue in declared if authoritative else [*sc.s.get("interaksi", []), *declared]:
            if cue.get("aksi") != "bicara" and "speaker" not in cue:
                continue
            who = cue.get("speaker",cue.get("tokoh"))
            if who not in self.actors:
                raise ValueError(f"pembicara {who} tidak ada di adegan")
            a = sc.when(cue.get("start",cue))
            b = sc.when(cue["end"]) if "end" in cue else sc.when_end(cue,"sampai",a+cue.get("durasi",1.8))
            if b <= a:
                raise ValueError("timestamp dialog harus berurutan")
            if a >= sc.dur or b <= 0:
                continue
            rows.append((max(0.,a),min(sc.dur,b),who,cue.get("emotion",cue.get("ekspresi","")),
                         bool(cue.get("important",cue.get("penting",False)))))
        if authoritative:
            return sorted(rows)
        explicit = {row[2] for row in rows}
        for b in sc.balon:
            who = b.get("oleh")
            if who not in self.actors or who in explicit:
                continue
            a = sc.when(b)
            end = min(sc.dur, sc.when_end(b,"sampai",a+2.5))
            if end > a:
                rows.append((max(0.,a),end,who,"",False))
        for who in self.actors:
            if any(r[2] == who for r in rows):
                continue
            actor = sc.by_id[who]
            candidates = list(actor.talk_win)
            toggles = [(k["t"],k["bicara"]) for k in actor.keys if type(k.get("bicara")) is bool]
            for i,(a,active) in enumerate(toggles):
                if active:
                    candidates.append((a,toggles[i+1][0] if i+1 < len(toggles) else sc.dur))
            for a,b in candidates:
                if min(b,sc.dur) > max(a,0.):
                    rows.append((max(a,0.),min(b,sc.dur),who,"",False))
        # Coalesce back-to-back lines with the same speaker before coverage selection.
        merged = []
        for a,b,who,emotion,important in sorted(set(rows)):
            if (merged and merged[-1][2] == who and a <= merged[-1][1]+.48
                    and (not important or merged[-1][4])):
                p = merged.pop()
                merged.append((p[0],max(b,p[1]),who,emotion or p[3],important or p[4]))
            else:
                merged.append((a,b,who,emotion,important))
        return merged

    def type_for(self, kind, targets):
        many = len(targets)
        if kind == "establish":
            return ("extreme_wide" if self.genre == "adventure" else "establishing"), "hold"
        if kind == "action":
            return ("wide" if self.genre == "adventure" else "full_body"), ("group_tracking" if many > 1 else "tracking")
        if kind == "reveal":
            return ("group_shot" if many > 2 else "two_shot" if many == 2 else "wide"), "pull_back"
        if kind == "object":
            return ("detail" if self.genre == "horror" else "insert"), "object_focus"
        if kind in ("reaction","punchline"):
            return "reaction", ("punchline_zoom" if kind == "punchline" else "hold")
        if kind == "emotion":
            return "close_up", "push_in"
        if kind == "suspense":
            return "medium_close_up", "push_in"
        return ("group_shot" if many > 2 else "two_shot" if many == 2 else "medium"), "dynamic_reframing"

    def automatic(self):
        sc = self.scene
        minimum = numeric(self.config.get("minimum_hold",1.65),.7,5,"minimum_hold")
        ids = [name for name in self.actors if sc.by_id[name].visible(0.)] or list(self.actors)
        opening, motion = self.type_for("establish", ids)
        opening = "two_shot" if len(ids) == 2 and self.genre in ("comedy","drama","daily_life") else opening
        selected = [dict(start=0.,type=opening,targets=ids,movement=motion,reason=MOTIVE["establish"])]
        explicit = []
        for beat in self.config.get("beats",[]):
            if not ("t" in beat or "kata" in beat or "start" in beat):
                raise ValueError("beat kamera perlu waktu")
            start = self.timestamp(beat.get("start",beat))
            kind = beat.get("kind","dialogue")
            if kind not in MOTIVE:
                raise ValueError(f"beat kamera tidak dikenal: {kind}")
            targets = beat.get("targets",ids)
            style,movement = self.type_for(kind,targets)
            row = dict(beat,start=start,type=beat.get("type",style), targets=targets,
                       movement=beat.get("movement",movement),reason=beat.get("reason",MOTIVE[kind]))
            explicit.append(row)
            if "until" in beat:
                end = self.timestamp(beat["until"])
                if end <= start:
                    raise ValueError("until harus sesudah beat")
                if not any(abs(window[0]-end) <= .55 for window in self.dialogue):
                    cover,move = self.type_for("dialogue",ids)
                    explicit.append(dict(start=end,type=cover,targets=ids,movement=move,reason="Kembali ke konteks adegan."))
        cues = [(r["start"],2,r) for r in explicit]
        for i,(a,b,who,emo,importance) in enumerate(self.dialogue):
            if b-a < .95 or any(abs(r["start"]-a) < .55 or "until" in r and r["start"] < a < self.timestamp(r["until"]) for r in explicit):
                continue
            participants = [name for name in ids if sc.by_id[name].visible(a)] or [who]
            others = [name for name in participants if name != who]
            targets, movement, foreground = [who], "character_focus", None
            strong = importance or emo in ("sedih","panik","terpana","marah","cemas")
            if len(participants) >= 3 and (self.genre == "daily_life" or i == 0):
                targets = participants
                shot, movement = ("group_shot","group_tracking") if i == 0 else ("wide","dynamic_reframing")
            elif strong:
                shot, movement = "close_up", ("push_in" if self.genre in ("drama","horror") else "hold")
            elif others and i % 3 == 1 and self.genre in ("comedy","daily_life"):
                shot, foreground = "over_the_shoulder", others[0]
            else:
                shot = "medium_close_up" if len(participants) > 1 else "medium"
            cues.append((a,1.5 if importance else 1,dict(start=a,type=shot,targets=targets,foreground=foreground,
                                  movement=movement,reason=MOTIVE["dialogue"])))
            next_line = self.dialogue[i+1][0] if i+1 < len(self.dialogue) else sc.dur
            if others and strong and next_line-b >= minimum and self.genre in ("comedy","drama"):
                cues.append((b,0,dict(start=b,type="reaction",targets=others[:1],movement="hold",reason=MOTIVE["reaction"])))
        if not cues and sc.dur >= 2*minimum and ids:
            a = sc.dur*.35
            script = str(sc.s.get("narasi","")).lower()
            active = [name for name in ids if sc.by_id[name].moves]
            words = sc.s.get("emosi","")
            kind = ("suspense" if self.genre == "horror" else "action" if active or any(v in script for v in ("berlari","melompat","menaiki"))
                    else "emotion" if self.genre == "drama" or words in ("sedih","cemas") else "dialogue")
            pool = (active or ids) if kind in ("action","dialogue") else ids[:1]
            style,move = self.type_for(kind,pool)
            cues.append((a,0,dict(start=a,type=style,targets=pool,movement=move,reason=MOTIVE[kind])))
        for at,priority,row in sorted(cues,key=lambda c:(c[0],-c[1])):
            space = .78 if priority == 2 else min(1.37,minimum) if priority == 1.5 else minimum
            if at-selected[-1]["start"] < space or sc.dur-at < .72:
                continue
            old = selected[-1]
            if priority < 2 and old["type"] == row["type"] and old["targets"] == row["targets"]:
                continue
            selected.append(row)
        return [dict(row,end=selected[i+1]["start"] if i+1 < len(selected) else sc.dur) for i,row in enumerate(selected)]

    def compile(self, rows):
        if not isinstance(rows,list) or not rows:
            raise ValueError("shots harus berupa daftar yang berisi shot")
        cursor, shots, ids = 0., [], set()
        for i,row in enumerate(rows,1):
            start,end = self.timestamp(row["start"]),self.timestamp(row["end"])
            if abs(start-cursor) > 1e-5 or end <= start:
                raise ValueError("shot harus berurutan, tanpa celah atau tumpang tindih, mulai dari 0")
            cursor = end
            name = str(row.get("id",f"S{self.scene.idx+1:02d}-{i:02d}"))
            kind = row["type"]
            if name in ids or kind not in SHOTS:
                raise ValueError(f"ID ganda atau jenis shot tidak dikenal: {name} ({kind})")
            ids.add(name)
            targets = self.validate_ids(row.get("targets",[]))
            foreground = row.get("foreground")
            if foreground is not None and foreground not in self.actors:
                raise ValueError(f"foreground OTS bukan aktor adegan: {foreground}")
            move = row.get("movement","hold")
            move = {"type":move} if isinstance(move,str) else dict(move)
            style = move.setdefault("type","hold")
            ease = row.get("easing", "smooth")
            if style not in MOVES or ease not in EASINGS:
                raise ValueError(f"gerakan/easing kamera tidak dikenal: {style}/{ease}")
            move["duration"] = numeric(move.get("duration",end-start),.03,max(2* self.scene.dur,.03),"durasi gerak")
            move["speed"] = numeric(move.get("speed",1),.05,12,"kecepatan gerak")
            move["intensity"] = numeric(move.get("intensity",1),0,5,"intensitas gerak")
            if "to" in move:
                move["to"] = self.pose_options(move["to"])
            for key in ("from","target"):
                if key in move:
                    move[key] = self.validate_ids(move[key])
            focus = row.get("focus",{})
            focus = {"targets":focus} if isinstance(focus,(str,list)) else dict(focus)
            focus["targets"] = self.validate_ids(focus.get("targets",targets))
            focus["blur"] = numeric(focus.get("blur", self.default_blur(kind)),0,13,"blur")
            if "blur_from" in focus:
                focus["blur_from"] = numeric(focus["blur_from"],0,13,"blur_from")
            tr = transition_spec(row.get("transition"),(end-start)*.8)
            offset = vector(row.get("offset",(0,0)),2,-.5,.5,"offset")
            pos = vector(row["position"],2,-40000,40000,"position") if "position" in row else None
            zoom = numeric(row["zoom"],.07,35,"zoom") if "zoom" in row else None
            frames = []
            for kf in row.get("keyframes",[]):
                at = numeric(kf["time"],0,end-start,"waktu keyframe")
                if frames and at <= frames[-1][0]:
                    raise ValueError("waktu keyframe harus naik")
                frames.append((at,self.pose_options(kf)))
            reason = row.get("reason","Override shot sesuai pementasan.")
            if not isinstance(reason,str) or not reason.strip():
                raise ValueError("alasan shot diperlukan")
            shots.append(Shot(name,start,end,kind,targets,move,ease,focus,tr,reason,pos,zoom,
                              foreground,offset,bool(row.get("locked",False)), tuple(frames)))
        if abs(cursor-self.scene.dur) > 1e-5:
            raise ValueError("shot terakhir harus berakhir saat adegan berakhir")
        return shots

    def validate_ids(self, value):
        ids = (value,) if isinstance(value,str) else tuple(value)
        if len(set(ids)) != len(ids) or not set(ids) <= self.ids:
            raise ValueError(f"target kamera tidak dikenal atau ganda: {ids}")
        return ids

    @staticmethod
    def pose_options(data):
        values = {}
        for name,low,high in (("x",-40000,40000),("y",-40000,40000),("zoom",.07,35),("roll",-16,16),("blur",0,13)):
            if name in data:
                values[name] = numeric(data[name],low,high,name)
        return values

    def default_blur(self, kind):
        return 2.3 if kind in ("close_up","reaction","insert","detail") else 1.2 if self.genre == "horror" else .0

    @lru_cache(maxsize=192)
    def state(self, who,t):
        return self.scene.by_id[who].state(t)

    @lru_cache(maxsize=128)
    def object_box(self, name, t):
        if name in self.items:
            item = self.items[name]
            placement = item.at(t)
            spec = item.spec
            if placement.owner:
                actor = self.scene.by_id.get(placement.owner)
                if not actor or not actor.visible(t):
                    return None
                c = Canvas(6,6,1,Cam(),1)
                hands = actor.draw_rig(c,t,self.state(actor.id,t))
                x,y = hands["L" if placement.hand == "kiri" else "R"]["pos"]
                dx,dy = spec.get("offset_genggam",(0,0))
                x,y = x+dx,y+dy
            elif placement.world == self.scene.world_name:
                x,y = placement.point
            else:
                return None
            s = spec.get("skala",1)
        else:
            spec = self.props.get(name)
            if not spec:
                return None
            placement = self.scene.prop_position(spec,t)
            if placement is None:
                return None
            x,y,s,_ = placement
        return prop_box(spec,x,y,max(.018,s))

    def subjects(self, shot, t, ids=None, crop=None):
        targets = shot.targets if ids is None else ids
        crop = SHOTS[shot.type][0] if crop is None else crop
        out = {}
        for who in targets:
            a = self.scene.by_id.get(who)
            if a and a.visible(t):
                out[who] = actor_box(a,self.state(who,t),crop)
            elif not a and (box := self.object_box(who,t)):
                out[who] = box
        return out

    def ideal(self, shot, t, ids=None):
        sc = self.scene
        boxes = self.subjects(shot,t,ids)
        base_fill = SHOTS[shot.type][1]
        if not boxes:
            boxes = self.subjects(shot,t,self.actors,"body")
            base_fill = .65
        if not boxes:
            return Cam(*self.config.get("empty_center",(0.,-285.)),.78)
        lead = 0.
        actors = [who for who in boxes if who in self.actors]
        if len(actors) == 1:
            who = actors[0]
            now = self.state(who,t)
            prior = self.state(who,max(0,t-.22))
            future = self.state(who,min(sc.dur,t+.16))
            dx = future["x"]-prior["x"]
            face = now.get("hadap")
            lead = clamp(dx/40,-1,1) if abs(dx)>4 else (1 if face=="kanan" else -1 if face=="kiri" else 0.)
        off = shot.offset
        if self.genre == "horror":
            off = (off[0]+(lead or 1)*self.neg_space,off[1])
        if shot.type in ("over_the_shoulder","point_of_view") and shot.foreground and actors:
            a = self.state(shot.foreground,t)
            b = self.state(actors[0],t)
            # Fixed 2D axis. Keep the observer to its world side of the speaker.
            off = (off[0]+(.09 if a["x"]>b["x"] else -.09),off[1])
        if shot.type == "low_angle":
            off = (off[0],off[1]+.13)
        elif shot.type == "high_angle":
            off = (off[0],off[1]-.15)
        cam = framing(Box.union(list(boxes.values())),sc.W,sc.H,sc.u,base_fill,lead,off,self.portrait)
        cam.r = -7 if shot.type == "dutch_angle" else 0
        return cam

    def shot_at(self,t):
        return self.shots[max(0,bisect_right(self.starts,t)-1)]

    @staticmethod
    def override(cam,data):
        for key in ("x","y","zoom","roll","blur"):
            if key in data:
                setattr(cam,{"zoom":"z","roll":"r"}.get(key,key),data[key])
        return cam

    def sample(self,t,shot=None):
        sc = self.scene
        t = clamp(t,0.,sc.dur)
        shot = shot or self.shot_at(t)
        t = clamp(t,shot.start,shot.end)
        elapsed = t-shot.start
        move = shot.movement
        style = move["type"]
        strength = move["intensity"]
        q = EASINGS[shot.easing](elapsed*move["speed"]/move["duration"])
        start = self.ideal(shot,shot.start)
        focus = {name: 1. for name in shot.focus["targets"]}
        if style in ("tracking","follow","group_tracking","dynamic_reframing"):
            lag = {"tracking":.19,"follow":.35,"group_tracking":.27,"dynamic_reframing":.24}[style] / move["speed"]
            tracking_time = min(t,shot.start+move["duration"])
            current = self.ideal(shot,tracking_time,move.get("target"))
            old = self.ideal(shot,max(shot.start,tracking_time-lag),move.get("target"))
            cam = interpolate_camera(current,old,clamp(.34*strength))
            if style == "follow":
                cam.z = min(start.z,cam.z)
        elif style in ("character_focus","object_focus"):
            to = move.get("target",shot.focus["targets"])
            before = move.get("from",to)
            a,b = self.ideal(shot,shot.start,before),self.ideal(shot,t,to)
            cam = interpolate_camera(a,b,q if before != to else min(1.,elapsed*4))
            focus = {n: lerp(float(n in before),float(n in to),q) for n in set(before)|set(to)}
        else:
            cam = start.copy()
            end = self.ideal(shot,max(shot.start,shot.end-1/sc.fps),move.get("target"))
            if style == "pan":
                cam.x = lerp(start.x,end.x,q*.84*strength)
            elif style == "tilt":
                cam.y = lerp(start.y,end.y,q*.85*strength)
            elif style in ("push_in","dolly_in","punchline_zoom","zoom"):
                add = {"push_in":.17,"dolly_in":.23,"punchline_zoom":.13,"zoom":.25}[style]
                push = e_out(elapsed/.36)*(.65+.35*(1-e_io((elapsed-.9)/1.2))) if style=="punchline_zoom" else q
                if style in ("push_in","dolly_in"):
                    cam = interpolate_camera(start,end,clamp(.48*q))
                cam.z *= 1+add*strength*push
            elif style in ("dolly_out","pull_back"):
                cam = interpolate_camera(start,end,clamp(q*.75))
                cam.z *= 1/(1 + q*strength*(.47 if style=="pull_back" else .30))
            elif style == "roll":
                cam.r = clamp(cam.r + (move.get("to",{}).get("roll",9)-cam.r)*q*strength,-16,16)
            elif style == "shake" and elapsed < move["duration"]:
                p = elapsed/move["duration"]
                envelope = sin(pi*p)**2
                amount = 20*strength/(sc.u*cam.z)
                cam.shk_x = sin(elapsed*53*move["speed"])*amount*envelope
                cam.shk_y = sin(elapsed*41*move["speed"])*amount*.6*envelope
        cam.blur = lerp(shot.focus.get("blur_from",shot.focus["blur"]),shot.focus["blur"],q)*self.depth
        if "to" in move:
            goal = self.override(cam.copy(),move["to"])
            goal.blur *= self.depth if "blur" in move["to"] else 1.
            cam = interpolate_camera(cam,goal,clamp(q*strength))
        if shot.position:
            cam.x,cam.y = shot.position
        if shot.zoom:
            cam.z = shot.zoom
        if shot.keyframes:
            poses = [(0.,cam),*((a,self.override(cam.copy(),data)) for a,data in shot.keyframes)]
            elapsed = max(0.,elapsed)
            for (a,p),(b,next_pose) in zip(poses,poses[1:]):
                if elapsed < b:
                    cam = interpolate_camera(p,next_pose,EASINGS[shot.easing]((elapsed-a)/max(b-a,.001)))
                    break
            else:
                cam = poses[-1][1].copy()
        if not shot.locked:
            self.protect(cam,shot,t)
        if shot.id in self.pin:
            who, anchor = self.pin[shot.id]
            box = self.subjects(shot,t,(who,)).get(who)
            if box:
                amount = 1-e_io(elapsed/.65)
                x,y = box.center
                cam.x = lerp(cam.x,x-(anchor[0]-.5)*sc.W/(sc.u*cam.z),amount)
                cam.y = lerp(cam.y,y-(anchor[1]-.5)*sc.H/(sc.u*cam.z),amount)
        bound_camera(cam,sc.W,sc.H,sc.u,self.bounds)
        if not self.effects:
            cam.blur = 0
        return View(cam,shot,focus)

    def protect(self, cam, shot, t):
        sc = self.scene
        boxes = list(self.subjects(shot,t).values())
        if not boxes:
            return
        bounds = Box.union(boxes)
        # Close crops deliberately prioritize the face. A wide crop protects the full silhouette.
        safe = project_box(cam,sc.W,sc.H,sc.u,bounds)
        side = .095 if self.portrait else .06
        if safe.left >= sc.W*side and safe.right <= sc.W*(1-side) and safe.top >= sc.H*.07 and safe.bottom <= sc.H*.86:
            return
        fix = framing(bounds,sc.W,sc.H,sc.u,.88,portrait=self.portrait)
        if abs(cam.r) > .02:
            fix.z /= 1+abs(cam.r)/30
        cam.z = min(cam.z,fix.z)
        cam.x,cam.y = fix.x,fix.y

    def fog_color(self):
        return (50,67,94) if self.scene.opts.get("waktu")=="malam" else (191,211,222)

    def face_boxes(self, t):
        return [actor_box(self.scene.by_id[n],self.state(n,t),"head") for n in self.actors
                if self.scene.by_id[n].visible(t)]

    def split_foreground(self,t,cam):
        faces = self.face_boxes(t)
        sc = self.scene
        blocked,near = [],[]
        for name in sorted(self.foreground):
            box = self.object_box(name,t)
            if box:
                (blocked if overlap_face(cam,sc.W,sc.H,sc.u,box,faces,1.15) else near).append(name)
        return blocked,near

    def render(self,t,draw):
        t = clamp(t,0.,self.scene.dur)
        shot = self.shot_at(t)
        idx = self.shots.index(shot)
        for j in range(max(1,idx),min(len(self.shots),idx+2)):
            incoming = self.shots[j]
            spec = incoming.transition
            window = min(spec["duration"], .8*(self.shots[j-1].end-self.shots[j-1].start))
            if window > 0 and abs(t-incoming.start) < window/2:
                before = draw(t,self.sample(t,self.shots[j-1]))
                after = draw(t,self.sample(t,incoming))
                return transition(before,after,(t-incoming.start+window/2)/window,spec)
        result = draw(t,self.sample(t,shot))
        spec = shot.transition
        if idx==0 and spec["type"]=="fade_in" and t<spec["duration"]:
            from PIL import Image
            result = Image.blend(Image.new("RGB",result.size),result,e_io(t/spec["duration"]))
        end_fade = self.fade_out
        if end_fade and t > self.scene.dur-end_fade:
            from PIL import Image
            result = Image.blend(Image.new("RGB",result.size),result,e_io((self.scene.dur-t)/end_fade))
        return result

    def align_matches(self):
        sc = self.scene
        for before, after in zip(self.shots,self.shots[1:]):
            if after.transition["type"] != "match_cut":
                continue
            target = after.transition.get("target")
            names = [n for n in after.targets if n in before.targets]
            target = target or (names[0] if names else None)
            if not target or target not in after.targets:
                continue
            b = self.subjects(before,before.end,(target,)).get(target)
            anchor = after.transition.get("anchor")
            if anchor is None and b:
                cam = self.sample(before.end,before).camera
                projected = project_box(cam,sc.W,sc.H,sc.u,b)
                x, y = projected.center
                anchor = (clamp(x/sc.W,.13,.87),clamp(y/sc.H,.16,.76))
            if anchor:
                self.pin[after.id] = target, anchor

    def edit_delta(self, a, b):
        sc = self.scene
        ratio = max(a.z/b.z,b.z/a.z)
        delta = hypot((b.x-a.x)*sc.u*a.z/sc.W,(b.y-a.y)*sc.u*a.z/sc.H)
        return ratio, delta

    def correct_edit_jumps(self):
        frozen = [self.timestamp(beat.get("start",beat)) for beat in self.config.get("beats",[]) if "transition" in beat]
        for i,(before,after) in enumerate(zip(self.shots,self.shots[1:]),1):
            if (after.transition["type"] != "hard_cut" or after.start in frozen
                    or not set(before.targets)&set(after.targets)):
                continue
            a = self.sample(before.end,before).camera
            b = self.sample(after.start,after).camera
            ratio,delta = self.edit_delta(a,b)
            adjacent = before.targets == after.targets and ratio < 1.22 and .075 < delta < .40
            if adjacent or ratio > 2.6:
                self.shots[i] = replace(after,transition={"type":"cross_dissolve","duration":.31},
                                        reason=after.reason+" Larutkan perubahan framing untuk menjaga kontinuitas.")

    def audit(self):
        sc = self.scene
        warnings = []
        previous = None
        for shot in self.shots:
            if shot.end-shot.start < 1.44:
                warnings.append(f"{shot.id} hold singkat ({shot.end-shot.start:.2f}s)")
            samples = (shot.start+.02,(shot.start+shot.end)/2,shot.end-.02)
            for t in samples:
                view = self.sample(t,shot)
                c = view.camera
                if self.foreground and self.split_foreground(t,c)[0]:
                    warnings.append(f"{shot.id} foreground dipindah ke belakang untuk melindungi wajah")
                boxes = self.subjects(shot,t)
                for who in shot.targets:
                    if who not in boxes:
                        warnings.append(f"{shot.id} target {who} belum terlihat")
                        continue
                    b = project_box(c,sc.W,sc.H,sc.u,boxes[who])
                    if b.left < 0 or b.right > sc.W or b.top < 0 or b.bottom > sc.H:
                        warnings.append(f"{shot.id} {who} keluar area aman gambar")
                visible = [who for who in self.actors if self.scene.by_id[who].visible(t)]
                if shot.type in ("two_shot","over_the_shoulder","reaction") and len(visible)==2:
                    a,b = [self.state(n,t) for n in visible]
                    left,right = (a,b) if a["x"] <= b["x"] else (b,a)
                    if left["hadap"] == "kiri" and right["hadap"] == "kanan":
                        warnings.append(f"{shot.id} eyeline pasangan mengarah ke luar")
            first = self.sample(shot.start,shot).camera
            if shot.locked and shot.position and hypot(first.x-shot.position[0],first.y-shot.position[1])>1:
                warnings.append(f"{shot.id} posisi override dibatasi oleh peta")
            if previous:
                old,last,screen_order = previous
                if set(old.targets)&set(shot.targets):
                    ratio,delta = self.edit_delta(last,first)
                    if ratio > 2.6 and shot.transition["type"] == "hard_cut":
                        warnings.append(f"{shot.id} perubahan zoom besar ({ratio:.1f}×)")
                    if old.targets==shot.targets and shot.transition["type"]=="hard_cut" and ratio<1.22 and .075<delta<.40:
                        warnings.append(f"{shot.id} potensi jump cut pada subjek yang sama")
                    if shot.transition["type"]=="match_cut" and delta>.25:
                        warnings.append(f"{shot.id} match cut perlu penyelarasan anchor")
                now = self.screen_order(shot.start)
                if any(a in now and b in now and now.index(a)>now.index(b)
                       for i,a in enumerate(screen_order) for b in screen_order[i+1:]):
                    warnings.append(f"{shot.id} posisi layar bertukar selama pementasan")
                for who in set(old.targets)&set(shot.targets)&set(self.actors):
                    before = self.state(who,max(0.,shot.start-.08))
                    after = self.state(who,min(sc.dur,shot.start+.08))
                    if before["hadap"] in ("kiri","kanan") and after["hadap"] in ("kiri","kanan") and before["hadap"] != after["hadap"]:
                        warnings.append(f"{shot.id} arah hadap {who} berubah dekat potongan")
            previous = (shot,self.sample(shot.end,shot).camera,self.screen_order(max(shot.start,shot.end-.08)))
        return list(dict.fromkeys(warnings))

    def screen_order(self,t):
        return sorted((who for who in self.actors if self.scene.by_id[who].visible(t)),
                      key=lambda who:self.state(who,t)["x"])

    @staticmethod
    def serial_cam(cam):
        return dict(x=round(cam.x,3),y=round(cam.y,3),zoom=round(cam.z,5),roll=round(cam.r,3),blur=round(cam.blur,3))

    def timeline(self):
        sc = self.scene
        rows = []
        for s in self.shots:
            entry = self.serial_cam(self.sample(s.start,s).camera)
            rows.append(dict(id=s.id,start=round(sc.start+s.start,4),end=round(sc.start+s.end,4),type=s.type,
                             targets=list(s.targets),position=[entry["x"],entry["y"]],zoom=entry["zoom"],movement=s.movement,
                             easing=s.easing,focus=s.focus,transition=s.transition,reason=s.reason,foreground=s.foreground,
                             keyframes=[dict(time=t,**data) for t,data in s.keyframes],
                             samples=[dict(time=round(sc.start+t,4),**self.serial_cam(self.sample(t,s).camera))
                                      for t in (s.start,(s.start+s.end)/2,s.end)]))
        return dict(scene=sc.idx+1,map=sc.world_name,genre=self.genre,shots=rows,warnings=self.flags,
                    dialogue=[dict(start=round(sc.start+a,4),end=round(sc.start+b,4),speaker=n,
                                   emotion=e,important=p) for a,b,n,e,p in self.dialogue])


def scene_continuity(previous, current):
    if previous.world_name != current.world_name:
        return []
    options = current.s.get("kamera",{})
    if options.get("continuity_reset"):
        return []
    warnings = []
    common = [who for who in previous.by_id if who in current.by_id
              and previous.by_id[who].visible(previous.dur-.02) and current.by_id[who].visible(0)]
    for who in common:
        old,new = previous.by_id[who],current.by_id[who]
        tail,head = old.state(previous.dur-.02),new.state(0)
        distance = hypot(tail["x"]-head["x"],tail["y"]-head["y"])
        if distance > 120*max(tail["s"],head["s"]):
            warnings.append(f"adegan {current.idx+1}: posisi {who} melompat {distance:.0f} unit pada map yang sama")
        look_a,look_b = tail["hadap"],head["hadap"]
        if {look_a,look_b} == {"kiri","kanan"}:
            warnings.append(f"adegan {current.idx+1}: arah pandang {who} berbalik saat berpindah adegan")
        ax = tail["x"]-old.pos(max(0.,previous.dur-.24))[0]
        bx = new.pos(min(.24,current.dur))[0]-head["x"]
        if abs(ax)>15 and abs(bx)>15 and ax*bx<0:
            warnings.append(f"adegan {current.idx+1}: arah gerak layar {who} berbalik saat dipotong")
    if len(common)>1:
        left = sorted(common,key=lambda who:previous.by_id[who].pos(previous.dur-.02)[0])
        right = sorted(common,key=lambda who:current.by_id[who].pos(0)[0])
        if left != right:
            warnings.append(f"adegan {current.idx+1}: urutan tokoh pada layar berubah")
    return warnings
