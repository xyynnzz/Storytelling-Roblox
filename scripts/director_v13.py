"""Compile V13 action dependencies and bake physics for the Classic 2D renderer."""

from copy import deepcopy
from math import ceil, dist, sqrt
import random
from pathlib import Path
from time import perf_counter

from animation import contact_times, travel
from navigation import Obstacle, SOLID, path_lengths, path_position
from audio_timeline import RATE, samples, write_json
from interactions import InteractionDirector
import interaction_polish as polish
from mountain import ROUTE
from physics_v13 import Body, HZ, MATERIALS, SAMPLES_PER_TICK, World


V101 = {
    "walk":"jalan", "run":"lari", "climb":"naik", "sit":"duduk", "stand":"berdiri",
    "pickup":"ambil", "place":"taruh", "handoff":"serahkan", "face":"hadap",
}
PROP_ACTIONS = {"push", "pull", "open", "close", "drop", "drive"}
VEHICLE_APPROACH = .39
VEHICLES = {"mobil", "bus", "truk", "sepeda", "motor"}
FOOT_MATERIAL = {"wood":"wood", "stone":"stone", "rubber":"concrete", "plastic":"concrete",
                 "metal":"concrete", "glass":"concrete", "cloth":"grass"}
MAP_MATERIAL = {"obby":"stone", "cafe_game":"wood", "rumah":"wood", "hutan":"cloth"}


def action_graph(spec):
    """Check the whole graph before modifying the interaction ledger."""
    rows = spec.get("actions", [])
    expected = {row["id"] for row in rows}
    if len(expected) != len(rows) or "" in expected:
        raise ValueError("Action ID V13 harus unik dan terisi")
    pending = list(rows)
    known, ordered = set(), []
    while pending:
        ready = [row for row in pending if set(row.get("after", [])) <= known]
        if not ready:
            raise ValueError("Dependency aksi V13 berputar atau tidak dikenal")
        for row in ready:
            if not row.get("actor") or not row.get("action"):
                raise ValueError("Action V13 memerlukan actor dan action")
            pending.remove(row)
            known.add(row["id"])
            ordered.append(row)
    return ordered


def jump_duration(start, end, gravity, speed, jump_speed):
    if gravity <= 0:
        raise ValueError("Lompatan V13 memerlukan gravitasi positif")
    discriminant = jump_speed**2 + 2 * gravity * (end[1] - start[1])
    if discriminant < 0:
        raise ValueError("Platform lebih tinggi dari kemampuan lompatan")
    runtime = (jump_speed + sqrt(discriminant)) / gravity
    if abs(end[0] - start[0]) > speed * runtime:
        raise ValueError("Celah melebihi jarak lompatan V13")
    return runtime


class ActionDirector(InteractionDirector):
    def __init__(self, scene, spec, previous):
        self.actions = []
        self.effects = []
        self.riders = {}
        self.cabin_moves = {}
        self.cabin_doors = {}
        self.cabin_crossings = {}
        self.motion = {}
        self.doors = {}
        self.releases = {}
        self.config = spec.get("physics", {})
        self.gravity = float(self.config.get("gravity", 1700))
        self.surface = self.config.get("material", MAP_MATERIAL.get(scene.world_name, "stone"))
        if self.surface not in MATERIALS:
            raise ValueError(f"Material map V13 tidak dikenal: {self.surface}")
        super().__init__(scene, spec, previous)
        pending = action_graph(spec)
        finished = {}
        clock = 0.
        while pending:
            ready = [row for row in pending if set(row.get("after", ())) <= finished.keys()]
            def start(row):
                authored = scene.when(row.get("start", 0))
                return max(clock, authored, self.busy.get(row["actor"], 0),
                           *[finished[key] for key in row.get("after", ())])
            row = min(ready,key=start)
            clock = start(row)
            self.flush(clock)
            finished[row["id"]] = self.compile(row, clock)
            pending.remove(row)
        self.plan_npcs(spec)
        self.flush(float("inf"))

    def plan_npcs(self, spec):
        rng = random.Random(self.config.get("seed", self.scene.idx))
        # Ambient figures are opt-in; scripted actors retain priority.
        for actor, data in self.actors.items():
            settings = data.get("npc")
            if not isinstance(settings, dict) or not settings.get("route"):
                continue
            if any(row["actor"] == actor for row in self.actions):
                continue
            route = list(settings["route"])
            t = float(settings.get("start", rng.uniform(.35, 1.2)))
            count = max(0, min(8, int(settings.get("legs", len(route)))))
            for index in range(count):
                self.flush(t)
                goal = self.navigation.point(route[index % len(route)])
                if dist(self.locations[actor], goal) < 1:
                    continue
                duration = max(.65, dist(self.locations[actor], goal) / 145)
                if t + duration + .3 > self.scene.dur:
                    break
                try:
                    t = self.move(actor, t, goal, "jalan", {"durasi":duration})
                except ValueError as error:
                    self.effect("navigation_blocked",t,actor)
                    self.scene.warn.append(f"NPC {actor}: {error}")
                t += rng.uniform(.55, 1.8)

    def effect(self, kind, t, actor, target=None, material=None, intensity=.5):
        point = self.locations.get(actor, (0,0))
        self.effects.append(dict(type=kind, sample=samples(t), actor=actor, object=target, position=list(point),
                                 material=material or self.surface, intensity=intensity))

    def jump(self, actor, t, point, row):
        start = self.locations[actor]
        duration = jump_duration(start, point, self.gravity, row.get("speed", 640), row.get("jump_speed", 670))
        end = t + duration
        self.cue(actor, t, ke_x=point[0], ke_y=point[1], durasi=duration, gaya="lompat", _gravity=self.gravity)
        self.busy[actor] = end
        self.pending.append((end, actor, point))
        return end

    def obby(self, actor, t, goal, row):
        if not self.navigation.stairs:
            raise ValueError("Aksi obby memerlukan Mountain Obby aktif")
        x, y = self.locations[actor]
        direction = 1 if goal[0] >= x else -1
        route = ROUTE if direction > 0 else list(reversed(ROUTE))
        segments = [(cx, cy) for cx,cy,_,_ in route if 0 < (cx-x)*direction < (goal[0]-x)*direction]
        for point in [*segments, goal]:
            self.flush(t)
            start = self.locations[actor]
            try:
                self.navigation.stair_path(start, point)
            except ValueError:
                t = self.jump(actor, t, point, row)
            else:
                t = self.move(actor, t, point, "jalan", {"durasi":max(.26, dist(start, point)/285)})
        return t

    def moving_obstacles(self, t):
        for name in self.motion:
            p = self.props[name]
            footprint = p.get("halang", SOLID.get(p["jenis"]))
            if not isinstance(footprint, (list,tuple)):
                continue
            x,y = self.position(name, t)
            w,d = (size * p.get("skala",1) for size in footprint)
            yield Obstacle(name,x-w,y-d,x+w,y+d)

    def route_clear(self, route, start, duration, padding, ignore=()):
        """Check reservations against time-varying footprints on the baked path."""
        lengths = path_lengths(route)
        steps = max(1,ceil(duration * 24))
        previous = route[0]
        footprints = {body.id:body for body in self.moving_obstacles(start)}
        for step in range(1,steps+1):
            position = path_position(route,lengths,travel(step/steps)*lengths[-1])
            time = start + duration*step/steps
            current = {body.id:body for body in self.moving_obstacles(time)}
            for name,body in current.items():
                before = footprints[name]
                relative_start = (previous[0]+body.left-before.left,previous[1]+body.top-before.top)
                if name not in ignore and body.expand(padding).blocks(relative_start,position):
                    return False
            previous = position
            footprints = current
        return True

    def move(self, actor, t, goal, style, cue, ignore=(), arrive=None):
        # Replan at departure, then check the known motion reservations. A
        # bounded delay changes timing without changing the destination.
        original = self.navigation.obstacles
        updated = [body for body in original if body.id not in self.motion and self.openness(body.id,t) < .9]
        replan = cue.get("replan", self.config.get("replan", False))
        candidates = (0.,.35,.7,1.05,1.4) if replan and self.motion and arrive is None else (0.,)
        latest_error = None
        start = self.locations[actor]
        padding = cue.get("jarak_aman",52*self.scale(actor))
        if candidates != (0.,):
            for delay in candidates:
                when = t+delay
                extra = [body for body in self.moving_obstacles(when) if body.id not in ignore]
                self.navigation.obstacles = updated
                try:
                    # Include stationary occupants for route choice. Super's
                    # move still applies the rig and updates its ownership ledger.
                    others = [Obstacle(f"tokoh:{name}",x-45*self.scale(name),y-23,x+45*self.scale(name),y+23)
                              for name,(x,y) in self.locations.items()
                              if name != actor and self.busy[name] <= when and self.actors[name].get("tabrakan",True)]
                    if "jalur" in cue:
                        route = [start,*(self.navigation.point(point) for point in cue["jalur"]),tuple(goal)]
                    else:
                        route = self.navigation.path(start,goal,padding,ignore,[*extra,*others])
                    if len(route) == 1:
                        return when
                    duration = cue.get("durasi",max(.45,path_lengths(route)[-1]/(420 if style=="lari" else 230)))
                    if when+duration > self.scene.dur or not self.route_clear(route,when,duration,padding,ignore):
                        continue
                    route_cue = {**cue,"durasi":duration,"jalur":route[1:-1]}
                    return super().move(actor,when,goal,style,route_cue,ignore,arrive)
                except ValueError as error:
                    latest_error = error
                finally:
                    self.navigation.obstacles = original
            self.effect("navigation_blocked",t,actor)
            raise ValueError(f"Jalur dinamis tertutup untuk {actor} hingga 1,4 detik") from latest_error
        self.navigation.obstacles = [*updated,*self.moving_obstacles(t)]
        try:
            return super().move(actor,t,goal,style,cue,ignore,arrive)
        finally:
            self.navigation.obstacles = original

    def prop_action(self, row, t):
        actor, action, target = row["actor"], row["action"], row["target"]
        prop = self.props[target]
        material = prop.get("physics", {}).get("material", "wood")
        position = self.position(target, t) or (prop.get("x",0), prop.get("y",self.navigation.floor))
        duration = float(row.get("duration", 1.))
        if self.polished_interactions and action in ("push","pull","open","close"):
            return self.contact_prop(row,t,position,duration,material)
        if row.get("point") is not None:
            facing = "kanan" if position[0] >= self.locations[actor][0] else "kiri"
            self.contact_arm(actor,t,"kanan",row["point"],facing)
            t += .42
        when = t + duration
        if action in ("push", "pull", "drive"):
            if action == "drive":
                if prop["jenis"] not in VEHICLES or not any(r[0] == target and r[1] <= t < r[2]
                                                           for r in self.riders.get(actor, [])):
                    raise ValueError("Pengemudi harus naik kendaraan terlebih dahulu")
                self.effect("vehicle_start", t, actor, target, material)
                self.effects[-1]["until_sample"] = samples(when)
                self.effect("vehicle_stop", when, actor, target, material)
            else:
                self.effect("chair_movement" if prop["jenis"] == "kursi" else "object_move", t, actor, target, material)
            path = self.motion.setdefault(target, [])
            if path and t < path[-1][1]:
                raise ValueError(f"Gerakan objek tumpang tindih: {target}")
            path.append((t, when, position, tuple(row["to"])))
        elif action in ("open", "close"):
            self.doors.setdefault(target, []).append((t, when, 1. if action == "open" else 0.))
            self.effect("door_open" if action == "open" else "door_close", when, actor, target, material)
        else:
            if not isinstance(prop.get("physics"), dict) or prop.get("physics", {}).get("kind", "dynamic") != "dynamic":
                raise ValueError("Drop memerlukan body dynamic")
            if target in self.releases:
                raise ValueError("Body yang sama hanya boleh dilepas sekali per adegan")
            self.releases[target] = (t, tuple(row.get("velocity", (0,0))))
            self.effect("object_release", t, actor, target, material)
        return when

    def contact_prop(self, row, t, position, duration, material):
        actor, action, target = row["actor"], row["action"], row["target"]
        prop = self.props[target]
        scale = prop.get("skala",1)
        side = 1 if self.locations[actor][0] <= position[0] else -1
        facing = "kanan" if side > 0 else "kiri"
        hinge = action in ("open","close")
        local = row.get("grip", prop.get("grip_anchor", (0,-190 if prop["jenis"]=="kursi" else -140)))
        def grip(_actor,_state,time):
            x,y = self.position(target,time) or position
            stretch = prop.get("stretch_x",1) * (1-.9*self.openness(target,time) if hinge else 1)
            if "point" in row:
                px,py = row["point"]
                if hinge:
                    return (x+(px-position[0])*(1-.9*self.openness(target,time)), y+py-position[1])
                return x+px-position[0], y+py-position[1]
            dx,dy = polish.rotated((local[0]*scale*stretch,local[1]*scale),prop.get("rot",0))
            return x+dx,y+dy
        self.cue(actor,t,hadap=facing,baur=.18)
        contact = t + polish.CONTACT
        end = contact + duration
        end_recovery = end+.34
        start_point = grip(None,None,contact)
        self.reach(actor,self.hand(row),t+.08,contact,end,end_recovery,grip,start_point)
        if hinge:
            spans = self.doors.setdefault(target, [])
            if spans and contact < spans[-1][1]:
                raise ValueError(f"Aksi pintu tumpang tindih: {target}")
            spans.append((contact,end,1. if action=="open" else 0.))
            self.effect("door_open" if action=="open" else "door_close",contact,actor,target,material)
        else:
            path = self.motion.setdefault(target, [])
            if path and contact < path[-1][1]:
                raise ValueError(f"Gerakan objek tumpang tindih: {target}")
            path.append((contact,end,position,tuple(row["to"])))
            self.effect("chair_movement" if prop["jenis"]=="kursi" else "object_move",contact,actor,target,material)
        self.contacts.append((end,actor,self.hand(row),grip(None,None,end)))
        return end_recovery

    def drink(self, actor, target, t, duration, row):
        item = self.items[target]
        placement = item.at(t)
        if duration < .65:
            raise ValueError("Aksi minum memerlukan minimal 0,65 detik")
        facing = row.get("facing")
        if facing not in ("kiri", "kanan"):
            seats = self.seat_constraints.get(actor, ())
            facing = seats[-1].facing if actor in self.seated and seats else "kanan"
            if facing == "depan":
                facing = "kanan"
        sign = -1 if facing=="kiri" else 1
        self.cue(actor,t,hadap=facing,baur=.18)
        angle = -31*sign
        scale = item.spec.get("skala",1)
        ox,oy = item.spec.get("offset_genggam",(0,0))
        dx,dy = polish.rotated((ox,oy-34*scale),item.spec.get("rot",0)+angle)
        def grip(body,state,_time):
            factor = state["s"] * body.tk.p["skala"]
            aligned = polish.align_seat(state,-150,factor)
            mx,my = polish.mouth_world(dict(aligned,hadap=facing),factor)
            return mx-dx,my-dy
        self.reach(actor,placement.hand,t+.08,t+duration*.44,t+duration*.70,t+duration,grip,angle=angle)
        return t+duration

    def position(self, target, t):
        point = None
        for start, end, a,b in self.motion.get(target, []):
            if t < start:
                return point or a
            amount = min(1., (t-start)/(end-start))
            amount = amount**2 * (3-2*amount)
            point = tuple(x+(y-x)*amount for x,y in zip(a,b))
        return point

    def openness(self, target, t):
        value = 0.
        for start, end, goal in self.doors.get(target, []):
            if t < start:
                break
            fraction = min(1., (t-start)/(end-start))
            value += (goal-value) * (polish.smooth(fraction) if self.polished_interactions else fraction)
        return value

    def seat(self, action, actor, t, cue):
        if action == "duduk" and cue["ke"] in self.motion:
            from tokoh import HIP_Y, SIT_DROP
            x,y = self.position(cue["ke"], t)
            prop = self.props[cue["ke"]]
            offset_y = 42
            if "scale_dimensions" in prop:
                from world_scale import SURFACES
                offset_y = -SURFACES[prop["jenis"]]*prop["skala"] - (HIP_Y+SIT_DROP)*self.scale(actor) + 1
            if self.polished_interactions and "seat_anchor" in prop:
                dx, dy = prop["seat_anchor"]
                if cue.get("hadap") == "kiri":
                    dx = -dx
                offset_y = dy - (HIP_Y + SIT_DROP) * self.scale(actor) + 1
                cue = {"offset_x":dx, "_seat_floor":y, **cue}
            cue = {**cue, "posisi":[x + cue.get("offset_x", 0), y + cue.get("offset_y", offset_y)]}
        return super().seat(action, actor, t, cue)

    def vehicle_seat(self, actor, t, row):
        action, target = row["action"], row["target"]
        vehicle = self.props[target]
        if vehicle["jenis"] not in VEHICLES:
            raise ValueError("Target bukan kendaraan")
        if (getattr(self.scene,"scale_mode",None) == "v13.1-r2"
                and vehicle.get("scale_vehicle") and vehicle["jenis"] not in ("motor","sepeda")):
            return self.vehicle_transfer(actor,t,row,vehicle)
        if action == "board":
            x,y = self.position(target,t) or (vehicle.get("x",0), vehicle.get("y",0))
            if vehicle.get("scale_vehicle") and not isinstance(row.get("seat"),(list,tuple)):
                from world_scale import vehicle_seat
                offset = vehicle_seat(vehicle["jenis"],row.get("seat","driver"),vehicle.get("skala",1),self.scale(actor))
            else:
                offset = tuple(row.get("seat", (0, 34)))
            if any(r[0] == target and r[3] == offset and r[2] > t
                   for name, records in self.riders.items() if name != actor for r in records):
                raise ValueError("Kursi kendaraan sudah terisi")
            cue = row
            if vehicle.get("scale_vehicle") and "duration" in row:
                cue = {**row, "durasi":row["duration"]}
            end = self.move(actor,t,(x+offset[0],y+offset[1]),"jalan",cue,ignore=(target,))
            self.cue(actor,end,pose="duduk_santai",hadap="depan",baur=.25)
            self.riders.setdefault(actor, []).append([target,end,self.scene.dur+.1,offset,(x,y)])
            return end+.25
        records = self.riders.get(actor, [])
        if not records or records[-1][0] != target or not records[-1][1] <= t < records[-1][2]:
            raise ValueError("Tokoh belum naik kendaraan")
        record = records[-1]
        record[2] = t
        x,y = self.position(target,t) or record[4]
        if vehicle.get("scale_vehicle"):
            goal = tuple(row.get("to",(x+record[3][0],y+vehicle["camera_box"][2]*.17*vehicle.get("skala",1)+65)))
        else:
            goal = tuple(row.get("to", (x-225,y+50)))
        self.cue(actor,t,pose="berdiri",ke_x=goal[0],ke_y=goal[1],durasi=.8,gaya="jalan",
                 _origin=(x+record[3][0],y+record[3][1]))
        self.pending.append((t+.8,actor,goal))
        return t+.8

    def cabin_door_amount(self,time,start,end):
        for begin,opened,closing,closed in self.cabin_doors.get((start,end), ()):
            if begin <= time <= closed:
                return polish.smooth((time-begin)/(opened-begin)) * (
                    1-polish.smooth((time-closing)/(closed-closing)))
        return 0.

    def cabin_handle(self, vehicle, center, opening=0):
        _, point = polish.cabin_panel(vehicle["jenis"],opening)
        factor = vehicle.get("skala",1)
        x,y = polish.rotated(tuple(v*factor for v in point),vehicle.get("rot",0))
        return center[0]+x,center[1]+y

    def vehicle_transfer(self, actor, t, row, vehicle):
        from world_scale import H, vehicle_seat
        target = row["target"]
        center = self.position(target,t) or (vehicle.get("x",0),vehicle.get("y",0))
        x,y = center
        factor = vehicle.get("skala",1)
        lane = y + (VEHICLE_APPROACH - (.012 if self.polished_interactions else 0)) * H * factor
        if row["action"] == "board":
            authored = row.get("seat","driver")
            offset = tuple(authored) if isinstance(authored,(list,tuple)) else vehicle_seat(
                vehicle["jenis"],authored,factor,self.scale(actor))
            if any(name==target and end>t and abs(other[0]-offset[0]) < 70
                   for who,spans in self.riders.items() if who!=actor
                   for name,_,end,other,_ in spans):
                raise ValueError("Kursi kendaraan sudah terisi")
            duration = float(row.get("duration",1.6))
            if duration < .6:
                raise ValueError("Perlu minimal 0,6 detik untuk masuk kabin")
            end_approach = self.move(actor,t,(x+offset[0],lane),"jalan",
                                     {"durasi":duration*.58},ignore=(target,))
            self.flush(end_approach)
            transfer = duration*.42
            entry = end_approach
            if self.polished_interactions:
                entry += .62
                handle = self.cabin_handle(vehicle,center)
                self.cue(actor,end_approach,hadap="kiri" if handle[0] < x+offset[0] else "kanan",baur=.18)
                def entry_handle(_actor,_state,time):
                    opening = polish.smooth((time-end_approach-.40)/.22)
                    return self.cabin_handle(vehicle,center,opening)
                self.reach(actor,"kanan",end_approach+.08,end_approach+.40,end_approach+.53,entry,
                           entry_handle,handle)
                self.effect("door_open",end_approach+.40,actor,target,"metal")
            end = entry + transfer
            self.cue(actor,entry,ke_x=x+offset[0],ke_y=y+offset[1],durasi=transfer,
                     gaya="geser",pose="duduk_santai",hadap="depan",baur=transfer)
            self.pending.append((end,actor,(x+offset[0],y+offset[1])))
            self.cabin_moves.setdefault(actor,[]).append((target,end_approach,end,True))
            self.riders.setdefault(actor,[]).append([target,end,self.scene.dur+.1,offset,center])
            if self.polished_interactions:
                self.cabin_doors[(end_approach,end)] = [(end_approach+.40,entry,end-.24,end)]
                self.cabin_crossings[(end_approach,end)] = (entry,end)
                self.effect("door_close",end,actor,target,"metal")
            return end
        spans = self.riders.get(actor,[])
        if not spans or spans[-1][0] != target or not spans[-1][1] <= t < spans[-1][2]:
            raise ValueError("Tokoh belum naik kendaraan")
        span=spans[-1]
        door_start = t
        if self.polished_interactions:
            t += .54
            handle = self.cabin_handle(vehicle,center)
            self.cue(actor,door_start,hadap="kiri" if handle[0]<x+span[3][0] else "kanan",baur=.18)
            def exit_handle(_actor,_state,time):
                opening = polish.smooth((time-door_start-.34)/.20)
                return self.cabin_handle(vehicle,center,opening)
            self.reach(actor,"kanan",door_start+.08,door_start+.34,door_start+.42,t,exit_handle,handle)
            self.effect("door_open",door_start+.34,actor,target,"metal")
        span[2]=t
        dx,dy=span[3]
        duration=float(row.get("duration",1.05))
        if duration < .6:
            raise ValueError("Perlu minimal 0,6 detik untuk keluar kabin")
        transfer=duration*.55
        projection=(x+dx,lane)
        goal=tuple(row.get("to",(x+dx+.64*H,lane)))
        self.cue(actor,t,pose="berdiri",hadap="depan",ke_x=projection[0],ke_y=projection[1],
                 durasi=transfer,gaya="geser",baur=transfer,_origin=(x+dx,y+dy))
        self.cue(actor,t+transfer,ke_x=goal[0],ke_y=goal[1],durasi=duration-transfer,gaya="jalan")
        if self.polished_interactions:
            close_end = t+transfer+min(.20,(duration-transfer)*.5)
            self.cabin_doors[(door_start,close_end)] = [(door_start+.34,t,t+transfer,close_end)]
            self.cabin_crossings[(door_start,close_end)] = (t,t+transfer)
            self.cabin_moves.setdefault(actor,[]).append((target,door_start,close_end,False))
            self.effect("door_close",close_end,actor,target,"metal")
        else:
            self.cabin_moves.setdefault(actor,[]).append((target,t,t+transfer,False))
        self.pending.append((t+duration,actor,goal))
        return t+duration

    def compile(self, row, t):
        action, actor = row["action"], row["actor"]
        if actor not in self.actors:
            raise ValueError(f"Actor V13 tidak ditemukan: {actor}")
        target = row.get("target")
        duration = float(row.get("duration", .6))
        if duration <= 0:
            raise ValueError(f"Durasi aksi harus positif: {row['id']}")
        if action in V101:
            cue = {**row.get("override", {}), "aksi":V101[action], "tokoh":actor}
            if "duration" in row:
                cue["durasi"] = duration
            if "replan" in row:
                cue["replan"] = row["replan"]
            if "to" in row or target is not None:
                cue["ke"] = row.get("to", target)
            if action in ("pickup","place","handoff"):
                cue["benda"] = target
            prior = len(self.foley)
            self.plan(t, cue)
            end = max(t, self.busy.get(actor,t))
            for when, kind, who in self.foley[prior:]:
                self.effect({"pickup":"object_pickup", "putdown":"object_place",
                             "handoff":"object_transfer"}.get(kind,kind), when, who, target)
        elif action == "follow":
            if target not in self.locations:
                raise ValueError(f"Target follow V13 tidak ada: {target}")
            predicted = [entry for entry in self.pending if entry[1] == target]
            x,y = predicted[-1][2] if predicted else self.locations[target]
            dx,dy = row.get("offset", (-180,70))
            end = self.move(actor,t,(x+dx,y+dy),"jalan",row)
        elif action == "obby":
            end = self.obby(actor,t,self.navigation.point(row["to"]),row)
        elif action == "jump":
            point = self.navigation.point(row["to"])
            if self.navigation.stairs and self.navigation.surface(point[0], point[1]) != point[1]:
                raise ValueError("Target lompatan tidak memiliki permukaan")
            end = self.jump(actor,t,point,row)
        elif action in PROP_ACTIONS:
            end = self.prop_action(row,t)
        elif action in ("board","exit"):
            end = self.vehicle_seat(actor,t,row)
        elif action in ("pose","wait","use"):
            end = t+duration
            if action == "use":
                if target not in self.items or self.items[target].at(t).owner != actor:
                    raise ValueError(f"{actor} belum memegang {target}")
                hand = self.items[target].at(t).hand
                if self.polished_interactions and self.items[target].spec["jenis"]=="gelas" and row.get("use","drink")=="drink":
                    end = self.drink(actor,target,t,duration,row)
                else:
                    arm = {"pose":"mikir", "tangan":{hand:"pegang_hp"}}
                    self.cue(actor,t,**arm,baur=.25)
                    self.cue(actor,end,tangan={hand:None},baur=.2)
            elif action == "pose":
                self.cue(actor,t,pose=row["pose"],baur=min(.25,duration/2))
        elif action in ("high_five", "handshake", "point"):
            self.free(target,t)
            a,b = self.locations[actor], self.locations[target]
            point = row.get("point", [(a[0]+b[0])/2, min(a[1],b[1]) - (290 if action=="high_five" else 235)])
            sides = ("kanan","kiri") if a[0] < b[0] else ("kiri","kanan")
            self.contact_arm(actor,t,"kanan",point,sides[0])
            if action != "point":
                self.contact_arm(target,t,"kanan",point,sides[1])
                self.busy[target] = t+.97
            self.effect("hand_contact",t+.42,actor,target)
            end = t+.97
        else:
            raise ValueError(f"Aksi V13 tidak dikenal: {action}")
        if end > self.scene.dur+.00001:
            raise ValueError(f"Aksi {row['id']} selesai pada {end:.2f}s dan melewati adegan ({self.scene.dur:.2f}s)")
        self.busy[actor] = max(self.busy.get(actor,0),end)
        self.effect("interaction_complete",end,actor,target, intensity=0)
        self.actions.append({**row, "start_sample":samples(t), "end_sample":samples(end),
                             "status":"compiled", "requirements":{"after":row.get("after",[]),
                             "pose":row.get("pose"), "navigation":action in ("walk","run","climb","obby","board","jump")},
                             "completion":"authored action interval resolved", "recovery":"report invalid action"})
        return end


class PhysicsScene:
    def __init__(self, scene, previous):
        self.scene = scene
        director = scene.director
        config = director.config
        self.props = {}
        bodies = []
        for index, prop in enumerate(scene.props):
            profile = prop.get("physics")
            if profile is None:
                continue
            name = prop.get("id")
            if not name:
                raise ValueError(f"Body V13 memerlukan ID benda pada indeks {index}")
            if not isinstance(profile, dict):
                raise ValueError(f"physics harus berupa objek: {name}")
            options = dict(profile)
            scale = prop.get("skala", 1)
            half_width, half_height = options.pop("half_size", (38*scale, 38*scale))
            center = options.pop("center", (0,0))
            saved = previous.get("bodies", {}).get(name) if prop.get("continue_physics") else None
            original = [prop.get("x",0)+center[0], prop.get("y",0)+center[1]]
            if saved:
                body = Body(**saved)
                body.ground = None
                body.sleeping = False
            else:
                body = Body(name, *original, half_width, half_height, **options)
            if name in director.releases:
                body.kind = "static"
            if name in director.motion and body.kind != "kinematic":
                raise ValueError(f"Objek bergerak lewat aksi perlu body kinematic: {name}")
            self.props[name] = center
            bodies.append(body)
        if director.navigation.stairs:
            for index, (x,y,width,kind) in enumerate(ROUTE):
                bodies.append(Body(f"@ground/{index}", x,y+45,width/2,45,"static",
                                   "cloth" if kind=="snow" else "wood" if kind=="bridge" else "stone"))
        else:
            floor = config.get("floor",director.navigation.floor)
            bodies.append(Body("@ground",0,floor+60,30000,60,"static",director.surface))
        actor_bodies = {}
        selected = config.get("actor_colliders", [])
        for actor in scene.actors:
            if actor.id not in selected or not director.actors[actor.id].get("tabrakan",True):
                continue
            x,y = actor.pos(0)[:2]
            scale = actor.s * actor.tk.p["skala"]
            body = Body(f"@actor/{actor.id}", x, y-115*scale, 39*scale,115*scale,
                        kind="kinematic",material="cloth")
            actor_bodies[body.id] = (actor,115*scale)
            bodies.append(body)
        self.world = World(bodies, director.gravity)
        self.tracks = {name:[] for name in self.props}
        self.events = list(director.effects)
        self.state_start = self.snapshot(0)
        releases = {name: (ceil(t*HZ), v) for name,(t,v) in director.releases.items()}
        ticks = ceil(scene.dur * HZ)
        started = perf_counter()
        for tick in range(ticks+1):
            for name, track in self.tracks.items():
                body = self.world.bodies[name]
                track.append((body.x,body.y,body.angle))
                if tick == ticks:
                    continue
                if name in releases and tick == releases[name][0]:
                    body.kind = "dynamic"
                    body.vx, body.vy = releases[name][1]
                if name in director.motion:
                    x,y = director.position(name, (tick+1)/HZ)
                    cx,cy = self.props[name]
                    body.vx = (x+cx-body.x)*HZ
                    body.vy = (y+cy-body.y)*HZ
            if tick < ticks:
                for name,(actor,offset) in actor_bodies.items():
                    body = self.world.bodies[name]
                    st = actor.state((tick+1)/HZ)
                    body.vx = (st["x"]-body.x)*HZ
                    body.vy = (st["y"]+st.get("hop",0)-offset-body.y)*HZ
                self.world.step()
        self.simulation_seconds = perf_counter() - started
        self.events.extend(self.world.events)
        self.events.extend(self.motion_events())
        self.events.sort(key=lambda row:(row["sample"], row["type"], row["actor"]))
        self.state_end = self.snapshot(scene.dur)

    def position(self, name, t):
        track = self.tracks.get(name)
        if track is None:
            return None
        step = min(max(0.,t*HZ),len(track)-1)
        a, b = int(step), min(int(step)+1,len(track)-1)
        q = step-a
        values = tuple(x+(y-x)*q for x,y in zip(track[a],track[b]))
        dx,dy = self.props[name]
        return values[0]-dx,values[1]-dy,values[2]

    def motion_events(self):
        for actor in self.scene.actors:
            for move in actor.moves:
                style = move["gaya"]
                if style in ("jalan","lari") and actor.animation:
                    scale = actor.s * actor.tk.p["skala"] * actor.disc(move["t0"]).get("skala", 1)
                    timings = [("footstep",t,.5) for t in contact_times(move,scale)]
                elif style == "lompat":
                    timings = [("jump",move["t0"],.48), ("landing",move["t1"],.75)]
                else:
                    continue
                for kind,t,gain in timings:
                    x,y = actor.pos(t)[:2]
                    material = self.scene.director.surface
                    if self.scene.director.navigation.stairs:
                        platform = next((row for row in ROUTE if abs(x-row[0]) <= row[2]/2+.01),None)
                        if platform:
                            material = {"bridge":"wood","snow":"cloth"}.get(platform[3],"stone")
                    yield dict(type=kind,sample=samples(t),actor=actor.id,object=None,
                               position=[x,y],material=material,intensity=gain)

    def snapshot(self, t):
        director = self.scene.director
        actors = {}
        for actor in self.scene.actors:
            x,y,*_ = actor.pos(t)
            pose = actor.disc(t)
            actors[actor.id] = dict(position=[x,y],facing=pose.get("hadap","depan"),
                                   pose=pose.get("pose","diam"), npc=bool(director.actors[actor.id].get("npc")))
        state = self.world.snapshot()
        return dict(world=self.scene.world_name, sample=samples(t), actors=actors,
                    body_state=state, bodies={row["id"]:row for row in state["bodies"] if row["id"] in self.props},
                    ownership={name:dict(owner=item.at(t).owner, position=list(item.at(t).point),
                                         hand=item.at(t).hand) for name,item in director.items.items()},
                    furniture=dict(director.seated) if t else {},
                    action_progress={row["id"]:("complete" if samples(t) >= row["end_sample"]
                                               else "active" if samples(t) >= row["start_sample"] else "pending")
                                     for row in director.actions},
                    doors={name:director.openness(name,t) for name in director.doors},
                    vehicles={name:record[0] for name,records in director.riders.items()
                              for record in records if record[1] <= t < record[2]})


def absolute_events(scene):
    origin = samples(scene.start)
    for event in scene.physics.events:
        row = {**event, "scene":scene.idx + 1, "sample":origin+event["sample"]}
        if "until_sample" in row:
            row["until_sample"] += origin
        yield row


def export_physics(film, directory):
    sequences = [scene for scene in film.scenes if getattr(scene,"physics",None)]
    if not sequences:
        return
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    header = dict(version=13, sample_rate=RATE)
    plans, events, states, timelines = [], [], [], []
    for scene in sequences:
        origin = samples(scene.start)
        physics = scene.physics
        plans.extend({**row,"scene":scene.idx+1,"start_sample":origin+row["start_sample"],
                      "end_sample":origin+row["end_sample"]} for row in scene.director.actions)
        events.extend(absolute_events(scene))
        states.append(dict(scene=scene.idx+1,origin=origin,initial=physics.state_start,final=physics.state_end))
        actor_step = RATE // 10
        actor_tracks = {}
        offsets = list(range(0,samples(scene.dur),actor_step)) + [samples(scene.dur)]
        for actor in scene.actors:
            rows = []
            for offset in offsets:
                t = offset / RATE
                st = actor.state(t)
                rows.append([offset,st["x"],st["y"]+st.get("hop",0),st["hadap"],actor.visible(t)])
            actor_tracks[actor.id] = rows
        timelines.append(dict(scene=scene.idx+1,origin=origin,step_samples=SAMPLES_PER_TICK,
                              actor_step_samples=actor_step, actors=actor_tracks,
                              max_penetration=physics.world.max_penetration,
                              penetration_count=physics.world.penetration_count,
                              bodies=physics.tracks))
    write_json(directory/"action_plan.json", {**header,"actions":plans})
    write_json(directory/"physical_events.json", {**header,"events":events})
    write_json(directory/"physics_timeline.json", {**header, "scenes":timelines})
    write_json(directory/"world_state.json", {**header, "scenes":states})
