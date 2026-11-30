"""Animated Comic editorial policy on top of the V11 camera."""
from dataclasses import replace
from functools import lru_cache
from math import hypot

from PIL import Image
from audio_timeline import RATE, samples
from camera_geometry import Box, actor_box, project_box, framing
from cinematic import CinematicCamera, View, numeric
from stik import clamp

MODE = "comic"
REACTION = {"anger","question","exclamation","sweat","light_bulb","ellipsis","awkward","excitement"}
CONTACT = {"object_pickup","object_place","object_transfer","hand_contact"}
COVERAGE = {"establishing","wide","group_shot","two_shot","full_body"}


class ComicCamera(CinematicCamera):
    def __init__(self, scene, config):
        self.presentation = {}
        self.planning_notes = {}
        super().__init__(scene, {"depth":False,**config})

    def compile(self, rows):
        shots = super().compile(rows)
        for shot,row in zip(shots,rows):
            style = row.get("presentation")
            if style is not None:
                style = {"type":style} if isinstance(style,str) else dict(style)
                kind = style["type"]
                if kind=="split":
                    actors = self.validate_ids(style.get("actors",shot.targets))
                    if len(actors)!=2 or not set(actors)<=set(self.actors):
                        raise ValueError("Split memerlukan dua aktor")
                    style["actors"] = actors
                elif kind=="freeze":
                    hold = numeric(style.get("hold",.18),.06,min(.5,shot.end-shot.start),"freeze hold")
                    at = numeric(style.get("at",0),0,shot.end-shot.start-hold,"freeze at")
                    style.update(hold=hold,at=at)
                else:
                    raise ValueError(f"Presentasi kamera komik tidak dikenal: {kind}")
                self.presentation[shot.id] = style
            if "trigger" in row:
                self.planning_notes[shot.id] = row["trigger"]
        return shots

    def automatic(self):
        scene = self.scene
        actors = [a for a in self.actors if scene.by_id[a].visible(0)] or list(self.actors)
        opening = "establishing" if not actors or len(actors)!=2 else "two_shot"
        rows = [dict(start=0,type=opening,targets=actors,movement="hold",trigger="establish",
                     reason="Kenalkan ruang dan pasangan adegan.")]
        pool = []

        def candidate(at, priority, kind, targets, move, trigger, reason, **fields):
            if at>0 and targets:
                pool.append((at,priority,dict(start=at,type=kind,targets=targets,movement=move,
                                             trigger=trigger,reason=reason,**fields)))

        for actor in scene.actors:
            for move in actor.moves:
                if move["gaya"] not in ("lari","jalan") or move["t1"]-move["t0"]<.95:
                    continue
                distance = hypot(move["x1"]-move["x0"],move["y1"]-move["y0"])
                if distance<160:
                    continue
                at = move["t0"]+.06
                movement = "tracking" if distance>260 else "pan"
                candidate(at,60,"full_body",[actor.id],movement,"motion",
                          "Ikuti gerak dan sisakan ruang di depan tokoh.")
                candidate(move["t1"]+.24,25,"two_shot" if len(actors)==2 else "group_shot",
                          actors,"hold","settle","Kembalikan ruang percakapan setelah gerak selesai.")

        for event in getattr(getattr(scene,"physics",None),"events",()):
            target = event["object"]
            if event["type"] in CONTACT and target in self.ids and target not in self.actors:
                candidate(event["sample"]/RATE-.30,85,"insert",[target],"object_focus",event["type"],
                          "Perlihatkan benda saat tangan menyentuh atau memindahkannya.")

        comic = getattr(scene,"comic",None)
        for effect in comic.timeline if comic else ():
            target = effect.get("actor")
            if effect["type"] not in REACTION or target not in self.actors:
                continue
            kind = effect["type"]
            at = (effect["start_sample"]-comic.origin)/RATE
            listener = kind in ("ellipsis","awkward")
            quick = kind=="exclamation" and self.genre=="comedy"
            cue = "reaction" if listener or quick else "close_up" if kind=="light_bulb" else "medium_close_up"
            candidate(at-.09,94 if listener else 77 if quick else 70,cue,[target],
                      "punchline_zoom" if quick else "hold",
                      f"comic:{effect['id']}",
                      "Tahan reaksi pendengar dan beri ruang untuk simbol." if listener else
                      "Bingkai ekspresi bersama simbol komik.")

        for a,b,who,emotion,important in self.dialogue:
            if b-a<1.05 or not (important or emotion in ("marah","terpana","angry","surprised","sad","sedih")):
                continue
            candidate(a,55,"medium_close_up",[who],"hold","emotional_dialogue",
                      "Dekatkan penonton pada perubahan emosi pembicara.")

        for beat in self.config.get("beats",()):
            at = self.timestamp(beat.get("start",beat))
            targets = beat.get("targets",actors)
            kind,move = self.type_for(beat.get("kind","dialogue"),targets)
            candidate(at,110,beat.get("type",kind),targets,beat.get("movement",move),"authored",
                      beat.get("reason","Aksen editorial dari naskah."),
                      **{key:beat[key] for key in ("transition","presentation","offset") if key in beat})
        minimum = numeric(self.config.get("minimum_hold",1.45),.7,5,"minimum_hold")
        selected = []
        # Reserve the strongest story beats first, with an edit window before and after.
        for at,priority,row in sorted(pool,key=lambda item:(-item[1],item[0])):
            opening_hold = min(minimum,1.1) if row["trigger"]=="motion" else minimum
            if at<opening_hold or scene.dur-at<minimum or any(abs(at-r["start"])<minimum for r in selected):
                continue
            selected.append(row)
        scheduled = []
        for row in sorted(selected,key=lambda r:r["start"]):
            if scheduled and row["type"]=="insert" and scheduled[-1]["type"]=="insert" and row["targets"]==scheduled[-1]["targets"]:
                continue
            scheduled.append(row)
        for row in scheduled:
            if (row["type"],row["targets"])==(rows[-1]["type"],rows[-1]["targets"]) and "presentation" not in row:
                continue
            rows.append(row)
            if row["type"]=="insert" and actors:
                # Return to readable group coverage after the object beat.
                future = min([r["start"] for r in scheduled if r["start"]>row["start"]]+[scene.dur])
                back = row["start"]+max(1.55,minimum)
                if future-back>=minimum:
                    kind = "two_shot" if len(actors)==2 else "group_shot"
                    rows.append(dict(start=back,type=kind,targets=actors,movement="dynamic_reframing",
                                     trigger="return_to_cast",reason="Kembalikan perhatian ke percakapan."))
        return [dict(row,end=rows[i+1]["start"] if i+1<len(rows) else scene.dur) for i,row in enumerate(rows)]

    @lru_cache(maxsize=256)
    def object_box(self,name,t):
        if name in self.items:
            item = self.items[name]
            placement = item.at(t)
            if placement.owner in self.scene.by_id:
                from camera_geometry import prop_box
                from interaction_polish import probe_rig
                actor = self.scene.by_id[placement.owner]
                if not actor.visible(t):
                    return None
                _,hands,_ = probe_rig(actor,t)
                hand = hands["L" if placement.hand=="kiri" else "R"]
                x,y,_ = self.scene.director.held_pose(item,hand)
                box = prop_box(item.spec,x,y,item.spec.get("skala",1))
                return Box.union([box,Box(hand["pos"][0]-32,hand["pos"][1]-28,
                                         hand["pos"][0]+32,hand["pos"][1]+28)])
        return super().object_box(name,t)

    def subjects(self,shot,t,ids=None,crop=None):
        boxes = super().subjects(shot,t,ids,crop)
        if crop is not None:
            return boxes
        sc = self.scene
        comic = getattr(sc,"comic",None)
        protected_crop = shot.type!="extreme_close_up"
        for who,box in tuple(boxes.items()):
            if who not in sc.by_id:
                if shot.type in ("insert","detail"):
                    cx,cy = box.center
                    boxes[who] = Box(cx-192,cy-128,cx+192,cy+128)
                continue
            actor = sc.by_id[who]
            state = self.state(who,t)
            if protected_crop:
                head = actor_box(actor,state,"head")
                box = Box.union([box,head])
                cues = [cue for cue in comic.timeline if cue.get("actor")==who and cue["anchor"]=="head"
                        and cue["group"] in ("symbol","text","bubble")
                        and cue["start_sample"] < samples(sc.start+shot.end)
                        and cue["end_sample"] > samples(sc.start+shot.start)] if comic else []
                if cues or any(b.get("oleh")==who for b in sc.balon):
                    scale = state["s"]*actor.tk.p["skala"]
                    reserve = max([1.,*(min(2.,cue["scale"]) for cue in cues), 1.6 if sc.balon else 1.])
                    box = Box(box.left-18*scale,box.top-150*scale*reserve,box.right+18*scale,box.bottom)
            if shot.type in COVERAGE or shot.type=="medium":
                items = [self.object_box(name,t) for name,item in self.items.items() if item.at(t).owner==who]
                if any(reach and reach[2]>.2 for reach in state.get("reach",{}).values()):
                    from interaction_polish import probe_rig
                    _,hands,_ = probe_rig(actor,t)
                    for hand in hands.values():
                        x,y = hand["pos"]
                        items.append(Box(x-24,y-24,x+24,y+24))
                box = Box.union([box,*[b for b in items if b]])
            boxes[who] = box
        return boxes

    def ideal(self,shot,t,ids=None):
        cam = super().ideal(shot,t,ids)
        # Stretch the size contrast between two shots and readable comic close-ups.
        if shot.type in ("reaction","close_up","medium_close_up"):
            cam.z *= 1.10
        elif shot.type=="establishing":
            cam.z *= 1.30
        return cam

    def protect(self,cam,shot,t):
        sc = self.scene
        boxes = self.subjects(shot,t)
        if not boxes:
            return
        box = Box.union(list(boxes.values()))
        side = .10 if self.portrait else .065
        subtitle = sc.film.proj.get("audio_v12",{}).get("subtitle",{})
        top = .18 if subtitle.get("position")=="top" else .085
        bottom = .73 if self.portrait else .81
        # Projected safe rectangle uses the same aspect and world scale as V11.
        cam.z = min(cam.z,(1-2*side)*sc.W/max(1,box.width)/sc.u,
                    (bottom-top)*sc.H/max(1,box.height)/sc.u)
        k = sc.u*cam.z
        cam.x = clamp(cam.x,box.right-(.5-side)*sc.W/k,box.left+(.5-side)*sc.W/k)
        cam.y = clamp(cam.y,box.bottom-(bottom-.5)*sc.H/k,box.top+(.5-top)*sc.H/k)

    def render(self,t,draw):
        def presentation(time,view):
            spec = self.presentation.get(view.shot.id)
            if not spec:
                return draw(time,view)
            shot = view.shot
            if spec["type"]=="freeze":
                at = shot.start+spec["at"]
                if at<=time<at+spec["hold"]:
                    return draw(at,self.sample(at,shot))
                return draw(time,view)
            return self.split(time,view,draw,spec["actors"])
        return super().render(t,presentation)

    def split(self,t,view,draw,actors):
        sc = self.scene
        out = Image.new("RGB",(sc.W,sc.H),"#25233c")
        gap = max(4,round(min(sc.W,sc.H)*.012))
        portrait = sc.H>sc.W
        total = sc.H if portrait else sc.W
        first = (total-gap)//2
        for who,start,length in ((actors[0],0,first),(actors[1],first+gap,total-first-gap)):
            shot = replace(view.shot,type="reaction",targets=(who,))
            boxes = self.subjects(shot,t)
            if who not in boxes:
                continue
            box = boxes[who]
            width,height = (sc.W,length) if portrait else (length,sc.H)
            camera = framing(box,width,height,sc.u,.9,portrait=width<height)
            # Center crop keeps the same pixel/world scale and avoids stretching.
            cx,cy = (sc.W-width)//2,(sc.H-height)//2
            panel = draw(t,View(camera,shot,{who:1})).crop((cx,cy,cx+width,cy+height))
            out.paste(panel,(0,start) if portrait else (start,0))
        return out

    def timeline(self):
        result = super().timeline()
        result["director"] = MODE
        origin = samples(self.scene.start)
        for row,shot in zip(result["shots"],self.shots):
            row.update(start_sample=origin+samples(shot.start),end_sample=origin+samples(shot.end),
                       trigger=self.planning_notes.get(shot.id,"override"))
            if shot.id in self.presentation:
                row["presentation"] = self.presentation[shot.id]
        return result
