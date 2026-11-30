"""Compile scene goals into actor cues and a deterministic, film-scoped prop ledger."""
from bisect import bisect_right
from copy import deepcopy
from dataclasses import dataclass
from math import ceil, dist

import benda
import interaction_polish as polish
from navigation import Navigation, Obstacle, path_lengths
from stik import Cam, Canvas
from tokoh import HIP_Y, SIT_DROP, casting


SURFACES = {"meja": -140, "sofa": -85, "kursi": -90}
BASE_OFFSETS = {"gelas": 34, "buku": 46, "bola": 38, "kado": 38, "kertas": 46, "pensil": 42}
SEATS = {"sofa": "depan", "kursi": "kanan", "furnitur_map":"depan"}
PROP_STYLE = ("isi", "warna", "buka", "layar", "on", "pita", "aset", "bergerak", "stretch_x")


@dataclass(frozen=True)
class Placement:
    owner: str | None
    hand: str
    point: tuple[float, float]
    world: str


class Item:
    def __init__(self, spec, location):
        self.spec = spec
        self.times = [float("-inf")]
        self.locations = [location]

    def at(self, t):
        return self.locations[bisect_right(self.times, t) - 1]

    def change(self, t, placement):
        if t <= self.times[-1]:
            raise ValueError(f"cue kepemilikan bertumpuk untuk {self.spec['id']}")
        self.times.append(t)
        self.locations.append(placement)


class InteractionDirector:
    def __init__(self, scene, spec, previous):
        self.scene = scene
        self.world = scene.world_name
        config = spec.get("sutradara", {})
        if getattr(scene,"scale_mode",None) in ("v13.1","v13.1-r2"):
            config = {**config,"world_scale":"v13.1"}
        self.navigation = Navigation(self.world, scene.living, spec.get("benda", []), config)
        props = [p for p in spec.get("benda", []) if "id" in p]
        self.props = {p["id"]: p for p in props}
        if len(self.props) != len(props):
            raise ValueError(f"adegan {scene.idx + 1}: ID benda ganda")
        self.spaces = dict(config.get("tempat_duduk", {}))

        self.items = {name: Item(deepcopy(params), pose) for name, (params, pose) in previous.items()}
        self.actors = {}
        self.locations = {}
        self.busy = {}
        self.seated = {}
        self.seat_floors = {}
        self.pending = []
        self.contacts = []
        self.polished_interactions = spec.get("interaction_quality", scene.film.proj.get("interaction_quality")) == polish.MODE
        self.reaches = {}
        self.seat_constraints = {}
        self.foley = []
        self.dialogues = []
        for i, raw in enumerate(spec.get("tokoh", [])):
            actor = deepcopy(raw)
            name = actor.get("id") or actor.get("dasar") or "dreams"
            if name in self.actors:
                raise ValueError(f"ID tokoh ganda: {name}")
            start = actor.pop("mulai_di", "kiri" if i % 2 == 0 else "kanan")
            if start == "lanjut":
                saved = getattr(scene.film, "interactive_actors", {}).get(name)
                if not saved or saved[0] != self.world:
                    raise ValueError(f"{name} tidak memiliki posisi lanjutan pada map {self.world}")
                _, x, y, facing = saved
                x, y = actor.get("x", x), actor.get("y", y)
                actor.setdefault("hadap", facing)
            elif "x" in actor and "y" in actor:
                x, y = actor["x"], actor["y"]
            else:
                x, y = self.navigation.point(actor.get("x", start))
                if i >= 2 and "mulai_di" not in raw and "x" not in actor and not self.navigation.stairs:
                    x += (-1 if i % 2 == 0 else 1) * (i // 2) * 175
            actor["x"], actor["y"] = x, actor.get("y", y)
            actor.setdefault("aksi", [])
            mode = spec.get("animasi",getattr(scene.film,"proj",{}).get("animasi"))
            if self.polished_interactions or actor.get("animasi", mode) == "v13.1":
                actor["animasi"] = "v13.1"
            else:
                actor["animasi"] = "v10"
            self.actors[name] = actor
            self.locations[name] = actor["x"], actor["y"]
            self.busy[name] = 0.
        for name, prop in self.props.items():
            if not prop.get("kelola"):
                continue
            if name in self.items and not prop.get("reset"):
                raise ValueError(f"objek {name} sudah terdaftar, gunakan reset jika disengaja")
            support = prop.get("di_atas")
            x, y = self.item_position(prop, support)
            if y is None:
                raise ValueError(f"objek {name} belum memiliki lokasi")
            owner = prop.get("pemilik")
            hand = self.hand(prop)
            if owner and (owner not in self.actors or self.occupied(owner, hand, 0, skip=name)):
                raise ValueError(f"tangan awal objek {name} tidak tersedia")
            self.items[name] = Item(deepcopy(prop), Placement(owner, hand, (x, y), self.world))
        cues = sorted(((scene.when(cue), cue) for cue in spec.get("interaksi", [])), key=lambda row: row[0])
        for t, cue in cues:
            self.flush(t)
            try:
                self.plan(t, cue)
            except (ValueError, KeyError, TypeError) as error:
                raise ValueError(f"adegan {scene.idx + 1}, t={t:g}, {cue.get('aksi')}: {error}") from error
        self.flush(float("inf"))

    @property
    def persistent(self):
        return {name: (item.spec, item.locations[-1]) for name, item in self.items.items()}

    @staticmethod
    def hand(data, default="kanan"):
        hand = data.get("tangan", default)
        if hand not in ("kiri", "kanan"):
            raise ValueError("tangan harus kiri atau kanan")
        return hand

    def occupied(self, actor, hand, t, skip=None):
        return any(id != skip and (p := item.at(t)).owner == actor and p.hand == hand
                   for id, item in self.items.items())

    def scale(self, actor):
        raw = self.actors[actor]
        base = self.scene.film.cast.get(actor, raw.get("dasar", actor))
        if self.polished_interactions and "skala_dasar" in raw:
            base = {"dasar":base} if isinstance(base,str) else dict(base)
            base["skala_dasar"] = raw["skala_dasar"]
        return raw.get("skala", 1) * casting(base)["skala"]

    def cue(self, actor, t, **fields):
        self.actors[actor]["aksi"].append(dict(t=t, **fields))

    def flush(self, t):
        for when, who, point in tuple(self.pending):
            if when <= t:
                self.locations[who] = point
                self.pending.remove((when, who, point))

    def free(self, actor, t):
        if self.busy[actor] > t + 1e-6:
            raise ValueError(f"aktor {actor} masih menjalankan interaksi hingga {self.busy[actor]:.2f}")

    def move(self, actor, t, goal, style, cue, ignore=(), arrive=None):
        self.free(actor, t)
        if actor in self.seated:
            raise ValueError(f"{actor} harus berdiri sebelum berpindah")
        start = self.locations[actor]
        for a in sorted(self.actors[actor]["aksi"], key=self.scene.when):
            when = self.scene.when(a)
            if when > t or when < self.busy[actor] or "_rute" in a:
                continue
            start = (a.get("ke_x", start[0] + a.get("ke_x_rel", 0)), a.get("ke_y", start[1]))
        padding = cue.get("jarak_aman", 52 * self.scale(actor))
        if "jalur" in cue:
            points = [start, *(self.navigation.point(p) for p in cue["jalur"]), goal]
        else:
            others = [Obstacle(f"tokoh:{name}", x-45*self.scale(name), y-23, x+45*self.scale(name), y+23)
                      for name, (x, y) in self.locations.items()
                      if name != actor and self.busy[name] <= t and self.actors[name].get("tabrakan", True)]
            points = self.navigation.path(start, goal, padding, ignore, others)
        points = [p for i, p in enumerate(points) if not i or p != points[i-1]]
        if len(points) <= 1:
            return t
        length = path_lengths(points)[-1]
        duration = cue.get("durasi", max(.45, length / (420 if style == "lari" else 230)))
        end = t + duration if arrive is None else arrive
        if end <= t:
            raise ValueError("durasi perpindahan harus positif")
        dx = goal[0] - start[0]
        facing = cue.get("hadap", "kiri" if dx < 0 else "kanan" if dx > 0 else "depan")
        self.cue(actor, t, ke_x=goal[0], ke_y=goal[1], durasi=end-t, gaya=style, hadap=facing, _rute=points)
        self.busy[actor] = end
        self.pending.append((end, actor, goal))
        return end

    def item_position(self, prop, support=None):
        anchor = self.props[support] if support else {}
        x = prop.get("x", anchor.get("x", 0))
        floor = self.navigation.surface(x)
        if floor is None and "y" not in prop and "y" not in anchor:
            raise ValueError(f"objek {prop['id']} memerlukan permukaan")
        base = anchor.get("y", floor)
        if support:
            base += SURFACES.get(anchor["jenis"], 0) * anchor.get("skala", 1)
        if "y" in prop:
            return x, prop["y"]
        return x, base - BASE_OFFSETS.get(prop["jenis"], 28) * prop.get("skala", 1)

    def point(self, target, lane=None):
        if isinstance(target, str) and target in self.props:
            prop = self.props[target]
            return self.navigation.point(prop.get("x", 0), prop.get("y", lane))
        return self.navigation.point(target, lane)

    def reach(self, actor, hand, start, contact, release, end, target, check=None, angle=0.):
        self.reaches.setdefault(actor, []).append(polish.Reach(start, contact, release, end, hand, target, angle))
        if check is not None:
            self.contacts.append((contact, actor, hand, check))

    def contact_arm(self, actor, t, hand, point, facing, low=False):
        if self.polished_interactions:
            self.cue(actor, t, hadap=facing, baur=.18)
            if low and actor not in self.seated:
                self.cue(actor, t, pose="meraih_bawah", baur=.36)
                self.cue(actor, t+polish.RELEASE, pose="berdiri", baur=.35)
            self.reach(actor, hand, t+.08, t+polish.CONTACT, t+polish.RELEASE,
                       t+polish.RECOVER, lambda _a,_s,_t: point, point)
            return
        before = {"pose": "meraih_bawah"} if low else {}
        after = {"pose": "berdiri"} if low else {}
        self.cue(actor, t, hadap=facing, jangkau={hand: list(point)}, baur=.32, **before)
        self.cue(actor, t+.62, jangkau={hand: None}, baur=.35, **after)
        self.contacts.append((t+.42, actor, hand, point))

    def plan(self, t, cue):
        action, actor = cue["aksi"], cue["tokoh"]
        self.actors[actor]
        if action == "bicara":
            until = self.scene.when_end(cue, "sampai", t + cue.get("durasi", 1.8))
            self.cue(actor, t, bicara=True, ekspresi=cue.get("ekspresi", "senang"))
            self.cue(actor, until, bicara=False)
            if cue.get("teks"):
                self.dialogues.append(dict(oleh=actor, t=t, sampai=until, teks=cue["teks"]))
            return
        if action == "hadap":
            self.cue(actor, t, hadap=cue["ke"])
            return
        self.free(actor, t)
        latest = t
        if action in ("jalan", "naik", "hindari", "lari"):
            target = cue["ke"]
            pad = cue.get("jarak_aman", 52 * self.scale(actor))
            goal = self.point(target, cue.get("jalur_y"))
            obstacle = self.navigation.obstacle(target, pad) if isinstance(target, str) else None
            if obstacle and not self.navigation.stairs:
                x, y = self.locations[actor]
                if "jalur_y" in cue:
                    goal = goal[0], cue["jalur_y"]
                elif obstacle.left < x < obstacle.right or y >= obstacle.bottom:
                    goal = goal[0], obstacle.bottom + 4
                else:
                    goal = (obstacle.left - 4 if x <= obstacle.left else obstacle.right + 4), goal[1]
            latest = self.move(actor, t, goal, "lari" if action == "lari" else "jalan", cue)
            if "hadap_akhir" in cue:
                self.cue(actor, latest, hadap=cue["hadap_akhir"])
        elif action in ("duduk", "berdiri"):
            latest = self.seat(action, actor, t, cue)
        elif action in ("ambil", "serahkan", "taruh"):
            latest = self.object_action(action, actor, t, cue)
        else:
            raise ValueError(f"aksi tidak dikenal: {action}")
        if latest > self.scene.dur + 1e-6:
            raise ValueError(f"aksi selesai pada {latest:.2f} dtk, melewati akhir adegan")

    def seat(self, action, actor, t, cue):
        if action == "berdiri":
            if actor not in self.seated:
                raise ValueError(f"{actor} belum duduk")
            seat = self.seated.pop(actor)
            if self.polished_interactions and self.seat_constraints.get(actor):
                span = self.seat_constraints[actor][-1]
                span.stand, span.end = t+.15, t+.75
                x,_ = self.locations[actor]
                if span.facing != "depan":
                    x += (-43 if span.facing == "kiri" else 43)*self.scale(actor)
                self.cue(actor, span.stand, pose="berdiri", baur=.6, ke_x=x,
                         ke_y=span.floor, durasi=.6, gaya="geser")
                self.pending.append((span.end, actor, (x,span.floor)))
                self.foley.append((span.end, "stand", actor))
                self.busy[actor] = span.end
                if "ke" in cue:
                    self.flush(span.end)
                    return self.move(actor, span.end, self.point(cue["ke"]), "jalan", cue, (seat,))
                return span.end
            if actor in self.seat_floors:
                self.seat_floors[actor][-1][1] = t + .55
            if getattr(self.scene,"scale_mode",None) == "v13.1-r2" and actor in self.seat_floors:
                x,_ = self.locations[actor]
                ground = self.seat_floors[actor][-1][2]
                self.cue(actor,t,pose="berdiri",baur=.55,ke_x=x,ke_y=ground,durasi=.55,gaya="geser")
                self.pending.append((t+.55,actor,(x,ground)))
                if "ke" in cue:
                    self.flush(t+.55)
            else:
                self.cue(actor, t, pose="berdiri", baur=.55)
            self.foley.append((t + .32, "stand", actor))
            self.busy[actor] = t + .55
            if "ke" in cue:
                return self.move(actor, t+.55, self.point(cue["ke"]), "jalan", cue, ignore=(seat,))
            return t+.55
        seat = cue["ke"]
        if seat in self.seated.values():
            raise ValueError(f"tempat duduk {seat} sudah dipakai")
        hip_offset = (-(HIP_Y + SIT_DROP)) * self.scale(actor) + 1
        if seat in self.spaces:
            x, y, facing = self.spaces[seat]
        elif seat == "sofa_bawaan" and self.world == "ruang_tamu":
            x, y, facing = self.scene.opts.get("sofa_x", -200), -100 + hip_offset, "depan"
        else:
            prop = self.props[seat]
            kind = prop["jenis"]
            facing = SEATS.get(kind,prop.get("seat_facing","depan")) if self.polished_interactions else SEATS[kind]
            if "seat_anchor" in prop:
                dx,dy = prop["seat_anchor"]
            else:
                dx,dy = 0,SURFACES.get(kind,-90)*prop.get("skala",1)
            x = prop.get("x", 0) + dx * (-1 if cue.get("hadap", facing)=="kiri" else 1)
            y = prop.get("y", self.navigation.floor) + dy + hip_offset
        goal = tuple(cue.get("posisi", (x, y)))
        if self.polished_interactions:
            ground = cue.get("_seat_floor", self.props.get(seat, {}).get("y", self.navigation.floor))
            face = cue.get("hadap", facing)
            end = self.move(actor, t, (goal[0],ground), "jalan", cue, (seat,))
            lower, settle = end+.22, end+.90
            self.cue(actor, end, hadap=face, baur=.2)
            self.cue(actor, lower, pose=cue.get("pose","duduk_santai"), ke_x=goal[0],
                     ke_y=goal[1], durasi=settle-lower, gaya="geser", baur=settle-lower)
            seat_point = (goal[0], goal[1] - hip_offset)
            span = polish.Seat(end, lower, settle, float("inf"), float("inf"), seat_point, ground, face)
            self.seat_constraints.setdefault(actor, []).append(span)
            self.pending.append((settle,actor,goal))
            self.foley.append((settle, "sit", actor))
            self.seated[actor], self.busy[actor] = seat, settle
            return settle
        prop = self.props.get(seat, {})
        grounded = getattr(self.scene,"scale_mode",None) == "v13.1-r2" and "seat_anchor" in prop
        ground = prop.get("y",self.navigation.floor)
        end = self.move(actor,t,(goal[0],ground) if grounded else goal,"jalan",cue,(seat,))
        if grounded:
            self.cue(actor,end,pose=cue.get("pose","duduk_santai"),hadap=cue.get("hadap",facing),
                     ke_x=goal[0],ke_y=goal[1],durasi=.55,gaya="geser",baur=.55)
            self.pending.append((end+.55,actor,goal))
        else:
            self.cue(actor,end,pose=cue.get("pose","duduk_santai"),hadap=cue.get("hadap",facing),baur=.55)
        self.foley.append((end + .55, "sit", actor))
        self.seated[actor] = seat
        prop = self.props.get(seat, {})
        if "scale_dimensions" in prop:
            self.seat_floors.setdefault(actor, []).append([end,float("inf"),prop.get("y",self.navigation.floor)])
        self.busy[actor] = end + .55
        return end + .55

    def object_action(self, action, actor, t, cue):
        name = cue["benda"]
        item = self.items[name]
        place = item.at(t)
        if item.times[-1] >= t:
            raise ValueError(f"objek {name} masih dalam transisi")
        hand = self.hand(cue, place.hand)
        if action != "ambil" and (place.owner != actor or hand != place.hand):
            raise ValueError(f"{actor} tidak memegang {name} pada tangan {hand}")
        if action == "serahkan":
            receiver = cue["ke"]
            if actor == receiver:
                raise ValueError("pemberi dan penerima harus berbeda")
            self.free(receiver, t)
            receiver_hand = self.hand({"tangan": cue.get("tangan_penerima", "kanan")})
            if self.occupied(receiver, receiver_hand, t):
                raise ValueError(f"tangan {receiver} sudah memegang benda")
            rx, ry = self.locations[receiver]
            side = 1 if self.locations[actor][0] <= rx else -1
            distance = 101 * (self.scale(actor) + self.scale(receiver))
            goal = tuple(cue.get("posisi", (rx - side * distance, ry)))
            tx = (goal[0] * self.scale(receiver) + rx * self.scale(actor)) / (self.scale(actor) + self.scale(receiver))
            default_contact = (tx, ry - 235 * min(self.scale(actor), self.scale(receiver)))
            if self.polished_interactions:
                source = self.locations[actor] if actor in self.seated else goal
                a_scale,b_scale = self.scale(actor),self.scale(receiver)
                tx = (source[0]*b_scale + rx*a_scale) / (a_scale+b_scale)
                spans = self.seat_constraints
                default_contact = polish.shared_grip(tx,(
                    (source,a_scale,spans[actor][-1] if actor in self.seated else None),
                    ((rx,ry),b_scale,spans[receiver][-1] if receiver in self.seated else None),
                ))
            target = tuple(cue.get("kontak",default_contact))
            end = (t if self.polished_interactions and actor in self.seated else
                   self.move(actor, t, goal, "jalan", cue, (f"tokoh:{receiver}",)))
            face_a, face_b = ("kanan", "kiri") if side > 0 else ("kiri", "kanan")
            self.contact_arm(actor, end, hand, target, face_a)
            self.contact_arm(receiver, end, receiver_hand, target, face_b)
            self.busy[receiver] = end+.97
            new = Placement(receiver, receiver_hand, target, self.world)
        else:
            if action == "ambil":
                if place.owner or place.world != self.world or self.occupied(actor, hand, t):
                    raise ValueError(f"{name} atau tangan {hand} tidak tersedia")
                target = place.point
            else:
                destination = cue["ke"]
                if isinstance(destination, str) and destination in self.props:
                    clean = {k: v for k, v in item.spec.items() if k not in ("x", "y")}
                    target = self.item_position(clean, destination)
                elif isinstance(destination, (list, tuple)):
                    target = self.point(destination)
                else:
                    x, y = self.point(destination)
                    target = x, y - BASE_OFFSETS.get(item.spec["jenis"], 28) * item.spec.get("skala", 1)
            side = 1 if self.locations[actor][0] <= target[0] else -1
            scale = self.scale(actor)
            ground = self.navigation.surface(target[0])
            if ground is None:
                raise ValueError("tidak ada tempat berdiri di dekat objek")
            reach_floor = (cue.get("posisi", self.locations[actor])[1]
                           if self.polished_interactions and not self.navigation.stairs else ground)
            low = target[1] > reach_floor - 130 * scale
            px = target[0] - (65 if low else 87) * side * scale
            support = cue.get("di_atas", item.spec.get("di_atas") if action == "ambil" else cue["ke"])
            pad = cue.get("jarak_aman", 52 * scale)
            obstacle = self.navigation.obstacle(support, pad)
            if obstacle and not self.navigation.stairs:
                ground = max(ground, obstacle.bottom + 5)
            goal = tuple(cue.get("posisi", (px, ground)))
            face = "kanan" if side > 0 else "kiri"
            end = (t if self.polished_interactions and actor in self.seated else
                   self.move(actor, t, goal, "jalan", cue))
            ox, oy = item.spec.get("offset_genggam", (0, 0))
            if self.polished_interactions:
                ox, oy = polish.rotated((ox, oy), item.spec.get("rot", 0))
            grip = tuple(cue.get("kontak", (target[0] - ox, target[1] - oy)))
            self.contact_arm(actor, end, hand, grip, face, low)
            new = Placement(actor if action == "ambil" else None, hand, target, self.world)
        contact = end + .42
        self.foley.append((contact, {"ambil":"pickup", "taruh":"putdown", "serahkan":"handoff"}[action], actor))
        item.change(contact, new)
        self.busy[actor] = end + .97
        return end + .97

    def validate(self, actors):
        for t, name, hand, point in self.contacts:
            actor = actors[name]
            c = Canvas(4, 4, 1, Cam(0, 0, 1), 1)
            hands = actor.draw_rig(c, t, actor.state(t))
            grip = hands["L" if hand == "kiri" else "R"]["pos"]
            if not actor.visible(t) or dist(grip, point) > 8:
                raise ValueError(f"adegan {self.scene.idx + 1}: {name} tidak bisa menjangkau {point} pada {t:.2f}s")
        collidable = [a for name, a in actors.items() if self.actors[name].get("tabrakan", True)]
        for i, a in enumerate(collidable):
            for b in collidable[i+1:]:
                width = 44 * (self.scale(a.id) + self.scale(b.id))
                box = Obstacle("aktor", -width, -29, width, 29)
                previous = None
                for frame in range(ceil(self.scene.dur * self.scene.fps) + 1):
                    t = frame / self.scene.fps
                    if not a.visible(t) or not b.visible(t):
                        previous = None
                        continue
                    ax, ay = a.pos(t)[:2]
                    bx, by = b.pos(t)[:2]
                    point = (ax - bx, ay - by)
                    if box.blocks(previous or point, point):
                        raise ValueError(f"adegan {self.scene.idx + 1}: {a.id} dan {b.id} bertabrakan pada {t:.2f}s")
                    previous = point

    def held_pose(self, item, grip):
        p = item.spec
        angle = p.get("rot", 0)
        dx, dy = p.get("offset_genggam", (0, 0))
        if self.polished_interactions:
            angle += grip.get("object_angle", 0)
            dx, dy = polish.rotated((dx, dy), angle)
        x,y = grip["pos"]
        return x + dx, y + dy, angle

    def props_to_draw(self, c, t, grips, layer, owner=None):
        for item in self.items.values():
            placement = item.at(t)
            p = item.spec
            if self.polished_interactions and placement.owner != owner:
                continue
            expected = "depan" if placement.owner else p.get("lapis", "depan")
            if expected != layer:
                continue
            if placement.owner:
                key = ("L" if placement.hand == "kiri" else "R")
                actor = grips.get(placement.owner)
                if not actor:
                    continue
                x, y, angle = self.held_pose(item, actor[key])
            elif self.world == placement.world:
                x, y = placement.point
                angle = p.get("rot", 0)
            else:
                continue
            style = {k: p[k] for k in PROP_STYLE if k in p}
            for key in ("isi", "warna", "pita"):
                if isinstance(style.get(key), list):
                    style[key] = tuple(style[key])
            benda.gambar(c, p["jenis"], x, y, p.get("skala", 1), angle, t, **style)
