"""Deterministic V10 actor animation layers, sampled in scene time."""
from bisect import bisect_right
from math import atan2, cos, pi, sin
from zlib import crc32

from stik import clamp, e_io, lerp
from navigation import path_position
from tokoh import pose_state


def mix_values(a, b, q):
    return tuple(lerp(x, y, q) for x, y in zip(a, b))


def mix_arm(a, b, q):
    return (*mix_values(a[:2], b[:2], q), a[2] if q < .5 else b[2])


def mix_pose(a, b, q):
    return dict(
        arms={side: mix_arm(a["arms"][side], b["arms"][side], q) for side in "LR"},
        sit=lerp(a["sit"], b["sit"], q),
        lean=lerp(a["lean"], b["lean"], q),
        tilt=lerp(a["tilt"], b["tilt"], q),
        width=lerp(a["width"], b["width"], q),
        drop=lerp(a["drop"], b["drop"], q),
    )


def mix_reach(a, b, q):
    if a and b:
        return mix_values(a, b, q)
    target = a or b
    if target:
        return (*target[:2], target[2] * (1 - q if a else q))
    return None


class Track:
    """On interruption start the new blend from the actual outgoing value."""

    def __init__(self, mix, initial):
        self.mix = mix
        self.entries = [(initial, initial, 0)]
        self.times = [float("-inf")]

    def add(self, t, blend, target):
        source = self.entries[-1][1] if t >= self.times[-1] + self.entries[-1][2] else None
        if source is None:
            value = self.sample(t)
            source = lambda _: value
        self.times.append(t)
        self.entries.append((source, target, blend))

    def sample(self, t):
        i = max(0, bisect_right(self.times, t) - 1)
        source, target, blend = self.entries[i]
        elapsed = t - self.times[i]
        return target(t) if elapsed >= blend else self.mix(source(t), target(t), e_io(elapsed / blend))


def fixed(value):
    return lambda _: value


def pose(name, start):
    def evaluate(t):
        value = pose_state(name, t - start)
        value["width"] = float(value["legs"] == "wide")
        value["drop"] = 0.
        if name == "meraih_bawah":
            value["sit"], value["drop"] = .90, 92.
        return value

    return evaluate


def travel(p):
    """Ease the ends of a move while keeping the middle at constant speed."""
    p = clamp(p)
    edge = .20
    if p > 1 - edge:
        return 1 - travel(1 - p)
    if p < edge:
        u = p / edge
        return edge * u**3 * (1 - .5 * u) / (1 - edge)
    return (p - edge / 2) / (1 - edge)


def gait_stride(style):
    return 205 if style == "lari" else 134


def contact_times(move, scale):
    if "_contacts" in move:
        yield from move["_contacts"]
        return
    distance = move["lengths"][-1] if "lengths" in move else abs(move["x1"] - move["x0"])
    step = gait_stride(move["gaya"]) * scale / 2
    if step <= 0:
        return
    for i in range(1, int(distance / step) + 1):
        fraction = i * step / distance
        if fraction >= 1:
            break
        lo, hi = 0., 1.
        for _ in range(22):
            middle = (lo + hi) / 2
            if travel(middle) < fraction:
                lo = middle
            else:
                hi = middle
        yield lerp(move["t0"], move["t1"], (lo + hi) / 2)


def blink(t, seed):
    cycle = int(t // 2.8)
    center = cycle * 2.8 + .35 + (crc32(f"{seed}/{cycle}".encode()) % 1500) / 1000
    delta = t - center
    return e_io(1 + delta / (.075 if delta < 0 else .13))


def foot_step(distance, stride, side, lift):
    """Plant in world X for half a cycle, then ease the swing to the next plant."""
    phase = (distance / stride + side * .5) % 1
    planted = phase <= .5
    swing = clamp(2 * (phase - .5))
    return stride * (.25 - phase + e_io(swing)), -lift * sin(pi * swing)**2, planted


class Animation:
    def __init__(self, base, keys, moves, actor_id):
        self.seed = crc32(actor_id.encode())
        self.moves = moves
        self.move_ends = [m["t1"] for m in moves]
        self.body = Track(mix_pose, pose(base.get("pose", "diam"), 0))
        self.head = Track(mix_values, fixed(tuple(base.get("kepala", (0, 0)))))
        self.look = Track(mix_values, fixed(tuple(base.get("lihat") or (0, 0))))
        self.arms = {side: Track(mix_arm_layer, fixed((0, 0, "m", 0))) for side in "LR"}
        self.reach = {side: Track(mix_reach, fixed(None)) for side in "LR"}
        self.face = Track(mix_face, fixed({base.get("ekspresi", "senang"): 1}))
        for k in keys:
            t, blend = k["t"], max(0, float(k.get("baur", .28)))
            if "pose" in k:
                self.body.add(t, blend, pose(k["pose"], t))
            if "kepala" in k:
                self.head.add(t, blend, fixed(tuple(k["kepala"] or (0, 0))))
            if "lihat" in k:
                self.look.add(t, blend, fixed(tuple(k["lihat"] or (0, 0))))
            if "ekspresi" in k:
                self.face.add(t, blend, fixed({k["ekspresi"]: 1}))
            for side, name in (("L", "kiri"), ("R", "kanan")):
                arms, reach = k.get("tangan", {}), k.get("jangkau", {})
                if name in arms:
                    self.arms[side].add(t, blend, arm_layer(arms[name], side, t))
                if name in reach:
                    target = reach[name]
                    self.reach[side].add(t, blend, fixed((*target, 1) if target is not None else None))

    def sample(self, st, t, move, p, actor_scale, authored_arms=True):
        body = self.body.sample(t)
        st.update(body)
        st["v10"] = True
        st["feet"] = [(0, 0), (0, 0)]
        st["hop"], st["jump_pose"], st["amp"] = 0, 0, 0
        st["body_drop"] = st.pop("drop") + 1.8 * sin(t * 2.25 + self.seed % 17)
        st["foot_lift"] = [0., 0.]
        st["look"] = self.look.sample(t)
        st["head_shift"], tilt = self.head.sample(t)
        st["tilt"] += tilt
        st["face"] = self.face.sample(t)
        st["expr"] = max(st["face"], key=st["face"].get)
        st["blink"] = 0 if st["expr"] == "tidur" else blink(t, self.seed)
        st["reach"] = {side: self.reach[side].sample(t) for side in "LR"}
        motion = 0.0

        if move and move["gaya"] in ("jalan", "lari"):
            run = move["gaya"] == "lari"
            elapsed, remaining = t - move["t0"], move["t1"] - t
            weight = e_io(min(elapsed, remaining) / min(.26, (move["t1"] - move["t0"]) / 2))
            dx = move["x1"] - move["x0"]
            scale = max(.001, actor_scale)
            route = move.get("route")
            offset = travel(p) * move["lengths"][-1] if route else abs(st["x"] - move["x0"])
            distance = offset / scale
            stride = gait_stride(move["gaya"])
            direction = 1 if dx * st["flip"] >= 0 else -1
            phase = 2 * pi * distance / stride
            st["phase"] = phase
            for i, side in enumerate("LR"):
                foot_x, foot_y, _ = foot_step(distance, stride, i, 44 if run else 25)
                slope = (move["y1"] - move["y0"]) / abs(dx) if dx else 0
                st["foot_lift"][i] = weight * foot_y
                if route:
                    fx, fy = path_position(route, move["lengths"], offset + foot_x * scale)
                    st["feet"][i] = (weight * (fx - st["x"]) * st["flip"] / scale,
                                     weight * (foot_y + (fy - st["y"]) / scale))
                else:
                    st["feet"][i] = (weight * direction * foot_x, weight * (foot_y + slope * foot_x))
                # Legs keep their gait while a gesturing arm overrides its own swing.
                arm = st["arms"][side]
                swing = -cos(phase + i * pi) * (38 if run else 23) * direction
                gait = (24 + swing, -65 if run else 12, "m")
                st["arms"][side] = mix_arm(arm, gait, weight * (1 - st["sit"]))
            st["body_drop"] -= weight * (8 if run else 4) * sin(phase)**2
            st["lean"] += weight * (7 if run else 3) * direction
            motion = weight * sin(phase - .8) * (11 if run else 6) * direction
        elif move and move["gaya"] == "lompat":
            # Flat tangents at takeoff/landing keep elevation and pose continuous.
            jump = sin(pi * p)**2
            st["jump_pose"] = jump
            st["hop"] = -100 * jump * actor_scale
            st["feet"] = [(-21 * jump, -27 * jump), (24 * jump, -42 * jump)]
            st["lean"] += 5 * jump
            for side in "LR":
                a, e, hand = st["arms"][side]
                st["arms"][side] = (a + 73 * jump, e + 20 * jump, hand)
            motion = 8 * sin(2 * pi * p) * jump

        previous = bisect_right(self.move_ends, t) - 1
        if previous >= 0 and self.moves[previous]["gaya"] == "lompat":
            elapsed = t - self.move_ends[previous]
            if elapsed < .28:
                impact = sin(pi * elapsed / .28)**2
                st["body_drop"] += 25 * impact
                st["lean"] += 4 * impact
                motion += 7 * impact

        if authored_arms:
            for side in "LR":
                a, e, hand, weight = self.arms[side].sample(t)
                st["arms"][side] = mix_arm(st["arms"][side], (a, e, hand), weight)
        st["hair_sway"] = motion + 1.8 * sin(3 * t)
        st["bag_sway"] = motion * .58
        return st


def arm_layer(name, side, start):
    if name is None:
        return fixed((0, 0, "m", 0))
    return lambda t: (*pose_state(name, t - start)["arms"][side], 1)


def mix_arm_layer(a, b, q):
    if not a[3]:
        return (*b[:3], b[3] * q)
    if not b[3]:
        return (*a[:3], a[3] * (1 - q))
    return (*mix_arm(a[:3], b[:3], q), lerp(a[3], b[3], q))


def facing_track(keys, initial):
    track = Track(mix_views, fixed({initial: 1.}))
    previous = initial
    for k in keys:
        facing = k.get("hadap", previous)
        if facing != previous:
            track.add(k["t"], .34, fixed({facing: 1.}))
            previous = facing
    return track


def mix_views(a, b, q):
    if ((a.get("kiri") == 1 and b.get("kanan") == 1)
            or (a.get("kanan") == 1 and b.get("kiri") == 1)):
        front = {"depan": 1.}
        return mix_face(a, front, e_io(2*q)) if q < .5 else mix_face(front, b, e_io(2*q-1))
    return mix_face(a, b, q)


def mix_face(a, b, q):
    return {name: lerp(a.get(name, 0), b.get(name, 0), q) for name in dict.fromkeys((*a, *b))}


def reach_arm(shoulder, elbow, hand, upper, lower, target, inverse, bend):
    """Solve the arm towards a world target within its two-bone reach."""
    if not target or not target[2]:
        return elbow, hand
    tx, ty = inverse(*target[:2])
    dx, dy = tx - shoulder[0], ty - shoulder[1]
    distance = (dx * dx + dy * dy)**.5
    if distance < 1e-6:
        dx, dy, distance = 0, 1e-6, 1e-6
    ux, uy = dx / distance, dy / distance
    d = clamp(distance, abs(upper - lower) + .01, upper + lower - .01)
    along = (upper**2 - lower**2 + d**2) / (2 * d)
    offset = max(0, upper**2 - along**2)**.5 * bend
    joint = (shoulder[0] + ux * along - uy * offset, shoulder[1] + uy * along + ux * offset)
    tip = (shoulder[0] + ux * d, shoulder[1] + uy * d)
    def angle(a, b):
        return atan2(b[1] - a[1], b[0] - a[0])

    def turn(start, end):
        return start + ((end - start + pi) % (2 * pi) - pi) * target[2]

    a = turn(angle(shoulder, elbow), angle(shoulder, joint))
    b = turn(angle(elbow, hand), angle(joint, tip))
    joint = (shoulder[0] + upper * cos(a), shoulder[1] + upper * sin(a))
    return joint, (joint[0] + lower * cos(b), joint[1] + lower * sin(b))
