"""Measure local elbow flex and the rendered rig across the diagnostic preview."""
import json
from math import dist
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[1] / "scripts"))

from arm_rig import solve_view
from film import Film
from interaction_polish import probe_rig

RATE = 120


def cross(shoulder, elbow, wrist):
    ux, uy = (b-a for a,b in zip(shoulder,elbow))
    vx, vy = (b-a for a,b in zip(elbow,wrist))
    return ux*vy - uy*vx


def inspect(film, mode):
    result = dict(profile_contact_samples=0, reversed_profile_contacts=0,
                  maximum_bone_error_local=0., maximum_contact_error_world=0.)
    previous_joints = {}
    flex = []
    continuity = 0.
    count = 0
    for scene in film.scenes:
        for actor in scene.actors:
            scale = actor.s*actor.tk.p["skala"]
            for tick in range(round(scene.dur * RATE)):
                t = tick / RATE
                state, hands, _ = probe_rig(actor,t)
                count += 2
                views = actor.views.sample(t)
                facing = max(views,key=views.get)
                for side, hand in hands.items():
                    if mode == "after":
                        flex.append(hand["flex"])
                        for view in (v for v,q in views.items() if q > .001):
                            _,arm = solve_view(state,scale,side,view)
                            upper, lower = (70.,58.) if view=="depan" else (65.,63.)
                            error = max(abs(dist(arm.shoulder,arm.elbow)-upper),
                                        abs(dist(arm.elbow,arm.wrist)-lower))
                            result["maximum_bone_error_local"] = max(error,result["maximum_bone_error_local"])
                    reach = state["reach"][side]
                    if facing != "depan" and views[facing] > .999 and reach and reach[2] > .999:
                        result["profile_contact_samples"] += 1
                        geometry,_ = solve_view(state,scale,side,facing)
                        orientation = 1 if facing=="kanan" else -1
                        bend = cross(geometry[0],hand["elbow"],hand["pos"])*orientation
                        if bend > 1e-7:
                            result["reversed_profile_contacts"] += 1
                if mode == "after":
                    key = scene.idx,actor.id
                    points = [hand[joint] for hand in hands.values() for joint in ("shoulder","elbow","pos")]
                    previous = previous_joints.get(key)
                    if previous is not None:
                        continuity = max(continuity,*(dist(a,b) for a,b in zip(previous,points)))
                    previous_joints[key] = points
        for t,name,hand,target in scene.director.contacts:
            actor = scene.by_id[name]
            _, hands, _ = probe_rig(actor,t)
            error = dist(hands["R" if hand=="kanan" else "L"]["pos"],target)
            result["maximum_contact_error_world"] = max(error,result["maximum_contact_error_world"])
    result["maximum_contact_error_world"] = round(result["maximum_contact_error_world"],8)
    if flex:
        result.update(arm_samples=count,maximum_world_joint_displacement_per_120hz=round(continuity,4),
                      displayed_flex_deg=[round(min(flex),4),round(max(flex),4)])
        result["maximum_bone_error_local"] = round(result["maximum_bone_error_local"],8)
    else:
        result.pop("maximum_bone_error_local")
    return result


print(json.dumps({"sample_hz":RATE, **{
    mode:inspect(Film(ROOT/mode,ss=1,ukuran=(640,360)),mode) for mode in ("before","after")
}}, indent=2))
