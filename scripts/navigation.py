"""Authoring geometry for the 2D renderer's ground and walkable lanes."""
from bisect import bisect_right
from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import combinations
from math import dist

from mountain import ROUTE
from stik import clamp, lerp

# Half width and depth of the ground footprint, in world units at scale 1.
SOLID = {"sofa": (165, 28), "meja": (130, 28), "kursi": (50, 20),
         "lemari": (95, 24), "kulkas": (95, 24), "kardus": (48, 24),
         "mobil": (160, 35), "truk": (165, 40), "bus": (220, 40), "tenda": (172, 28)}
LANDMARKS = {"awal": -460, "tengah": 0, "akhir": 460, "kiri": -460, "kanan": 460}
STAIRS = {"awal": 140, "tengah": 555, "akhir": 865, "kiri": 140, "kanan": 865,
          **{f"tangga_{i}": x for i, (x, _, _, _) in enumerate(ROUTE[1:8], 1)}}


@dataclass(frozen=True)
class Obstacle:
    id: str
    left: float
    top: float
    right: float
    bottom: float

    def expand(self, padding):
        # Lane depth is projected more shallowly than horizontal width.
        depth = padding * .58
        return Obstacle(self.id, self.left - padding, self.top - depth,
                        self.right + padding, self.bottom + depth)

    def blocks(self, a, b):
        """Swept segment vs inclusive axis-aligned footprint."""
        enter, leave = 0., 1.
        for start, end, low, high in zip(a, b, (self.left, self.top), (self.right, self.bottom)):
            delta = end - start
            if abs(delta) < 1e-8:
                if not low <= start <= high:
                    return False
                continue
            first, last = sorted(((low - start) / delta, (high - start) / delta))
            enter, leave = max(enter, first), min(leave, last)
            if enter > leave:
                return False
        return True

    def corners(self):
        return [(x, y) for x in (self.left - 2, self.right + 2)
                for y in (self.top - 2, self.bottom + 2)]


class Navigation:
    def __init__(self, map_name, living, props, config):
        self.stairs = map_name == "obby" and living
        default_y = -18 if map_name == "hutan" and living else 0
        self.floor = config.get("lantai", default_y)
        self.lanes = config.get("jalur_y", [self.floor, self.floor + 160])
        self.landmarks = {**(STAIRS if self.stairs else LANDMARKS), **config.get("titik", {})}
        self.obstacles = []
        if config.get("world_scale") == "v13.1":
            if map_name == "rumah_depan":
                from world_scale import REFERENCE
                wall, door = REFERENCE["house_width"]/2,REFERENCE["door_width"]/2
                self.obstacles.extend((Obstacle("fasad-kiri",-wall,-90,-door,-8),
                                       Obstacle("fasad-kanan",door,-90,wall,-8)))
            elif map_name == "kota" and "jalur_y" not in config:
                self.lanes = [self.floor,205]
        if map_name == "lobi" and living:
            self.obstacles.append(Obstacle("air_mancur", -50, -60, 50, 32))
        for i, prop in enumerate(props):
            kind = prop["jenis"]
            bounds = prop.get("halang", SOLID.get(kind))
            if bounds is True:
                bounds = SOLID.get(kind, (55, 24))
            if bounds and not prop.get("kelola"):
                w, d = bounds
                x, y, s = prop.get("x", 0), prop.get("y", self.floor), prop.get("skala", 1)
                self.obstacles.append(Obstacle(prop.get("id", f"benda-{i}"), x-w*s, y-d*s, x+w*s, y+d*s))

    def obstacle(self, name, padding):
        return next((o.expand(padding) for o in self.obstacles if o.id == name), None)

    def surface(self, x, near_y=None):
        if not self.stairs:
            return self.floor
        levels = [y for center, y, width, _ in ROUTE if abs(x - center) <= width / 2 + .001]
        if not levels:
            return None
        return min(levels, key=lambda y: abs(y - near_y)) if near_y is not None else min(levels)

    def point(self, target, lane=None):
        if isinstance(target, str):
            if target not in self.landmarks:
                raise ValueError(f"titik tujuan tidak dikenal: {target}")
            target = self.landmarks[target]
        if isinstance(target, (list, tuple)):
            return tuple(target)
        y = self.surface(target) if lane is None or self.stairs else lane
        if y is None:
            raise ValueError(f"tidak ada permukaan di x={target}")
        return target, y

    def path(self, start, goal, padding, ignore=(), extra=()):
        start, goal = tuple(start), tuple(goal)
        if dist(start, goal) < .01:
            return [start]
        blocks = [o.expand(padding) for o in (*self.obstacles, *extra) if o.id not in ignore]
        if self.stairs:
            points = self.stair_path(start, goal)
            if any(o.blocks(a, b) for a, b in zip(points, points[1:]) for o in blocks):
                raise ValueError("jalur tangga tertutup rintangan")
            return points
        ymin, ymax = self.lanes
        # Include the floor/lane projection of each relevant corner so the graph
        # can find a route along a boundary of the walkable strip.
        nodes = [start, goal]
        for o in blocks:
            nodes.extend((x, clamp(y, ymin, ymax)) for x, y in o.corners())
        edges = [[] for _ in nodes]
        for i, j in combinations(range(len(nodes)), 2):
            a, b = nodes[i], nodes[j]
            if not any(o.blocks(a, b) for o in blocks):
                cost = dist(a, b)
                edges[i].append((cost, j))
                edges[j].append((cost, i))
        queue, best = [(0., 0, ())], {0: 0.}
        while queue:
            cost, i, prefix = heappop(queue)
            if cost > best[i]:
                continue
            path = (*prefix, nodes[i])
            if i == 1:
                return list(path)
            for size, j in edges[i]:
                total = cost + size
                if total < best.get(j, float("inf")):
                    best[j] = total
                    heappush(queue, (total, j, path))
        raise ValueError(f"jalur dari {start} ke {goal} tertutup rintangan")

    def stair_path(self, start, goal):
        x0, y0 = start
        x1, y1 = goal
        if x1 < x0:
            return self.stair_path(goal, start)[::-1]
        points = [start]
        support = x0
        height = y0
        for x, y, width, _ in ROUTE:
            left, right = x - width / 2, x + width / 2
            if right <= x0 or left >= x1:
                continue
            if left > support + .01 or abs(y - height) > 86:
                raise ValueError("jalur terputus, gunakan gerak lompat manual")
            if y != height:
                lead = max(points[-1][0], left - 42)
                end = min(x1, left + 42)
                if lead > points[-1][0]:
                    points.append((lead, height))
                if end > points[-1][0]:
                    points.append((end, y))
                height = y
            support = max(support, right)
        if support < x1 or self.surface(x1, y1) is None:
            raise ValueError("tujuan tangga berada di luar permukaan pijak")
        if points[-1] != goal:
            points.append(goal)
        return points


def path_lengths(points):
    lengths = [0.]
    for a, b in zip(points, points[1:]):
        lengths.append(lengths[-1] + dist(a, b))
    return lengths


def path_position(points, lengths, offset):
    if offset <= 0:
        a, b = points[:2]
        amount = offset / lengths[1]
    elif offset >= lengths[-1]:
        a, b = points[-2:]
        amount = 1 + (offset - lengths[-1]) / (lengths[-1] - lengths[-2])
    else:
        i = bisect_right(lengths, offset) - 1
        a, b = points[i:i+2]
        amount = (offset - lengths[i]) / (lengths[i+1] - lengths[i])
    return lerp(a[0], b[0], amount), lerp(a[1], b[1], amount)
