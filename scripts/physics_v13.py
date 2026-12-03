"""Deterministic screen-plane physics, in world units with positive Y down."""

from dataclasses import dataclass, asdict
from math import hypot, isfinite

HZ = 120
DT = 1 / HZ
SAMPLES_PER_TICK = 400
MATERIALS = {
    "wood": (.65, .24), "plastic": (.42, .39), "metal": (.32, .28),
    "rubber": (.72, .78), "stone": (.66, .16), "glass": (.27, .25), "cloth": (.85, .06),
}
EPSILON = .00001


@dataclass
class Body:
    id: str
    x: float
    y: float
    w: float
    h: float
    kind: str = "dynamic"
    material: str = "wood"
    vx: float = 0
    vy: float = 0
    ax: float = 0
    ay: float = 0
    mass: float = 1
    layer: int = 1
    mask: int = 65535
    trigger: bool = False
    angle: float = 0
    omega: float = 0
    roll: bool = False
    sleeping: bool = False
    rest: int = 0
    ground: str | None = None

    def __post_init__(self):
        if (not self.id or self.kind not in ("dynamic", "static", "kinematic") or self.material not in MATERIALS
                or not all(isfinite(v) for v in (self.x, self.y, self.w, self.h, self.mass, self.vx,
                                                  self.vy, self.ax, self.ay, self.angle, self.omega))
                or min(self.w, self.h, self.mass) <= 0):
            raise ValueError(f"Body V13 invalid: {self.id}")

    @property
    def inverse_mass(self):
        return 1 / self.mass if self.kind == "dynamic" else 0.


def swept_point(x, y, dx, dy, w, h):
    """Swept point versus an origin-centered AABB, returning contact time and normal."""
    enter, leave = -float("inf"), float("inf")
    normal = (0, 0)
    for axis, (start, delta, half) in enumerate(((x, dx, w), (y, dy, h))):
        if abs(delta) < EPSILON:
            if abs(start) >= half:
                return None
            continue
        a, b = sorted(((-half - start) / delta, (half - start) / delta))
        if a > enter:
            enter = a
            sign = -1 if delta > 0 else 1
            normal = (sign, 0) if axis == 0 else (0, sign)
        leave = min(leave, b)
    if enter <= leave and -EPSILON <= enter <= 1 and leave >= 0:
        return max(0., enter), normal
    return None


def overlap(a, b):
    dx, dy = a.x - b.x, a.y - b.y
    ox, oy = a.w + b.w - abs(dx), a.h + b.h - abs(dy)
    if ox <= EPSILON or oy <= EPSILON:
        return None
    if ox < oy:
        return ox, (1 if dx >= 0 else -1, 0)
    return oy, (0, 1 if dy >= 0 else -1)


class World:
    def __init__(self, bodies, gravity=1700):
        self.bodies = {body.id: body for body in bodies}
        if len(self.bodies) != len(bodies) or gravity < 0 or not isfinite(gravity):
            raise ValueError("World V13: ID ganda atau gravitasi invalid")
        self.gravity = gravity
        self.tick = 0
        self.events = []
        self.contacts = set()
        self.max_penetration = 0.
        self.penetration_count = 0

    def impulse(self, name, x, y):
        body = self.bodies[name]
        body.vx += x * body.inverse_mass
        body.vy += y * body.inverse_mass
        body.sleeping = False
        body.rest = 0

    def emit(self, kind, a, b, intensity=0.):
        self.events.append(dict(type=kind, sample=self.tick * SAMPLES_PER_TICK,
                                actor=a.id, object=b.id, position=[a.x, a.y],
                                material=b.material, intensity=intensity))

    def pairs(self, duration):
        intervals = []
        for body in self.bodies.values():
            dx, dy = (body.vx * duration, body.vy * duration) if body.kind != "static" else (0, 0)
            intervals.append((body.x + min(0, dx) - body.w, body.x + max(0, dx) + body.w,
                              body.y + min(0, dy) - body.h, body.y + max(0, dy) + body.h, body.id))
        active = []
        for left, right, top, bottom, name in sorted(intervals):
            a = self.bodies[name]
            active = [row for row in active if row[0] >= left - EPSILON]
            for _, other_top, other_bottom, other_name in active:
                b = self.bodies[other_name]
                if ((a.inverse_mass or b.inverse_mass or a.trigger or b.trigger)
                        and top <= other_bottom + EPSILON and bottom >= other_top - EPSILON
                        and a.layer & b.mask and b.layer & a.mask):
                    yield a, b
            active.append((right, top, bottom, name))

    def advance(self, duration):
        for body in self.bodies.values():
            if body.kind != "static":
                dx = body.vx * duration
                body.x += dx
                body.y += body.vy * duration
                if body.roll:
                    body.angle += body.omega * duration * 57.2957795

    def respond(self, a, b, normal):
        nx, ny = normal
        mass = a.inverse_mass + b.inverse_mass
        vx, vy = a.vx - b.vx, a.vy - b.vy
        into = vx * nx + vy * ny
        if into >= 0 or not mass:
            return
        friction_a, bounce_a = MATERIALS[a.material]
        friction_b, bounce_b = MATERIALS[b.material]
        restitution = min(bounce_a, bounce_b) if into < -75 else 0.
        j = -(1 + restitution) * into / mass
        tx, ty = -ny, nx
        drag = j * (friction_a * friction_b)**.5
        spin_a = 2 * a.inverse_mass if a.roll else 0.
        spin_b = 2 * b.inverse_mass if b.roll else 0.
        slip = vx * tx + vy * ty - a.omega * a.h - b.omega * b.h
        tangent = max(-drag, min(drag, -slip / (mass + spin_a + spin_b)))
        a.omega -= tangent * spin_a / a.h
        b.omega -= tangent * spin_b / b.h
        a.vx += (j * nx + tangent * tx) * a.inverse_mass
        a.vy += (j * ny + tangent * ty) * a.inverse_mass
        b.vx -= (j * nx + tangent * tx) * b.inverse_mass
        b.vy -= (j * ny + tangent * ty) * b.inverse_mass
        if not restitution and ny and a.inverse_mass and ny < 0:
            a.ground = b.id
        if not restitution and ny and b.inverse_mass and ny > 0:
            b.ground = a.id
        if -into > 75:
            moving, other = (a,b) if a.inverse_mass else (b,a)
            self.emit("object_impact", moving, other, min(1., -into / 900))
            for body in (a,b):
                if body.inverse_mass:
                    body.sleeping, body.rest = False, 0

    def step(self):
        self.tick += 1
        for body in self.bodies.values():
            if body.inverse_mass and not body.sleeping:
                body.vx += body.ax * DT
                body.vy += (self.gravity + body.ay) * DT
                body.ground = None
        touching = {}
        remaining = DT
        for _ in range(12):
            first = None
            for a,b in self.pairs(remaining):
                contact = overlap(a,b)
                vx, vy = (a.vx - b.vx) * remaining, (a.vy - b.vy) * remaining
                hit = (0., contact[1]) if contact else swept_point(a.x-b.x, a.y-b.y, vx, vy, a.w+b.w, a.h+b.h)
                if hit is None:
                    continue
                pair = tuple(sorted((a.id,b.id)))
                if a.trigger or b.trigger:
                    touching[pair] = (a,b)
                    continue
                if any(body.sleeping for body in (a,b)) and not (vx or vy) and not contact:
                    continue
                if first is None or (hit[0], pair) < first[:2]:
                    first = (*hit[:1], pair, a, b, hit[1], contact)
            if first is None:
                self.advance(remaining)
                break
            fraction, pair, a,b, normal, penetration = first
            self.advance(remaining * fraction)
            remaining *= 1 - fraction
            touching[pair] = (a,b)
            if penetration:
                depth, (nx,ny) = penetration
                self.max_penetration = max(self.max_penetration, depth)
                self.penetration_count += 1
                weight = a.inverse_mass + b.inverse_mass
                for body, sign in ((a,1),(b,-1)):
                    body.x += sign * nx * (depth + EPSILON) * body.inverse_mass / weight
                    body.y += sign * ny * (depth + EPSILON) * body.inverse_mass / weight
            self.respond(a,b,normal)
            if remaining <= EPSILON:
                break

        for body in self.bodies.values():
            support = self.bodies.get(body.ground)
            if body.sleeping and support and abs(body.x-support.x) < body.w+support.w:
                touching[tuple(sorted((body.id,support.id)))] = (body,support)
            if body.sleeping and (not support or support.vx or support.vy or abs(body.x-support.x) >= body.w+support.w):
                body.sleeping, body.rest = False, 0
            if body.roll and body.ground and not body.sleeping and support is not None:
                body.omega *= .977
                body.vx = support.vx + (body.vx-support.vx)*.977
            if body.inverse_mass and body.ground and support.kind == "static" and hypot(body.vx, body.vy) < 2 and abs(body.omega * body.h) < 2:
                body.rest += 1
                if body.rest >= 18:
                    body.vx = body.vy = body.omega = 0.
                    body.sleeping = True
            else:
                body.rest = 0
        for pair in sorted(touching.keys() - self.contacts):
            self.emit("contact_begin", *touching[pair])
        for pair in sorted(self.contacts - touching.keys()):
            self.emit("contact_end", *(self.bodies[name] for name in pair))
        self.contacts = set(touching)

    def snapshot(self):
        return dict(tick=self.tick, gravity=self.gravity, contacts=sorted(self.contacts),
                    bodies=[asdict(self.bodies[name]) for name in sorted(self.bodies)])

    @classmethod
    def restore(cls, snapshot):
        world = cls([Body(**row) for row in snapshot["bodies"]], snapshot["gravity"])
        world.tick = snapshot["tick"]
        world.contacts = {tuple(pair) for pair in snapshot["contacts"]}
        return world
