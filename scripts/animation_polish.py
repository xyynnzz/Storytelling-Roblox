"""Opt-in Classic 2D gait, posture and dialogue performance layers."""

from bisect import bisect_left, bisect_right
from math import cos, dist, hypot, pi, sin
from zlib import crc32

from animation import Animation, mix_arm, mix_face
from navigation import path_lengths, path_position
from stik import clamp, e_io, lerp

MODE = "v13.1"
WALK_RUN = ("jalan", "lari")
# Breathing period, rest amplitude and gesture strength. IDs unknown to the
# stock cast receive a seeded variant of the neutral performance.
PERSONALITIES = {
    "dreams": (4.2,.65,.75), "saka": (2.7,1.25,1.35),
    "vanesa": (3.8,.85,.95), "vivy": (4.6,.50,.60),
    "vi": (4.6,.50,.60), "nuy": (3.6,.80,.90),
    "mak": (2.9,1.12,1.25), "matcha": (2.9,1.12,1.25), "key": (3.2,1.04,1.13),
}
FACE_NAMES = {
    "neutral":"tenang", "happy":"senang", "excited":"semangat", "annoyed":"cemberut",
    "angry":"marah", "confused":"mikir", "surprised":"kaget", "sad":"sedih",
    "afraid":"panik", "sarcastic":"bangga", "thinking":"mikir", "talking":"tenang",
}


def progress(move, fraction):
    if "_polish" not in move:
        from animation import travel
        return travel(fraction)
    entry, exit = move["_polish"]
    p = clamp(fraction)
    return p*p*(3-2*p) + entry*p*(1-p)**2 - exit*p*p*(1-p)


def blinking(time, seed):
    period = 3.1 + (seed % 23)*.052
    cycle = int(time//period)
    center = cycle*period + .48 + (crc32(f"{seed}/{cycle}".encode())%1320)/1000
    delta = abs(time-center)
    return e_io(1-delta/(.072 if time < center else .112))


def move_points(move):
    return move.get("route") or [(move["x0"],move["y0"]), (move["x1"],move["y1"])]


def can_join(a,b):
    if a["gaya"] not in WALK_RUN or b["gaya"] not in WALK_RUN or abs(a["t1"]-b["t0"]) > .0001:
        return False
    pa,pb = move_points(a),move_points(b)
    av = (pa[-1][0]-pa[-2][0],pa[-1][1]-pa[-2][1])
    bv = (pb[1][0]-pb[0][0],pb[1][1]-pb[0][1])
    product = hypot(*av)*hypot(*bv)
    return (dist(pa[-1],pb[0]) < .01 and product > .01
            and sum(x*y for x,y in zip(av,bv))/product > .70)


class Footwork:
    def __init__(self, moves, scale):
        self.scale = scale
        self.moves = moves
        self.routes = [move_points(m) for m in moves]
        self.lengths = [path_lengths(route) for route in self.routes]
        self.ends = [0.]
        for lengths in self.lengths:
            self.ends.append(self.ends[-1]+lengths[-1])
        self.steps = [[(0.,self.anchor(0,i))] for i in (0,1)]
        total = self.ends[-1]
        step, side = 0., 1
        while step < total - .01:
            slot = min(len(moves)-1,bisect_right(self.ends,step)-1)
            move = moves[slot]
            speed = self.lengths[slot][-1]/(move["t1"]-move["t0"])
            stride = clamp(speed*.29,83*scale,138*scale) if move["gaya"]=="lari" else clamp(speed*.35,52*scale,99*scale)
            step += stride
            if step >= total-.74*stride:
                break
            self.steps[side].append((step,self.anchor(min(total,step+.37*stride),side)))
            side = 1-side
        settle = min(48*scale,total*.18)
        for at in (total-settle,total):
            self.steps[side].append((at,self.anchor(total,side)))
            side = 1-side
        self.contacts = [[] for _ in moves]
        for time in sorted(at for foot in self.steps for at,_ in foot[1:]):
            index = min(len(moves)-1,max(0,bisect_left(self.ends,time)-1))
            move = moves[index]
            lo,hi = 0.,1.
            local = (time-self.ends[index])/max(self.lengths[index][-1],.001)
            for _ in range(26):
                middle = (lo+hi)/2
                if progress(move,middle)<local:
                    lo=middle
                else:
                    hi=middle
            self.contacts[index].append(lerp(move["t0"],move["t1"],(lo+hi)/2))
        self.step_offsets = [tuple(at for at,_ in foot) for foot in self.steps]

    def anchor(self, distance, side):
        index = min(len(self.routes)-1,bisect_right(self.ends,distance)-1)
        x,y = path_position(self.routes[index],self.lengths[index],distance-self.ends[index])
        return x+(side*2-1)*24*self.scale,y

    def sample(self, index, fraction, running):
        distance = self.ends[index]+progress(self.moves[index],fraction)*self.lengths[index][-1]
        feet, lifts, plants = [], [], []
        for foot,offsets in zip(self.steps,self.step_offsets):
            i = bisect_right(offsets,distance)-1
            a,base = foot[i]
            if i+1==len(foot):
                feet.append(base)
                lifts.append(0.)
                plants.append(True)
                continue
            b,target = foot[i+1]
            u = (distance-a)/max(.001,b-a)
            # Keep the foot fixed until toe-off. Shorter aerial phase on a walk.
            hold = lerp(.47,.36,running)
            q = clamp((u-hold)/(1-hold))
            blend = e_io(q)
            height = lerp(29,49,running)*sin(pi*q)**2 * min(1.,(b-a)/(43*self.scale))
            feet.append((lerp(base[0],target[0],blend),lerp(base[1],target[1],blend)))
            lifts.append(-height)
            plants.append(q == 0.)
        stride = max(1., sum(max(0,len(track)-1) for track in self.steps))
        phase = pi * distance / max(1.,self.ends[-1]/stride)
        return feet,lifts,plants,phase


class PolishedAnimation(Animation):
    def __init__(self, base, keys, moves, actor_id, preset, scale):
        # Copy expression cues so compatibility aliases in authored JSON survive.
        keys = [{**k,"ekspresi":FACE_NAMES.get(k["ekspresi"],k["ekspresi"])}
                if "ekspresi" in k else k for k in keys]
        base = {**base,"ekspresi":FACE_NAMES.get(base.get("ekspresi"),base.get("ekspresi","tenang"))}
        super().__init__(base,keys,moves,actor_id)
        variation = (self.seed%29)/28
        self.style = PERSONALITIES.get(preset,(3.25+variation, .62+variation*.42, .75+variation*.32))
        self.gaits = {}
        pending = []
        speeds = [path_lengths(move_points(move))[-1]/(move["t1"]-move["t0"]) for move in moves]
        for i,move in enumerate(moves):
            if move["gaya"] not in WALK_RUN:
                continue
            joined_before = i>0 and can_join(moves[i-1],move)
            joined_after = i+1<len(moves) and can_join(move,moves[i+1])
            speed = speeds[i]
            entry = 2*speeds[i-1]/(speed+speeds[i-1]) if joined_before else 0.
            exit = 2*speeds[i+1]/(speed+speeds[i+1]) if joined_after else 0.
            move["_polish"] = entry,exit
            pending.append(move)
            if not joined_after:
                if any(dist(move_points(m)[0],move_points(m)[-1])>.01 or "lengths" in m for m in pending):
                    gait = Footwork(pending,scale)
                    for index,segment in enumerate(pending):
                        self.gaits[id(segment)] = gait,index
                        segment["_contacts"] = gait.contacts[index]
                pending = []

    def sample(self, st, t, move, p, actor_scale):
        locomotion = move and move["gaya"] in WALK_RUN
        super().sample(st,t,None if locomotion else move,p,actor_scale,authored_arms=False)
        st["polished"] = True
        st["blink"] = 0 if st["expr"]=="tidur" else blinking(t,self.seed)
        period, amplitude, energy = self.style
        breath = 2*pi*t/period + (self.seed%89)*.071
        motion = 0.
        feet = self.gaits.get(id(move))
        st["walking"] = bool(feet)
        if feet:
            gait,index = feet
            run = move["gaya"]=="lari"
            a = e_io((t-gait.moves[0]["t0"])/.26)
            b = e_io((gait.moves[-1]["t1"]-t)/.28)
            gait_strength = a*b
            transitions = [gait.moves[index-1] if index else None,
                           gait.moves[index+1] if index+1<len(gait.moves) else None]
            running = float(run)
            for neighbor,distance in zip(transitions,(t-move["t0"],move["t1"]-t)):
                if neighbor and neighbor["gaya"]!=move["gaya"]:
                    running = lerp((running+float(neighbor["gaya"]=="lari"))/2,running,e_io(distance/.30))
            anchors,lifts,planted,phase = gait.sample(index,p,running)
            st["world_feet"] = anchors
            st["planted"] = planted
            st["foot_lift"] = lifts
            st["phase"] = phase
            toward = 1 if (move["x1"]-move["x0"])*st["flip"]>=0 else -1
            for i,side in enumerate("LR"):
                oppose = cos(phase+i*pi)
                arm = (24-oppose*lerp(28,48,running)*toward,
                       lerp(-19,-57,running)+8*oppose, "m")
                st["arms"][side] = mix_arm(st["arms"][side],arm,gait_strength*(1-st["sit"]))
            st["body_drop"] += gait_strength*(2.8*cos(phase*2)-lerp(1.,4.,running))
            st["lean"] += (lerp(4,10,running)+2.8*cos(phase))*toward*gait_strength
            st["head_shift"] += gait_strength*2.8*cos(phase)
            st["tilt"] -= gait_strength*1.9*cos(phase)
            st["shoulder_sway"] = gait_strength*cos(phase)*lerp(3.0,5.3,running)
            motion = gait_strength*sin(phase-.45)*lerp(4.,8.,running)
        else:
            st["body_drop"] += amplitude*sin(breath)*1.8
            st["lean"] += amplitude*sin(breath*.6)*1.4
            st["head_shift"] += amplitude*sin(breath*.78)*1.6
            st["tilt"] += amplitude*sin(breath*.78)*1.23
            st["look"] = (clamp(st["look"][0]+.13*cos(breath*.57),-1,1),st["look"][1])
            st["shoulder_sway"] = amplitude*cos(breath)*1.45
            for i,side in enumerate("LR"):
                arm,elbow,hand = st["arms"][side]
                st["arms"][side] = (arm+1.9*amplitude*sin(breath+i),elbow+amplitude*cos(breath*.8+i),hand)
        if move is None:
            if not st["sit"] and st.get("legs","stand")=="stand":
                st["world_feet"] = [(st["x"]+side*24*actor_scale,st["y"]) for side in (-1,1)]
                st["planted"] = [True,True]
            next_index = bisect_right(self.move_ends,t)
            if next_index<len(self.moves):
                next_move = self.moves[next_index]
                remaining=next_move["t0"]-t
                if next_move["gaya"]=="lompat" and 0 < remaining < .19:
                    anticipation=sin(pi*(1-remaining/.19))**2
                    st["body_drop"] += 14*anticipation
                    st["lean"] += 5*anticipation
        # Put authored arm tracks last, so dialogue and gait never erase an interaction.
        for side in "LR":
            a,e,hand,weight = self.arms[side].sample(t)
            st["arms"][side] = mix_arm(st["arms"][side],(a,e,hand),weight)
        st["hair_sway"] += motion
        st["bag_sway"] += motion*.53
        return st

    def perform(self, st, time, clip, speaking, direction, eye_lock=False):
        from voiceover import expression
        start,end = clip
        duration = max(.01,end-start)
        envelope = e_io((time-start)/.18) * e_io((end-time)/.24)
        if envelope <= 0:
            return
        energy = self.style[2]
        elapsed = time-start
        # One or two purposeful accents across the line, rather than gestures
        # firing on every amplitude peak.
        pulse = sin(pi*min(1.,elapsed/min(.65,duration)))**2
        if speaking:
            emphasis = float(direction.get("intensity",.4))
            st["tilt"] += (2.6+emphasis*2)*pulse*energy*envelope
            st["head_shift"] += 2.8*pulse*envelope
            st["shoulder_sway"] += 1.4*pulse*envelope
            emotion = expression({"direction":direction})
            if emotion:
                st["face"] = mix_face(st["face"],{emotion:1.},envelope*.93)
                st["expr"] = max(st["face"],key=st["face"].get)
            if not st.get("walking") and not st["sit"] and not any(st["reach"].values()):
                a,e,hand,authored = self.arms["R"].sample(time)
                if authored < .25:
                    arm,elbow,hand=st["arms"]["R"]
                    amount=(16+emphasis*18)*energy*envelope*pulse
                    st["arms"]["R"] = (arm+amount,elbow-amount*.72,hand)
        else:
            st["tilt"] += sin(2*pi*min(1.,elapsed/.62))*1.9*energy*envelope
            if not eye_lock:
                x=direction["look_x"]
                st["look"] = (lerp(st["look"][0],x,envelope*.77),st["look"][1])
                st["head_shift"] += x*3*envelope
