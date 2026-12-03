"""Contact timing and rig constraints for the opt-in Phase 3 director."""
from dataclasses import dataclass
from math import cos, pi, radians, sin, sqrt
from typing import Callable

from stik import Cam, Canvas, clamp, lerp
from tokoh import SIT_DROP

MODE = "v13.1"
CONTACT = .42
RELEASE = .62
RECOVER = .97


def smooth(value):
    value = clamp(value)
    return value * value * (3 - 2 * value)


@dataclass(frozen=True)
class Reach:
    start: float
    contact: float
    release: float
    end: float
    hand: str
    target: Callable
    angle: float = 0.

    def amount(self, t):
        return smooth((t - self.start) / (self.contact - self.start)) * (
            1 - smooth((t - self.release) / (self.end - self.release)))


def rotated(offset, angle):
    x, y = offset
    a = radians(angle)
    return x * cos(a) - y * sin(a), x * sin(a) + y * cos(a)


@dataclass
class Seat:
    prepare: float
    lower: float
    settle: float
    stand: float
    end: float
    point: tuple
    floor: float
    facing: str

    def apply(self, state, t, scale):
        state["seat_constraint"] = self
        lowering = smooth((t - self.lower) / (self.settle - self.lower))
        rising = smooth((t - self.stand) / (self.end - self.stand)) if t >= self.stand else 0.
        state["seat_weight"] = lowering * (1 - rising)
        prep = smooth((t - self.prepare) / max(.01, self.lower - self.prepare))
        effort = prep * (1 - lowering) + 4 * rising * (1 - rising)
        idle = sin(t * 2.0)
        state["lean"] += 7 * effort + state["seat_weight"] * idle * .7
        state["tilt"] -= 3 * effort
        flip = -1 if self.facing == "kiri" else 1
        state["seat_feet"] = []
        for i,x in enumerate((-31, 31) if self.facing == "depan" else (-7, 7)):
            step = smooth((t-self.prepare-.06*i) / max(.01,self.lower-self.prepare-.06*i))
            extension = 43 * step if self.facing != "depan" else 0.
            lift = 8 * sin(step * pi)
            state["seat_feet"].append((self.point[0] + flip * (extension+x)*scale, self.floor-lift))


def apply(director, actor, state, t):
    for seat in director.seat_constraints.get(actor.id, ()):
        if seat.prepare <= t < seat.end:
            seat.apply(state, t, state["s"] * actor.tk.p["skala"])
            break
    for reach in director.reaches.get(actor.id, ()):
        if not reach.start <= t < reach.end:
            continue
        weight = reach.amount(t)
        side = "L" if reach.hand == "kiri" else "R"
        point = reach.target(actor, state, t)
        state["reach"][side] = (*point, weight)
        if reach.angle:
            state.setdefault("held_angles", {})[side] = reach.angle * weight
        state["look"] = (lerp(state["look"][0], clamp((point[0]-state["x"])/90, -1, 1), weight),
                         lerp(state["look"][1], .35, weight*.55))


def mouth_world(state, scale):
    """Profile mouth uses the same head and body transforms as the renderer."""
    sign = -1 if state["hadap"] == "kiri" else 1
    tilt, lean = radians(state["tilt"]), radians(state["lean"])
    mx = state["head_shift"] + 59*cos(tilt) - 42*sin(tilt)
    my = 59*sin(tilt) + 42*cos(tilt) - 375
    my += SIT_DROP * state["sit"] + state["body_drop"]
    sx, sy = state["squash"]
    return (state["x"] + sign * scale * sx * (mx*cos(lean)-my*sin(lean)),
            state["y"] + scale * sy * (mx*sin(lean)+my*cos(lean)))


def align_seat(state, hip_height, scale):
    """Correct only the body pivot. Feet stay in world coordinates."""
    constraint = state.get("seat_constraint")
    if not constraint:
        return state
    lean = radians(state["lean"])
    sy = state["squash"][1]
    drop = state["sit"] * SIT_DROP + state["body_drop"]
    pivot_y = state["y"] + (hip_height + drop) * cos(lean) * scale * sy
    correction = (constraint.point[1] - pivot_y) * state["seat_weight"]
    return dict(state, body_drop=state["body_drop"] + correction / (cos(lean) * scale * sy))


def cabin_panel(kind, openness):
    from world_scale import H, VEHICLES
    width, height, _ = (value*H for value in VEHICLES[kind])
    hinge = .245*width
    edge = (.065 + .065*openness)*width
    points = [(hinge,-.47*height),(edge,-(.47-.04*openness)*height),
              (edge,-(.19-.05*openness)*height),(hinge,-.19*height)]
    handle = (edge + .04*width, -.36*height)
    return points, handle


def shared_grip(x, participants):
    bounds = []
    for position, scale, seat in participants:
        px, py = position
        shoulder = py - 265 * scale if seat is None else seat.point[1] - 115 * scale
        vertical = sqrt(max(0., (122 * scale)**2 - (x-px)**2))
        bounds.append((shoulder-vertical,shoulder+vertical))
    return x, (max(a for a,_ in bounds) + min(b for _,b in bounds)) / 2


def probe_rig(actor, t):
    state = actor.state(t)
    geometry = state.setdefault("interaction_geometry", {})
    canvas = Canvas(4, 4, 1, Cam(0, 0, 1), 1)
    return state, actor.draw_rig(canvas,t,state), geometry
