"""Audit protected shot crops on the production timeline."""
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parents[1]/"scripts"))
from audio_timeline import samples
from camera_geometry import project_box
from film import Film


def audit(mode,dimensions=None):
    film = Film(ROOT/mode,ss=1,ukuran=dimensions)
    checks = Counter()
    triggers = Counter()
    warnings = []
    for scene in film.scenes:
        camera = scene.cinematic
        for shot in camera.timeline()["shots"]:
            triggers[shot.get("trigger",shot["type"])] += 1
        warnings.extend(camera.flags)
        for frame in range(0,round(scene.dur*film.fps),5):
            t = frame/film.fps
            view = camera.sample(t)
            if getattr(camera,"presentation",{}).get(view.shot.id,{}).get("type")=="split":
                checks["split_frame_samples"] += 1
                continue
            checks["single_view_frame_samples"] += 1
            for name,box in camera.subjects(view.shot,t).items():
                projected = project_box(view.camera,film.W,film.H,scene.u,box)
                checks["protected_boxes"] += 1
                checks["boxes_outside_frame"] += int(projected.left<0 or projected.right>film.W
                                                     or projected.top<0 or projected.bottom>film.H)
                if name in scene.by_id:
                    head = camera.subjects(view.shot,t,(name,),crop="head")[name]
                    actual = project_box(view.camera,film.W,film.H,scene.u,head)
                    checks["heads_tested"] += 1
                    checks["heads_outside_frame"] += int(actual.left<0 or actual.right>film.W
                                                         or actual.top<0 or actual.bottom>film.H)
    return dict(checks=dict(checks),cuts=sum(len(s.cinematic.shots) for s in film.scenes)-1,
                triggers=dict(triggers),warnings=warnings)


def main():
    before = Film(ROOT/"before",ss=1)
    after = Film(ROOT/"after",ss=1)
    assert before.N==after.N and before.events()==after.events()
    assert [(c["start"],c["end"],c["speaker"],c["text"]) for c in before.audio_v12["clips"]]==[
        (c["start"],c["end"],c["speaker"],c["text"]) for c in after.audio_v12["clips"]]
    assert all(shots[0]["start_sample"]==samples(s.start) and shots[-1]["end_sample"]==samples(s.end)
               and all(a["end_sample"]==b["start_sample"] for a,b in zip(shots,shots[1:]))
               for s in after.scenes for shots in (s.cinematic.timeline()["shots"],))
    result = {"before":audit("before"),"after":audit("after"),"portrait_sample":audit("after",(720,1280)),
              "dialogue_windows_match":True,"production_events_match":True,"comic_sample_clock_contiguous":True}
    print(json.dumps(result,indent=2,ensure_ascii=False))


if __name__=="__main__":
    main()
