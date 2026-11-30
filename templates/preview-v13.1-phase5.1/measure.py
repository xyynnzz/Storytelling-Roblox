"""Reproduce the separate-process episode audit and startup timings."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parents[1]/"scripts"))
from adegan import Aktor
from stik import Cam, Canvas

UID = "CHR_KALONGAWI_PAK_DARMA_001"


def digest(cast, facing):
    scene = SimpleNamespace(film=SimpleNamespace(proj={"animasi":"v13.1","arm_rig":"v13.1-r2"}),
                            when=lambda data:data["t"])
    actor = Aktor(scene,{"id":UID,"x":0,"y":0,"hadap":facing},{UID:cast})
    canvas = Canvas(480,480,1,Cam(0,-240,.81),1)
    actor.draw_rig(canvas,.67,actor.state(.67))
    return sha256(canvas.im.tobytes()).hexdigest()


def audit():
    timings, projects, reports = {}, {}, {}
    with TemporaryDirectory() as path:
        root = Path(path)
        for episode in ("episode-a","episode-b"):
            start = perf_counter()
            subprocess.run([sys.executable,str(ROOT.parents[1]/"scripts/character_registry.py"),
                "--registry",str(root/"registry"),"compile",str(ROOT/(episode+".story.json")),
                str(root/episode),"--no-previews"],check=True)
            timings[episode] = round(perf_counter()-start,5)
            projects[episode] = json.loads((root/episode/"proyek.json").read_text())
            reports[episode] = json.loads((root/episode/"cast-report.json").read_text())
    a,b = projects.values()
    source,alias = a["tokoh"][UID],b["tokoh"][UID]
    formal = b["tokoh"][UID+"-formal"]
    views = {facing:digest(source,facing)==digest(alias,facing) for facing in ("depan","kiri","kanan")}
    identity = all(source[key]==formal[key] for key in ("kulit","rambut","rambut_warna","mata_warna","skala","kumis"))
    assert all(views.values()) and identity and source["kemeja"]!=formal["kemeja"]
    assert set(reports["episode-b"])=={UID}
    assert reports["episode-a"][UID]["mode"]=="generated" and reports["episode-b"][UID]["mode"]=="reused"
    assert b["character_bindings"][UID+"-formal"]==UID
    print(json.dumps({"id":UID,"episode_a":"generated","episode_b":"reused","identical_render_per_view":views,
        "outfit_identity_matches":identity,"outfit_pixels_differ":digest(source,"depan")!=digest(formal,"depan"),
        "rig_matches":reports["episode-a"][UID]["rig"]==reports["episode-b"][UID]["rig"],
        "character_count_generated":len(reports["episode-a"]), "compile_wall_seconds":timings},indent=2))


if __name__=="__main__":
    audit()
