"""Measure V13 contact and replay quality from a prepared project."""

from collections import Counter
from math import dist
from pathlib import Path
import argparse
import time

import numpy as np

from animation import foot_step, gait_stride, travel
from audio_timeline import write_json
from film import Film
from stik import Cam, Canvas


def summarize(values):
    return dict(count=len(values), maximum=max(values, default=None),
                p95=float(np.percentile(values,95)) if values else None)


def measure(project):
    start = time.perf_counter()
    film = Film(project, ss=1)
    compile_time = time.perf_counter() - start
    replay = Film(project, ss=1)
    hands, feet, sliding, routes = [], [], [], []
    events = Counter()
    actions = Counter()
    bodies = []
    identical = True
    for scene, copy in zip(film.scenes,replay.scenes):
        physics = getattr(scene,"physics",None)
        if not physics:
            continue
        identical &= (physics.tracks == copy.physics.tracks and physics.events == copy.physics.events
                      and physics.state_end == copy.physics.state_end)
        events.update(event["type"] for event in physics.events)
        actions.update(row["status"] for row in scene.director.actions)
        for t, who, hand, point in scene.director.contacts:
            actor = scene.by_id[who]
            target = actor.draw_rig(Canvas(4,4,1,Cam(),1),t,actor.state(t))
            hands.append(dist(target["L" if hand=="kiri" else "R"]["pos"],point))
        for actor in scene.actors:
            for motion in actor.moves:
                end = motion["t1"]
                routes.append(dist(actor.pos(end)[:2],(motion["x1"],motion["y1"])))
                if motion["gaya"] not in ("jalan","lari") or not actor.animation:
                    continue
                sliding_and_ground(actor,motion,scene.fps,feet,sliding)
        for name in physics.props:
            obj = physics.world.bodies[name]
            floor = physics.world.bodies.get(obj.ground)
            if floor is not None:
                bodies.append(abs(obj.y+obj.h-floor.y+floor.h))
    return dict(
        frames=film.N, scene_count=len(film.scenes), compile_wall_seconds=compile_time,
        simulation_seconds=sum(s.physics.simulation_seconds for s in film.scenes if getattr(s,"physics",None)),
        deterministic_replay=bool(identical), actions=dict(actions), physical_events=dict(events),
        object_overlap_corrections=sum(s.physics.world.penetration_count for s in film.scenes if getattr(s,"physics",None)),
        maximum_object_overlap_before_correction=max((s.physics.world.max_penetration for s in film.scenes
                                                      if getattr(s,"physics",None)),default=0),
        planted_foot_support_error=summarize(feet), planted_foot_drift_per_frame=summarize(sliding),
        rest_ground_error=summarize(bodies), ik_grip_error=summarize(hands),
        move_endpoint_error=summarize(routes),
        thresholds_world_units={"ik_grip":8,"move_endpoint":2,"rest_ground":.01},
        routes_within_tolerance=sum(error <= 2 for error in routes),
        plausible_grips=sum(error <= 8 for error in hands),
    )


def sliding_and_ground(actor,motion,fps,feet,sliding):
    from math import ceil, floor

    first = ceil((motion["t0"]+.26)*fps)
    last = floor((motion["t1"]-.26)*fps)
    previous = {}
    for frame in range(first,last+1):
        t = frame/fps
        state = actor.state(t)
        state = actor.view_state(state,state["hadap"])
        scale = state["s"] * actor.tk.p["skala"]
        p = (t-motion["t0"])/(motion["t1"]-motion["t0"])
        distance = (travel(p)*motion["lengths"][-1] if "lengths" in motion
                    else abs(state["x"]-motion["x0"]))/scale
        stride = gait_stride(motion["gaya"])
        planted = {}
        for i,(dx,dy) in enumerate(state["feet"]):
            if not foot_step(distance,stride,i,1)[2]:
                continue
            origin = (2*i-1)*33 if state["hadap"]=="depan" else 10
            x = state["x"]+(dx+origin)*state["flip"]*scale
            y = state["y"]+dy*scale
            if actor.navigation.stairs:
                support = actor.navigation.surface(x,state["y"])
                if support is not None:
                    feet.append(abs(y-support))
            planted[i] = (x,y)
            if i in previous:
                # Horizontal movement only. Stair elevation changes are intentional.
                sliding.append(abs(x-previous[i][0]))
        previous = planted


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("project")
    parser.add_argument("json_output", type=Path)
    args = parser.parse_args()
    write_json(args.json_output,measure(args.project))
