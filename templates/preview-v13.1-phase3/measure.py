"""Measure preview contacts in world units and on the shared 48 kHz clock."""
import json
from math import dist
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parents[1]/"scripts"))

from audio_timeline import samples
from film import Film
from interaction_polish import probe_rig, rotated
from stik import Cam, Canvas

film = Film(ROOT/"after",ss=1)
distances = []
held = []
cafe = film.scenes[0]
director = cafe.director
cup = director.items["cup"]
seat = director.seat_constraints["saka"][0]
foot_errors, hip_errors = [], []
for frame in range(round(cafe.dur*film.fps)):
    t = frame / film.fps
    if seat.lower <= t < seat.end:
        _,_, geometry = probe_rig(cafe.by_id["saka"],t)
        foot_errors.extend(abs(y-seat.floor) for y in geometry["foot_y"])
        if seat.settle <= t < seat.stand:
            hip_errors.append(abs(geometry["hip_y"]-seat.point[1]))
    placement = cup.at(t)
    if placement.owner:
        actor = cafe.by_id[placement.owner]
        _, hands, _ = probe_rig(actor,t)
        canvas = Canvas(4,4,1,Cam(0,0,1),1)
        with patch("interactions.benda.gambar") as draw:
            director.props_to_draw(canvas,t,{actor.id:hands},"depan",owner=actor.id)
            _,_,x,y,_,angle,_ = draw.call_args.args
        dx,dy = rotated(cup.spec.get("offset_genggam",(0,0)),angle)
        held.append(dist((x-dx,y-dy),hands["R" if placement.hand=="kanan" else "L"]["pos"]))

ownership = []
for t in cup.times[1:]:
    old,new = cup.at(t-.001),cup.at(t)
    def point(placement):
        if not placement.owner:
            return placement.point
        _, hands, _ = probe_rig(cafe.by_id[placement.owner],t)
        return director.held_pose(cup,hands["R" if placement.hand=="kanan" else "L"])[:2]
    ownership.append(dist(point(old), point(new)))

for scene in film.scenes:
    for t,actor,hand,target in scene.director.contacts:
        _,hands,_ = probe_rig(scene.by_id[actor],t)
        err = dist(target,hands["R" if hand=="kanan" else "L"]["pos"])
        distances.append(dict(scene=scene.s["id"],actor=actor,time=round(t,4),error=round(err,6)))

clock = ROOT/"after/out/audio_master_timeline.json"
audio = json.loads(clock.read_text())
kinds = ["object_pickup","object_transfer","object_place"]
physical = [event["sample"] for event in director.effects if event["type"] in kinds]
foley = {cue["start"] for cue in audio["sound_cues"] if cue.get("bus")=="foley"}
metric = {
    "sample_rate":48000,
    "frames_per_second":film.fps,
    "maximum_hand_contact_error_world_units":max(event["error"] for event in distances),
    "hand_contacts":distances,
    "maximum_foot_floor_error_world_units":round(max(foot_errors),6),
    "foot_contact_probes":len(foot_errors),
    "maximum_seated_hip_alignment_error_world_units":round(max(hip_errors),6),
    "seat_probes":len(hip_errors),
    "maximum_held_prop_attachment_error_world_units":round(max(held),6),
    "attachment_probes":len(held),
    "ownership_change_position_errors_world_units":dict(zip(kinds,[round(v,6) for v in ownership])),
    "maximum_ownership_to_physical_event_error_samples":max(abs(a-b) for a,b in zip(map(samples,cup.times[1:]),physical)),
    "maximum_physical_event_to_foley_error_samples":max(min(abs(a-b) for b in foley) for a in physical),
}
print(json.dumps(metric, indent=2))
