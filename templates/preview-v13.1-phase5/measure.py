"""Export catalog, cue/sample audit, and a sampled render-layout report."""
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parents[1]/"scripts"))

from audio_timeline import RATE, write_json
from camera_geometry import actor_box
from comic_fx import CATALOG, SOUNDS, collides, export_timeline
from film import Film
from stik import Canvas
from subtitles_v12 import caption_layout


def audit_layout(variant):
    film = Film(ROOT/variant,ss=1)
    counts = Counter()
    for scene in film.scenes:
        for frame in range(0,round(scene.dur*film.fps),5):
            t = frame/film.fps
            counts["frames_checked"] += 1
            canvas = Canvas(film.W,film.H,1,scene.cam_at(t),scene.u)
            visible = scene.comic.draw(canvas,t,"front")
            heads = []
            for a in scene.actors:
                if not a.visible(t):
                    continue
                box = actor_box(a,a.state(t),"head")
                p,q = canvas.P(box.left,box.top),canvas.P(box.right,box.bottom)
                heads.append((*p,*q))
            layout = caption_layout(film,film.W,film.H,scene.start+t)
            captions = []
            if layout:
                lines,_,_,_,_,spacing,y = layout
                captions.append((film.W*.08,y-8,film.W*.92,y+len(lines)*spacing+8))
            for _,box in visible:
                counts["symbol_or_text_placements"] += 1
                counts["head_overlaps"] += sum(collides(box,h) for h in heads)
                counts["caption_overlaps"] += sum(collides(box,c) for c in captions)
    return dict(counts)


def main():
    delivery = ROOT/"delivery"
    delivery.mkdir(exist_ok=True)
    film = Film(ROOT/"after",ss=1)
    export_timeline(film,delivery)
    write_json(delivery/"comic-effect-catalog.json",[
        dict(type=kind,category=group,default_audio=SOUNDS.get(kind)) for kind,group in CATALOG.items()
    ])
    master = json.loads((ROOT/"after/out/audio_master_timeline.json").read_text())
    audio = {(row["scene"],row["comic_effect"]):row for row in master["sound_cues"] if row.get("comic_effect")}
    links = []
    for scene in film.scenes:
        by_id = scene.comic.rows
        for row in scene.comic.audio():
            key = scene.idx,row["comic_effect"]
            visual = by_id[key[1]]["start_sample"]
            actual = audio[key]["start"]
            links.append(dict(scene=scene.s["id"],id=key[1],visual_sample=visual,audio_sample=actual,
                              delta_samples=actual-visual,drift_from_authored_audio_samples=actual-row["start"]))
    assert len(audio)==len(links)
    write_json(delivery/"audio-sync.json",dict(sample_rate=RATE,cues=links,
        max_drift_samples=max(abs(row["drift_from_authored_audio_samples"]) for row in links),
        audio_quality=json.loads((ROOT/"after/out/audio_quality_report.json").read_text())))
    write_json(delivery/"layout-qc.json",{variant:audit_layout(variant) for variant in ("after","portrait")})


if __name__=="__main__":
    main()
