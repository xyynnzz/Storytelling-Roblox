"""Procedural comic cues compiled once on the production sample clock."""
from bisect import bisect_right
from functools import lru_cache
from hashlib import blake2s
from math import cos, hypot, isfinite, pi, radians, sin
from pathlib import Path
import random

from PIL import Image, ImageColor, ImageDraw, ImageFont

from audio_timeline import RATE, samples
from camera_geometry import actor_box
from stik import Canvas, clamp, e_back, e_io, font

GROUPS = {
    "motion": "speed_lines motion_streaks radial_speed_lines running_trails dust_clouds footstep_puffs jump_trails landing_bursts sudden_stop direction_change wind_streaks object_trails motion_blur afterimage",
    "symbol": "anger question exclamation sweat sweat_multiple gloom embarrassment blush sparkles stars light_bulb ellipsis confusion_spiral sleep dizzy nervous shock excitement awkward",
    "impact": "impact starburst shockwave radial_focus surprise vibration bounce reaction_flash object_contact landing_impact door_slam realization",
    "background": "concentration dramatic_speed anger_background gloom_background sparkle_background halftone screentone shock_background awkward_background comedic_background focus_burst",
    "text": "typography",
    "bubble": "speech thought whisper shout nervous_bubble angry_bubble ellipsis_bubble offscreen",
}
CATALOG = {name: group for group, names in GROUPS.items() for name in names.split()}
STYLE = {"subtle": .67, "standard": 1., "exaggerated": 1.26}
EMOTIONS = {
    "angry":"anger", "annoyed":"anger", "marah":"anger", "kesal":"anger",
    "confused":"question", "bingung":"question", "thinking":"light_bulb", "idea":"light_bulb",
    "surprised":"exclamation", "kaget":"exclamation", "nervous":"sweat", "gugup":"sweat",
    "sarcastic":"sparkles", "excited":"excitement", "semangat":"excitement",
    "sad":"gloom", "sedih":"gloom", "exhausted":"gloom", "happy":"sparkles",
    "awkward":"ellipsis", "deadpan":"ellipsis", "afraid":"shock",
}
PERSONAL = {"saka":1.15,"dreams":.87,"vanesa":.87,"vi":.72,"vivy":.72,"nuy":.86,"mak":1.14,
            "matcha":1.14,"key":.88,"zen_dian":1.05}
SOUNDS = {"speed_lines":"whoosh","sudden_stop":"whoosh_lembut","anger":"pop","question":"tanya",
          "exclamation":"seru","sparkles":"sparkle","light_bulb":"sparkle",
          "landing_impact":"thud","impact":"thud","door_slam":"thud","realization":"sparkle"}
PALETTE = {"anger":"#ff6277","question":"#77e4ef","exclamation":"#ffda72","sweat":"#5ccfff",
           "sweat_multiple":"#5ccfff","gloom":"#8881ca","blush":"#fa819b","embarrassment":"#fa819b",
           "sparkles":"#ffe384","light_bulb":"#ffe384","ellipsis":"#f1e7fb","awkward":"#e0d8ee"}
INK = "#25233c"
GLYPHS = {"question":"?", "exclamation":"!", "sleep":"Z", "ellipsis":"...", "awkward":"..."}
PHYSICAL = {"jump":"jump_trails","landing":"landing_bursts","door_close":"door_slam",
            "object_impact":"object_contact","hand_contact":"object_contact"}
FIELDS = set("""id type actor object anchor world screen start duration intensity scale rotation color opacity
curve layer entrance exit audio trigger priority text font outline typography mode offset""".split())


def seed(value):
    return int.from_bytes(blake2s(value.encode(),digest_size=4).digest(),"big")


@lru_cache(maxsize=256)
def particles(key):
    rng = random.Random(key)
    return tuple((rng.random(),rng.random(),rng.random()) for _ in range(32))


@lru_cache(maxsize=32)
def star(points, inner):
    return tuple((cos(i*pi/points)*(1 if i%2==0 else inner),
                  sin(i*pi/points)*(1 if i%2==0 else inner)) for i in range(points*2))


@lru_cache(maxsize=48)
def custom_font(path, size):
    return ImageFont.truetype(path,size)


@lru_cache(maxsize=128)
def glyph_sprite(path, size, text, visible, color, outline):
    face = custom_font(path,size) if path else font("judul",size)
    border = max(2,size//14)
    box = face.getbbox(text,stroke_width=border)
    stamp = Image.new("RGBA",(box[2]-box[0]+8,box[3]-box[1]+8))
    ImageDraw.Draw(stamp).text((4-box[0],4-box[1]),visible,font=face,
                              fill=color,stroke_width=border,stroke_fill=outline)
    return stamp


def style(value):
    return STYLE[value.lower()] if isinstance(value,str) else float(value)


def collides(a,b):
    return a[0]<b[2] and a[2]>b[0] and a[1]<b[3] and a[3]>b[1]


def text_width(row, canvas):
    value = row.get("text",GLYPHS.get(row["type"],""))
    if not value:
        return 0
    size = 100
    face = custom_font(row["font"],size) if row.get("font") else font("judul",size)
    return face.getlength(value)/size


class ComicDirector:
    def __init__(self, scene, config):
        self.scene = scene
        self.config = config
        if not 1 <= int(config.get("max_active",3)) <= 12:
            raise ValueError("Comic FX max_active must be between 1 and 12")
        self.origin = samples(scene.start)
        self.duration = samples(scene.dur)
        self.props = {p["id"]:p for p in scene.props if "id" in p}
        self.removed = set(config.get("disable",()))
        self.rows = {}
        self.auto = config.get("automatic",True)
        if self.auto:
            self.automatic()
        authored = set()
        for cue in config.get("effects",()):
            if not isinstance(cue,dict) or set(cue)-FIELDS:
                raise ValueError(f"Comic FX fields invalid: {cue}")
            key = cue["id"]
            if key in authored:
                raise ValueError(f"Duplicate Comic FX ID: {key}")
            authored.add(key)
            auto = self.rows.get(key,{})
            # Reapply style once when an authored override patches an automatic cue.
            previous = {k:v for k,v in auto.items() if k in FIELDS and k!="font"}
            if "intensity" not in cue and auto:
                previous["intensity"] = auto["authored_intensity"]
            self.add({**previous,**cue},manual=True)
        self.timeline = sorted(self.rows.values(),key=lambda r:(r["start_sample"],-r["priority"],r["id"]))
        # Compile the active set at each boundary. Empty frames allocate no layers.
        edges = sorted({edge for row in self.timeline for edge in (row["start_sample"],row["end_sample"])})
        self.boundaries = edges
        self.active_rows = [tuple(sorted((r for r in self.timeline if r["start_sample"]<=t<r["end_sample"]),
                                         key=lambda r:(-r["priority"],r["id"]))) for t in edges]

    def active(self,t):
        i = bisect_right(self.boundaries,self.origin+samples(t))-1
        return self.active_rows[i] if i>=0 else ()

    def add(self,row,manual=False):
        key, kind = row["id"],row.get("type")
        if key in self.removed:
            return
        if not isinstance(key,str) or not key or kind not in CATALOG:
            raise ValueError(f"Invalid Comic FX ID or type: {key}, {kind}")
        actor, prop = row.get("actor"),row.get("object")
        if actor and actor not in self.scene.by_id:
            raise ValueError(f"Unknown Comic FX actor: {actor}")
        managed = getattr(self.scene.director,"items",{})
        if prop and prop not in self.props and prop not in managed:
            raise ValueError(f"Unknown Comic FX object: {prop}")
        group = CATALOG[kind]
        start = self.scene.when(row.get("start",0))
        duration = float(row.get("duration",.8))
        power = float(row.get("intensity",1))
        size,opacity,rotation = (float(row.get(k,default)) for k,default in (("scale",1),("opacity",1),("rotation",0)))
        if not all(isfinite(v) for v in (start,duration,power,size,opacity,rotation)):
            raise ValueError(f"Comic FX measurements must be finite: {key}")
        if not (0<=power<=3 and .1<=size<=4 and 0<=opacity<=1 and duration>0 and start>=0):
            raise ValueError(f"Comic FX measurements out of range: {key}")
        at = samples(start)
        end = min(self.duration,samples(start+duration))
        if end <= at:
            if manual:
                raise ValueError(f"Comic FX outside scene: {key}")
            return
        for field in ("screen","world","offset"):
            if field in row and (not isinstance(row[field],(list,tuple)) or len(row[field])!=2
                                 or not all(isinstance(v,(int,float)) and isfinite(v) for v in row[field])):
                raise ValueError(f"Comic FX {field} needs two finite coordinates: {key}")
        if "screen" in row and not all(0<=v<=1 for v in row["screen"]):
            raise ValueError(f"Comic FX screen position must be normalized: {key}")
        for key_color in ("color","outline"):
            val = row.get(key_color)
            if val is None:
                continue
            if isinstance(val,str):
                ImageColor.getrgb(val)
            elif not (isinstance(val,(list,tuple)) and len(val) in (3,4) and
                      all(type(channel) is int and 0<=channel<=255 for channel in val)):
                raise ValueError(f"Invalid Comic FX {key_color}: {key}")
        anchor = row.get("anchor","head" if group in ("symbol","text","bubble") else "feet")
        layer = row.get("layer","background" if group=="background" else "behind" if group=="motion" else "front")
        curve,entrance,exit_ = (row.get("curve","smooth"), row.get("entrance","pop"), row.get("exit","fade"))
        if (layer not in ("background","behind","front") or anchor not in ("head","body","feet","object")
                or curve not in ("linear","smooth","pulse") or entrance not in ("pop","slide","fade")
                or exit_ not in ("fade","shrink","slide")):
            raise ValueError(f"Invalid Comic FX animation or attachment: {key}")
        if "font" in row:
            root = Path(self.scene.film.dir).resolve()
            path = (root/row["font"]).resolve()
            if not path.is_relative_to(root) or not path.is_file():
                raise ValueError(f"Comic FX font must be a project file: {key}")
        else:
            path = None
        if "typography" in row and row["typography"] not in ("pop","bounce","shake","stretch","rotate","slide","fade","letters"):
            raise ValueError(f"Invalid Comic FX typography: {key}")
        if row.get("mode","overlay") not in ("overlay","local","full","reaction"):
            raise ValueError(f"Invalid Comic FX background mode: {key}")
        if "text" in row and (not isinstance(row["text"],str) or len(row["text"])>100):
            raise ValueError(f"Comic FX text must be at most 100 characters: {key}")
        sound = row.get("audio",SOUNDS.get(kind))
        if sound is not None and sound is not False:
            options = sound if isinstance(sound,dict) else {"kind":sound}
            if (not isinstance(options.get("kind"),str) or not options["kind"] or
                    any(not isinstance(options.get(k,0),(int,float)) or not isfinite(options.get(k,0))
                        for k in ("offset","duration","gain")) or options.get("duration",.45)<=0):
                raise ValueError(f"Invalid Comic FX audio: {key}")
        preset = self.scene.by_id[actor].id.lower() if actor else ""
        authored = self.config.get("actors",{}).get(actor,1.)
        authored_intensity = power
        power *= style(self.config.get("style","standard"))*style(authored)*PERSONAL.get(preset,1.)
        if not isfinite(power) or power<0:
            raise ValueError(f"Invalid Comic FX style: {key}")
        self.rows[key] = {**row,"manual":manual,"start":start,"duration":duration,"group":group,
                          "start_sample":self.origin+at,"end_sample":self.origin+end,"intensity":power,
                          "authored_intensity":authored_intensity,"scale":size,"opacity":opacity,"rotation":rotation,"anchor":anchor,
                          "layer":layer,"curve":curve,"entrance":entrance,"exit":exit_,
                          "priority":int(row.get("priority",65 if manual else 35)),
                          "audio":sound, "font":str(path) if path else None}

    def automatic(self):
        comedy = self.scene.s.get("genre") == "comedy"
        def emit(key,kind,t,actor=None,**kwargs):
            defaults = {"intensity":1 if comedy else .80}
            self.add({**defaults,**kwargs,"id":key,"type":kind,"actor":actor,"start":t})
        for actor in self.scene.actors:
            for i,move in enumerate(actor.moves):
                start, end = move["t0"],move["t1"]
                duration = end-start
                delta = move["x1"]-move["x0"],move["y1"]-move["y0"]
                if duration<=0 or move["gaya"]!="lari" or hypot(*delta)/duration<275:
                    continue
                emit(f"run-{actor.id}-{i}","speed_lines",start+.12,actor.id,duration=duration-.12 if duration>.16 else .12,trigger="fast_run",anchor="body")
                emit(f"trail-{actor.id}-{i}","running_trails",start+.18,actor.id,duration=max(.15,duration-.18),trigger="fast_run",audio=False,priority=25)
                next_move = actor.moves[i+1] if i+1<len(actor.moves) else None
                if not next_move or next_move["t0"]-end>.21:
                    emit(f"stop-{actor.id}-{i}","sudden_stop",end,actor.id,duration=.61,trigger="run_stop")
                elif (next_move["x1"]-next_move["x0"])*delta[0]<0:
                    emit(f"turn-{actor.id}-{i}","direction_change",end,actor.id,trigger="reverse")
            last = -2.
            previous = None
            for i,key in enumerate(actor.keys):
                emotion = key.get("ekspresi")
                at = key["t"]
                if emotion != previous and emotion in EMOTIONS and at-last>=.85:
                    emit(f"expression-{actor.id}-{i}",EMOTIONS[emotion],max(0,at+.08),actor.id,
                         duration=.85,trigger=f"expression:{emotion}",audio=False)
                    last = at
                if emotion:
                    previous = emotion
        for i,event in enumerate(getattr(self.scene.physics,"events",())):
            kind = PHYSICAL.get(event["type"])
            if kind:
                who = event["actor"] if event["actor"] in self.scene.by_id else None
                emit(f"physics-{i}",kind,event["sample"]/RATE,who,world=event["position"],
                     duration=.55,trigger=event["type"],audio=False)
        director = self.scene.director
        for action in getattr(director,"actions",()):
            if action["action"]=="drive":
                emit(f"action-{action['id']}","object_trails",action["start_sample"]/RATE,
                     object=action["target"],duration=(action["end_sample"]-action["start_sample"])/RATE,
                     trigger="drive",audio=False)
        lines = self.scene.s.get("dialogue",())
        clips = {c["id"]:c for c in self.scene.performance_clips if "id" in c}
        for i,line in enumerate(lines):
            clip = clips.get(line["id"])
            at = (clip["start"]-self.origin)/RATE if clip else self.scene.when(line.get("start",0))
            speaker = line["speaker"]
            emotion = line.get("emotion","neutral")
            words = line.get("text","").lower().split()
            kind = "light_bulb" if {"ternyata","aha","rupanya"} & set(w.strip("?!,.") for w in words) else EMOTIONS.get(emotion)
            if kind and speaker in self.scene.by_id:
                emit(f"line-{line['id']}",kind,at+.18,speaker,duration=.86,trigger=f"dialogue:{emotion}",priority=44)
            if emotion in ("sarcastic","confused") and comedy:
                listener = next((a.id for a in self.scene.actors if a.id in ("vi","vivy") and a.id!=speaker),None)
                end = (clip["end"]-self.origin)/RATE if clip else at+float(line.get("duration",1.1))
                if listener:
                    emit(f"reaction-{i}","ellipsis",max(at+.42,end+.12),listener,duration=.92,
                         trigger="listener_pause",priority=50,audio=False)

    def audio(self):
        rows = []
        for row in self.timeline:
            kind = row["audio"]
            if not kind:
                continue
            options = kind if isinstance(kind,dict) else {"kind":kind}
            start = row["start_sample"]+samples(options.get("offset",0))
            end = min(self.origin+self.duration,start+samples(options.get("duration",.45)))
            if not self.origin <= start < end:
                continue
            rows.append(dict(scene=self.scene.idx,start=start,end=end,bus="sfx",kind=options["kind"],
                             gain=options.get("gain",.29)*min(1.35,row["intensity"]),source="procedural",
                             speaker=row.get("actor"),position=row.get("world"),comic_effect=row["id"]))
        return rows

    def ghosts(self, canvas, actor, t, row, q):
        # Paint only a bounded sprite tile, using the same renderer and projection as the actor.
        box = actor_box(actor,actor.state(max(0,t-.12)))
        corners = [canvas.P(x,y) for x in (box.left,box.right) for y in (box.top,box.bottom)]
        pad = round(165*canvas.k)
        x0 = max(0,int(min(p[0] for p in corners))-pad)
        y0 = max(0,int(min(p[1] for p in corners))-pad)
        x1 = min(canvas.im.width,int(max(p[0] for p in corners))+pad)
        y1 = min(canvas.im.height,int(max(p[1] for p in corners))+pad)
        if x1<=x0 or y1<=y0:
            return
        sprite = Canvas(1,1,canvas.ss,canvas.cam,canvas.u)
        sprite.ox,sprite.oy,sprite.k = canvas.ox-x0,canvas.oy-y0,canvas.k
        for i,delay in enumerate((.18,.09)):
            past = max(0,t-delay)
            if not actor.visible(past):
                continue
            sprite.im = Image.new("RGBA",(x1-x0,y1-y0))
            sprite.d = ImageDraw.Draw(sprite.im,"RGBA")
            state = actor.state(past)
            if actor.views:
                actor.draw_rig(sprite,past,state)
            else:
                actor.tk.draw(sprite,state)
            alpha = row["opacity"]*min(1.,q/.20,(1-q)/.20)*(.20 if i==0 else .34)
            tinted = Image.new("RGBA",sprite.im.size,"#9f8bdc")
            tinted.putalpha(sprite.im.getchannel("A").point(lambda value:int(alpha*value)))
            canvas.im.paste(tinted,(x0,y0),tinted)

    def draw(self,canvas,t,layer,omit=None):
        rows = [r for r in self.active(t) if r["layer"]==layer and (omit is None or r.get("actor")!=omit)]
        if not rows:
            return []
        H,W = canvas.im.height,canvas.im.width
        boxes,states = {},{}
        for actor in self.scene.actors:
            if actor.visible(t) and actor.id!=omit:
                state = states[actor.id] = actor.state(t)
                box = actor_box(actor,state,"head")
                corners = [canvas.P(x,y) for x in (box.left,box.right) for y in (box.top,box.bottom)]
                boxes[actor.id] = (min(p[0] for p in corners),min(p[1] for p in corners),
                                   max(p[0] for p in corners),max(p[1] for p in corners))
        # Keep the upper caption rail clear when possible and reserve the lower rail.
        top = H*.035
        bottom = H*.90
        occupied = list(boxes.values())
        film = self.scene.film
        if layer=="front" and film.audio_v12 and film.proj.get("subtitle",True):
            from subtitles_v12 import caption_layout
            layout = caption_layout(film,canvas.W,canvas.H,self.scene.start+t)
            if layout:
                lines,_,_,_,_,spacing,y = layout
                occupied.append((W*.08,(y-8)*canvas.ss,W*.92,(y+len(lines)*spacing+8)*canvas.ss))
        self.frame_bounds = []
        used_actors = set()
        used = 0
        for row in rows:
            if used >= int(self.config.get("max_active",3)) or (layer=="background" and used):
                break
            actor = row.get("actor")
            if actor and actor not in states and row["type"]!="offscreen":
                continue
            if row["group"]=="bubble" and not self.config.get("bubbles",not bool(film.audio_v12)):
                continue
            if actor and actor in used_actors and row["group"] in ("text","symbol","bubble"):
                continue
            q = (self.origin+samples(t)-row["start_sample"])/(row["end_sample"]-row["start_sample"])
            place = self.position(canvas,row,states,boxes,t)
            if place is None:
                continue
            x,y,angle,motion = place
            radius = min(W,H) * (.065 if row["group"]=="symbol" else .075) * row["scale"]
            radius *= .80+.20*min(1.65,row["intensity"])
            if "world" in row or (row.get("object") and actor is None):
                radius *= clamp(canvas.cam.z,.65,1.7)
            if row["group"]=="motion":
                radius *= .75+.25*motion
            if row["group"] in ("symbol","text","bubble"):
                r = max(radius,text_width(row,canvas)*radius*(.56 if row["group"]=="bubble" else .77))
                rx,ry = r*1.18,radius*1.18
                y0 = max(top+ry,y)
                candidates = [(x,y0),(x+rx*2,y0),(x-rx*2,y0),(x+rx*3,y0+ry),(x-rx*3,y0+ry)]
                if actor and actor in boxes:
                    head = boxes[actor]
                    mid = (head[1]+head[3])*.5
                    candidates.extend([(head[0]-rx*1.1,mid),(head[2]+rx*1.1,mid)])
                for x,y in candidates:
                    rect = (x-rx,y-ry,x+rx,y+ry)
                    if rect[0]>=W*.025 and rect[2]<=W*.975 and rect[1]>=top-.1 and rect[3]<=bottom and not any(collides(rect,b) for b in occupied):
                        occupied.append(rect)
                        self.frame_bounds.append((row["id"],rect))
                        break
                else:
                    continue
            elif layer!="background" and not (-radius*4<x<W+radius*4 and -radius*4<y<H+radius*4):
                continue
            if row["type"]=="afterimage" and actor:
                self.ghosts(canvas,self.scene.by_id[actor],t,row,q)
            else:
                paint(canvas,row,x,y,radius,angle,q,W,H)
            used += 1
            if actor and row["group"] in ("text","symbol","bubble"):
                used_actors.add(actor)
        return self.frame_bounds

    def position(self,c,row,states,boxes,t):
        who,what = row.get("actor"),row.get("object")
        trajectory = None
        H,W = c.im.height,c.im.width
        if "screen" in row:
            x,y = row["screen"][0]*W,row["screen"][1]*H
        elif "world" in row:
            x,y = c.P(*row["world"])
        elif what in self.props:
            prop = self.props[what]
            point = self.scene.prop_position(prop,t)
            if point is None:
                return None
            x,y = c.P(*point[:2])
            trajectory = lambda s:self.scene.prop_position(prop,s)
        elif what:
            item = self.scene.director.items[what]
            place = item.at(t)
            if place.owner:
                from interaction_polish import probe_rig
                _,hands,_ = probe_rig(self.scene.by_id[place.owner],t)
                world = self.scene.director.held_pose(item,hands["L" if place.hand=="kiri" else "R"])
                x,y = c.P(*world[:2])
            else:
                x,y = c.P(*place.point)
        elif row["type"]=="offscreen":
            box = boxes.get(who)
            if box and box[2]>=0 and box[0]<=W and box[3]>=0 and box[1]<=H:
                return None
            x,y = (.23 if box and box[2]<0 else .77)*W,.24*H
        elif who:
            state = states[who]
            trajectory = self.scene.by_id[who].pos
            if row["anchor"]=="head":
                box = boxes[who]
                x,y = (box[0]+box[2])/2,box[1]-min(W,H)*.094
            else:
                x,y = c.P(state["x"],state["y"]+state.get("hop",0)-(160 if row["anchor"]=="body" else 0)*state["s"])
        else:
            x,y = W*.5,H*.43
        dx,dy = row.get("offset",(0,0))
        angle = radians(row["rotation"])
        motion = 1.
        if row["group"]=="motion" and trajectory:
            a,b = trajectory(max(0,t-.13)),trajectory(max(0,t-.035))
            if a and b and hypot(b[0]-a[0],b[1]-a[1])>1:
                from math import atan2
                motion = clamp(hypot(b[0]-a[0],b[1]-a[1])/42,.48,1.55)
                p0,p1 = c.P(*a[:2]),c.P(*b[:2])
                angle += atan2(p1[1]-p0[1],p1[0]-p0[0])
            elif who and states[who]["flip"]<0:
                angle += pi
        return x+dx*min(W,H)/1080,y+dy*min(W,H)/1080,angle,motion


def paint(canvas,row,x,y,r,angle,q,W,H):
    """Draw in projected pixels, keeping the outlines sharp at output resolution."""
    kind,group = row["type"],row["group"]
    ink = row.get("outline",INK)
    color = row.get("color",PALETTE.get(kind,"#fff0bb"))
    if isinstance(color,list):
        color = tuple(color)
    if isinstance(ink,list):
        ink = tuple(ink)
    age = e_io(q) if row["curve"]=="smooth" else q
    pulse = sin((q*3 if row["curve"]=="pulse" else q)*pi)
    enter,leave = min(1,q/.22),min(1,(1-q)/.22)
    alpha = clamp(row["opacity"]*enter*leave)
    if alpha <= .002:
        return
    scale = e_back(enter,1.5) if row["entrance"]=="pop" else 1.
    if row["exit"]=="shrink":
        scale *= leave
    if row["entrance"]=="slide":
        y += r*(1-enter)
    if row["exit"]=="slide":
        y -= r*(1-leave)
    if row.get("typography"):
        if row["typography"]=="slide":
            x -= r*(1-enter)*1.3
        if row["typography"]=="fade":
            scale = 1.
        if row["typography"]=="bounce":
            scale *= 1+.14*sin(q*pi*4)*(1-q)
        if row["typography"]=="shake":
            x += sin(q*48)*r*.10
        if row["typography"]=="rotate":
            angle += .17*sin(pi*q)
    # Distinct hold motion for every template, even when the cue uses a fade entrance.
    scale *= 1 + (.11 if group!="background" else .075)*pulse
    alpha *= .86 + .14*abs(pulse)
    r *= max(.02,scale)
    # Use the underlying scene as the color reference for soft antialiased overlays.
    # One local transparent layer handles all strokes of each effect.
    extent = int(r*(1.15+text_width(row,canvas)) if group in ("text","symbol","bubble") else r*4.1)+8
    full = group=="background" and row.get("mode","overlay")!="local"
    left,top,right,bottom = (0,0,W,H) if full else (
        max(0,int(x-extent)),max(0,int(y-extent)),min(W,int(x+extent)+1),min(H,int(y+extent)+1))
    if right<=left or bottom<=top:
        return
    image = Image.new("RGBA",(right-left,bottom-top))
    d = ImageDraw.Draw(image)
    x,y = x-left,y-top
    co,si = cos(angle),sin(angle)

    def pos(a,b):
        return x+r*(a*co-b*si),y+r*(a*si+b*co)

    def line(points,fill=color,width=.05):
        d.line([pos(*p) for p in points],fill=fill,width=max(1,int(r*width)),joint="curve")

    def disk(a,b,rad,fill=color,border=None):
        px,py = pos(a,b)
        radius = max(.5,rad*r)
        d.ellipse((px-radius,py-radius,px+radius,py+radius),fill=fill,outline=border,
                  width=max(1,int(r*.026)))

    def burst(points,inner,size=1,a=0,b=0,fill=color,border=ink):
        coords = [(a+dx*size,b+dy*size) for dx,dy in star(points,inner)]
        d.polygon([pos(*p) for p in coords],fill=fill)
        if border:
            line([*coords,coords[0]],border,.026)

    def arc(radius,partial=1,a=0,b=0,fill=color,width=.04):
        line([(a+radius*cos(2*pi*i/36),b+radius*sin(2*pi*i/36))
              for i in range(round(36*partial)+1)],fill,width)

    points = particles(seed(row["id"]))

    def lettering(text,size=1,a=0,b=0):
        px,py = pos(a,b)
        size = max(7,min(450,int(size*r)))
        style = row.get("typography","pop")
        visible = text[:max(1,int(len(text)*min(1,age/.5)))] if style=="letters" else text
        stamp = glyph_sprite(row.get("font"),size,text,visible,color,ink)
        w,h = stamp.size
        if style=="stretch":
            stamp = stamp.resize((w,int(max(1,h*(.8+.42*abs(pulse))))),Image.Resampling.BICUBIC)
        if angle:
            stamp = stamp.rotate(-angle*180/pi,Image.Resampling.BICUBIC,expand=True)
        image.alpha_composite(stamp,(round(px-stamp.width/2),round(py-stamp.height/2)))

    if group=="bubble":
        words = row.get("text","..." if kind=="ellipsis_bubble" else "…")
        width = max(.88,text_width(row,canvas)*.40+.26)
        if kind in ("shout","angry_bubble"):
            shape = [(a*width,b*.67) for a,b in star(14,.79)]
        else:
            shape = [(cos(i*pi/24)*width,sin(i*pi/24)*.62) for i in range(48)]
        bubble_color = "#fff5c5" if kind in ("shout","angry_bubble") else "#fffdf7"
        d.polygon([pos(*point) for point in shape],fill=bubble_color)
        line([*shape,shape[0]],ink,.055 if kind!="whisper" else .025)
        if kind=="thought":
            disk(.22,.70,.085,bubble_color,ink)
            disk(.28,.85,.055,bubble_color,ink)
        elif kind!="offscreen":
            line([(.18,.57),(.31,.82),(.42,.52)],ink,.065)
        if kind=="offscreen":
            words = "› "+words
        color = ink
        lettering(words,.54)
    elif group=="text":
        lettering(row.get("text","TAP!"),.87)
    elif kind in GLYPHS:
        glyph = GLYPHS[kind]
        if kind=="question":
            lettering(glyph,1.35,.09*sin(q*14),-.12*pulse)
        elif kind=="sleep":
            for i in range(3):
                lettering(glyph,.5+i*.18,-.4+i*.32,.44-i*.31-.26*age)
        else:
            lettering(glyph,1.3 if kind=="exclamation" else .96,0,-.10*pulse)
    elif kind=="anger":
        for a,b in ((1,1),(-1,1),(1,-1),(-1,-1)):
            gap = .12+.08*pulse
            path = [(a*.63,b*gap),(a*.31,b*(gap+.10)),(a*(gap+.10),b*.31),(a*gap,b*.63)]
            line(path,ink,.176)
            line(path,color,.108)
    elif kind in ("sweat","sweat_multiple"):
        for i in range(1 if kind=="sweat" else 3):
            a,b = i*.40-.12,.37*age-i*.26
            path = [(a,b-.54),(a-.23,b-.11),(a-.25,b+.13),(a-.09,b+.28),(a+.14,b+.24),(a+.21,b+.06)]
            d.polygon([pos(*p) for p in path],fill=color)
            line([*path,path[0]],ink,.045)
            disk(a-.08,b+.06,.055,"white")
    elif kind in ("gloom","embarrassment","blush","nervous","shock"):
        for i in range(5):
            a = (i-2)*.26
            b = .12*sin(age*10+i)
            dx = .22 if kind in ("embarrassment","blush") else 0
            path = [(a,b-.52),(a+dx+.07*pulse,b-.12),(a+dx,b+.26)]
            line(path,ink,.105)
            line(path,color,.064)
    elif kind=="confusion_spiral":
        line([(i/52*.77*cos(i*.26+age*4),i/52*.77*sin(i*.26+age*4)) for i in range(53)],ink,.15)
        line([(i/52*.77*cos(i*.26+age*4),i/52*.77*sin(i*.26+age*4)) for i in range(53)],color,.078)
    elif kind=="light_bulb":
        for i in range(7):
            a = pi*i/6
            line([(.58*cos(a),-.58*sin(a)-.12),(.80*cos(a),-.80*sin(a)-.12)],color,.09)
        disk(0,-.13,.38,color,ink)
        line([(-.23,.24),(.23,.24)],ink,.13)
        line([(-.17,.41),(.17,.41)],ink,.11)
        line([(-.19,-.21),(-.12,-.3),(0,-.34)],"white",.065)
    elif kind in ("sparkles","stars","dizzy","excitement"):
        for i in range(4):
            a = i*pi*.5+(q*3 if kind=="dizzy" else .18)
            s = .20+.19*abs(sin(q*7+i))
            burst(4 if kind=="sparkles" else 5,.36,s,cos(a)*.59,sin(a)*.45)
    elif group=="motion" and kind in ("dust_clouds","footstep_puffs","running_trails","landing_bursts","sudden_stop"):
        for i,(a,b,c) in enumerate(points[:13 if kind=="running_trails" else 9]):
            drift = (q*1.7 + a)%1 if kind=="running_trails" else age*.7+a*.3
            px,py = -(.4+drift*2.5),-(.08+b*.64)*drift
            disk(px,py,.08+(1-drift)*(.13+c*.18),"#fff3dc",ink)
            if i<4 and kind=="sudden_stop":
                line([(px,py-.03),(px-.44,py-.04)],ink,.034)
    elif group=="motion" and kind not in ("radial_speed_lines",):
        for i,(a,b,c) in enumerate(points[:15 if kind=="motion_blur" else 10]):
            drift = (a+age*1.9)%1
            px,py = -(.48+drift*3.25),(b-.55)*2.0
            length = (.23+c*1.08)*(.82+.32*min(1.7,row["intensity"]))
            if kind=="afterimage" and i<4:
                arc(.29+i*.07,.67,px,py,fill=color,width=.075)
            else:
                line([(px,py),(px-length,py+.035*pulse)],ink,.070 if kind!="motion_blur" else .11)
                line([(px,py),(px-length,py+.035*pulse)],color,.042)
    elif group=="background":
        opacity = .34 if row.get("mode") in ("full","reaction") else .22
        if kind in ("halftone","screentone","awkward_background"):
            step = max(8,int(r*.31))
            for j,v in enumerate(range(0,image.height,step)):
                for u in range((j%2)*(step//2),image.width,step):
                    rad = max(1,int(step*(.09+.20*abs(sin(v*.009+age)))))
                    d.ellipse((u-rad,v-rad,u+rad,v+rad),fill=color)
        elif kind in ("sparkle_background","comedic_background"):
            for a,b,c in points:
                burst(4,.35,.12+c*.25,(a-.5)*W/r,(b-.5)*H/r,fill=color,border=None)
        elif kind in ("gloom_background","dramatic_speed"):
            for a,b,c in points:
                line([((a-.5)*W/r,-H/r),((a-.5)*W/r,-.7+b*H/r)],color,.035+c*.08)
        else:
            for i,(a,b,c) in enumerate(points):
                theta = 2*pi*(i+a*.55)/len(points)
                outer = max(W,H)/r if full else 4.
                inner = (1.6+b*.7) if not full else min(W,H)/r*(.30+b*.12)
                line([(cos(theta)*outer,sin(theta)*outer),
                      (cos(theta)*inner,sin(theta)*inner)],color,.04+c*.065)
        alpha *= opacity
    elif kind in ("shockwave","bounce","vibration"):
        for i in range(3):
            arc(.32+i*.26+age*1.01,.92,fill=color,width=.07)
    elif kind in ("radial_speed_lines","radial_focus"):
        for i,(a,b,c) in enumerate(points):
            theta = 2*pi*(i+a*.6)/len(points)
            inner = 1.05+b*.51
            outer = inner+.35+c*.6+age*.62
            line([(cos(theta)*outer,sin(theta)*outer),(cos(theta)*inner,sin(theta)*inner)],color,.049)
    else:
        power = .7+age*.46
        burst(10 if kind=="reaction_flash" else 8,.55,power)
        for i,(a,b,c) in enumerate(points[:8]):
            theta = (i+a*.7)*pi/4+age*.4
            burst(4,.3,.09+c*.13,cos(theta)*(1+age),sin(theta)*(1+age))
    if alpha<.999:
        image.putalpha(image.getchannel("A").point(lambda value: int(value*alpha)))
    canvas.im.paste(image,(left,top),image)



def export_timeline(film, directory):
    """Write the compiled visual cues without exposing local font paths."""
    from audio_timeline import write_json
    scenes = []
    for scene in film.scenes:
        director = getattr(scene,"comic",None)
        if not director:
            continue
        effects = [{**row,"font":str(Path(row["font"]).relative_to(Path(film.dir).resolve())) if row["font"] else None}
                   for row in director.timeline]
        scenes.append(dict(id=scene.s.get("id",str(scene.idx)),index=scene.idx,
                           start_sample=director.origin,effects=effects))
    if scenes:
        write_json(Path(directory)/"comic_effect_timeline.json",
                   dict(version=1,sample_rate=RATE,scenes=scenes))
