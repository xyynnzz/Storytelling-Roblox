"""Collect integration evidence from the prepared final-run exports."""
from collections import Counter
from math import dist
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parents[1]/"scripts"))

from audio_timeline import RATE, samples
from camera_geometry import project_box
from dunia import SET
from film import Film
from interaction_polish import probe_rig


def read(mode,file):
    return json.loads((ROOT/mode/"out"/file).read_text())


def matches_staging():
    configs = [json.loads((ROOT/mode/"proyek.json").read_text()) for mode in ("before","after")]
    for project in configs:
        for key in ("animasi","world_scale","interaction_quality","arm_rig"):
            project.pop(key,None)
        for scene in project["adegan"]:
            scene.pop("kamera",None)
            scene.pop("comic_fx",None)
    return configs[0]==configs[1]


def map_smoke():
    with TemporaryDirectory() as temp:
        root = Path(temp)
        scenes = [{"id":map_id,"latar":map_id,"durasi":1,
                   "tokoh":[{"id":"dreams","x":0,"y":105}],"opsi":{"crowd":False,"traffic":False},
                   "kamera":{"mode":"comic","depth":False}}
                  for map_id in sorted(SET)]
        spec = dict(adegan=scenes,ukuran=[480,270],fps=30,tokoh={"dreams":"dreams"},
                    animasi="v13.1",interaction_quality="v13.1",arm_rig="v13.1-r2",
                    world_scale="v13.1-r2",physics_mode="v13")
        (root/"proyek.json").write_text(json.dumps(spec))
        film = Film(root,ss=1)
        for scene in film.scenes:
            assert film.frame(round((scene.start+.5)*30)).size==(480,270)
        return sorted(SET)


def integration():
    after = Film(ROOT/"after",ss=1)
    replay = Film(ROOT/"after",ss=1)
    assert after.camera_timeline()==replay.camera_timeline()
    initial_to_final = []
    framing,contacts = Counter(),[]
    for scene in after.scenes:
        camera = scene.cinematic
        for frame in range(0,round(scene.dur*after.fps),6):
            t = frame/after.fps
            view = camera.sample(t)
            for _,box in camera.subjects(view.shot,t).items():
                p = project_box(view.camera,after.W,after.H,scene.u,box)
                framing["target_boxes_tested"] += 1
                framing["boxes_outside_frame"] += int(p.left<0 or p.right>after.W or p.top<0 or p.bottom>after.H)
        for t,who,hand,point in scene.director.contacts:
            _,hands,_ = probe_rig(scene.by_id[who],t)
            contacts.append(dist(hands["R" if hand=="kanan" else "L"]["pos"],point))
        for snap in (scene.physics.state_start,scene.physics.state_end):
            item = snap["ownership"].get("gift")
            initial_to_final.append(item["owner"] if item else None)
    assert initial_to_final==[None,None,None,"nuy","nuy","nuy","nuy","vi"]
    before, audio = [read(mode,"audio_master_timeline.json") for mode in ("before","after")]
    assert [(r["start"],r["end"],r["asset"]) for r in before["clips"]]==[
        (r["start"],r["end"],r["asset"]) for r in audio["clips"]]
    physics = read("after","physical_events.json")["events"]
    foley = {(r["scene"]+1,r["start"],r.get("physical_event"),r.get("speaker")) for r in audio["sound_cues"]}
    links = [(p["scene"],p["sample"],p["type"],p["actor"]) for p in physics if
               p["type"] in ("footstep","object_pickup","object_transfer","sit")]
    assert all(item in foley for item in links)
    effect_starts = {(sc["index"],r["id"]):r["start_sample"] for sc in
                    read("after","comic_effect_timeline.json")["scenes"] for r in sc["effects"]}
    effects = [r["start"]-effect_starts[(r["scene"],r["comic_effect"])] for r in audio["sound_cues"] if "comic_effect" in r]
    assert effects and max(map(abs,effects))==0
    captions = [r for r in audio["subtitles"] if r["start"]<r["end"]]
    shots = after.camera_timeline()["scenes"]
    for scene,row in zip(after.scenes,shots):
        timeline = row["shots"]
        assert timeline[0]["start_sample"]==samples(scene.start) and timeline[-1]["end_sample"]==samples(scene.end)
        assert all(a["end_sample"]==b["start_sample"] for a,b in zip(timeline,timeline[1:]))
    return dict(fps=after.fps,sample_rate=RATE,frames=after.N,duration=after.total,
        shared_staging=matches_staging(),matched_dialogue_assets=len(audio["clips"]),
        subtitle_cues=len(captions),lip_sync_alignment=dict(Counter(clip["alignment"]["accuracy"] for clip in audio["clips"])),timeline_contiguous=True,deterministic_camera_plan=True,
        framing=dict(framing),hand_contact_checks=len(contacts),
        max_hand_error_world_units=round(max(contacts),6),
        foley_cues_on_matching_physical_samples=len(links),
        comic_sfx_cues_on_matching_samples=len(effects),ownership_by_scene_boundary=initial_to_final,
        maps_smoke_rendered=map_smoke(),warnings=after.warnings)


if __name__=="__main__":
    print(json.dumps(integration(),indent=2,ensure_ascii=False))
