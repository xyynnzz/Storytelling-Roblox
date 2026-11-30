"""Render contact sheets from the same actor, pose and IK path as a film."""
import argparse
from pathlib import Path
from types import SimpleNamespace

from adegan import Aktor
from character_registry import Registry
from stik import Cam, Canvas, font

EXPRESSIONS = ("neutral","happy","angry","sad","afraid","surprised","confused",
               "annoyed","excited","thinking","sarcastic","talking")


def sheet(entry, destination, video=False):
    tiles = [("Depan","depan","neutral","default"),("Kiri","kiri","neutral","default"),
             ("Kanan","kanan","neutral","default"),("Potret","depan","happy","default")]
    tiles += [(expr,"depan",expr,"default") for expr in EXPRESSIONS]
    tiles += [(variant,"depan","neutral",variant) for variant in entry["outfits"] if variant!="default"]
    columns,w,h = 4,280,320
    from PIL import Image, ImageDraw
    image = Image.new("RGB",(w*columns,h*((len(tiles)+columns-1)//columns)+66),"#172A34")
    d = ImageDraw.Draw(image)
    d.text((19,14),entry["profile"]["name"],fill="#fff6dc",font=font("judul",27))
    scene = SimpleNamespace(film=SimpleNamespace(proj={"animasi":"v13.1","arm_rig":"v13.1-r2"}),when=lambda row:row["t"])
    for index,(label,view,emotion,variant) in enumerate(tiles):
        spec = {**entry["appearance"],**entry["outfits"][variant]}
        actor = Aktor(scene,{"id":entry["id"],"x":0,"y":0,"hadap":view,"ekspresi":emotion},{entry["id"]:spec})
        portrait = index>=3 and variant=="default"
        cam = Cam(0,-374*spec["skala"],.96) if portrait else Cam(0,-247*spec["skala"],.50)
        c = Canvas(w-8,h-36,1,cam,1)
        c.fill((222,229,220))
        st = actor.state(.5)
        if emotion=="talking":
            st.update(talk=.8,viseme="open")
        actor.draw_rig(c,.5,st)
        x,y = index%columns*w+4,index//columns*h+61
        image.paste(c.finish(),(x,y))
        d.text((x+8,y+h-32),label,fill="#fff6dc",font=font("judul",16))
    image.save(destination,quality=91,optimize=True)
    motion(entry,destination.with_name(destination.stem+"-motion.jpg"),video)


def motion(entry, destination, video=False):
    from PIL import Image, ImageDraw
    from film import Film
    from tempfile import TemporaryDirectory
    import json
    import subprocess

    uid = entry["id"]
    source = {"ukuran":[640,360],"animasi":"v13.1","arm_rig":"v13.1-r2",
              "interaction_quality":"v13.1","physics_mode":"v13","tokoh":{uid:entry["appearance"]},
              "adegan":[{"latar":"lobi","durasi":5,"tokoh":[{"id":uid,"x":-215,"y":100,"hadap":"kanan",
                  "aksi":[{"t":.30,"ke_x":0,"durasi":1.35,"gaya":"jalan"},
                           {"t":1.85,"hadap":"depan","pose":"bicara_aktif","bicara":True},
                           {"t":2.65,"bicara":False,"hadap":"kanan"}]}],
                  "benda":[{"id":"cup","jenis":"gelas","kelola":True,"x":82*entry["rig"]["scale"],
                            "y":100-219*entry["rig"]["scale"],"skala":.58}],
                  "actions":[{"id":"take","actor":uid,"target":"cup","action":"pickup","start":3.1,
                              "override":{"posisi":[0,100]}}],
                  "opsi":{"crowd":False},"kamera":{"awal":{"x":-100,"y":-153,"z":1.05},
                             "auto_follow":False,"hidup":False,"physics_beats":False}}]}
    with TemporaryDirectory() as directory:
        path = Path(directory)
        (path/"proyek.json").write_text(json.dumps(source))
        film = Film(path,ss=1)
        result = Image.new("RGB",(960,230),"#172A34")
        draw = ImageDraw.Draw(result)
        for i,(moment,label) in enumerate(((.84,"Jalan"),(2.04,"Menoleh"),(2.44,"Bicara"),(3.64,"Ambil gelas"))):
            result.paste(film.frame(round(moment*film.fps)).resize((238,188)),(i*240,0))
            draw.text((i*240+8,197),label,fill="#fff6dc",font=font("judul",17))
        result.save(destination,quality=90,optimize=True)
        if video:
            target = destination.with_suffix(".mp4")
            command = ["ffmpeg","-v","error","-y","-f","rawvideo","-pixel_format","rgb24",
                       "-video_size","640x360","-framerate","15","-i","-","-c:v","libx264",
                       "-preset","fast","-pix_fmt","yuv420p","-movflags","+faststart",str(target)]
            frames = (film.frame(i).convert("RGB").tobytes() for i in range(0,film.N,2))
            subprocess.run(command,input=b"".join(frames),check=True)


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("registry",type=Path)
    cli.add_argument("destination",type=Path)
    cli.add_argument("ids",nargs="*")
    cli.add_argument("--video",action="store_true")
    args = cli.parse_args()
    args.destination.mkdir(parents=True,exist_ok=True)
    registry = Registry(args.registry)
    with registry.edit():
        entries = [registry.load(uid) for uid in (args.ids or registry.index["characters"])]
    for entry in entries:
        sheet(entry,args.destination/(entry["id"]+".jpg"),args.video)


if __name__=="__main__":
    main()
