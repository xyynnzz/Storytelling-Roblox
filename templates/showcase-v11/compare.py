"""Build the V11 screening cut and contact sheet from the two renderer exports."""
import argparse
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont


WINDOWS = [(3.45,5.70),(19.75,22.00),(36.70,39.00),(50.35,52.45),(61.50,63.70)]
STILLS = [(1.40,"Lobi · orientasi"), (6.50,"Lobi · over-the-shoulder"),
          (9.25,"Lobi · reaksi komedi"), (20.80,"Obby · tracking"),
          (26.30,"Obby · tarik mundur"), (31.40,"Kafe · group shot"),
          (37.35,"Kafe · insert gelas"), (51.10,"Hutan · detail kompas"),
          (59.65,"Drama · close-up"), (62.40,"Drama · reaksi pendengar")]
ROOT = Path(__file__).resolve().parents[2]
FONT = ROOT/"assets/fonts/Poppins-Bold.ttf"


def screening(legacy, cinematic, output):
    enable = "+".join(f"between(t,{a},{b})" for a,b in WINDOWS)
    filters = ";".join((
        "[0:v]split[full][v11]", "[v11]scale=960:540[v]", "[1:v]scale=960:540[b]",
        "[b][v]hstack=inputs=2,pad=1920:1080:0:250:color=0x151b29,"
        "drawbox=x=958:y=250:w=4:h=540:color=0x151b29:t=fill,"
        f"drawtext=fontfile={FONT}:text='STORYTELLING ROBLOX':fontsize=58:fontcolor=white:x=(w-tw)/2:y=56,"
        f"drawtext=fontfile={FONT}:text='V10.1  /  KAMERA LEGACY':fontsize=39:fontcolor=0xc9d3e9:x=52:y=161,"
        f"drawtext=fontfile={FONT}:text='V11  /  CINEMATIC DIRECTOR':fontsize=39:fontcolor=0xdffae4:x=1012:y=161,"
        f"drawtext=fontfile={FONT}:text='ADEGAN DAN AKSI YANG SAMA':fontsize=31:fontcolor=0xc9d3e9:x=(w-tw)/2:y=872[cmp]",
        f"[full][cmp]overlay=enable='{enable}'[screening]",
    ))
    subprocess.run(["ffmpeg","-v","error","-y","-filter_complex_threads","2","-i",str(cinematic),
                    "-i",str(legacy),"-filter_complex",filters,"-map","[screening]","-map","0:a:0",
                    "-c:v","libx264","-preset","fast","-crf","19","-pix_fmt","yuv420p",
                    "-c:a","copy","-movflags","+faststart",str(output)],check=True)


def still(path, t):
    raw = subprocess.check_output(["ffmpeg","-v","error","-ss",str(t),"-i",str(path),"-frames:v","1","-vf",
                                   "scale=520:292","-f","rawvideo","-pix_fmt","rgb24","-"])
    return Image.frombytes("RGB",(520,292),raw)


def contact_sheet(legacy, cinematic, output):
    canvas = Image.new("RGB",(1090,104+len(STILLS)*354),(19,26,41))
    draw = ImageDraw.Draw(canvas)
    title, label = ImageFont.truetype(str(FONT),32),ImageFont.truetype(str(FONT),18)
    draw.text((15,8),"STORYTELLING ROBLOX  /  CAMERA CONTACT SHEET",font=title,fill=(240,246,255))
    draw.text((15,62),"V10.1   /   KAMERA LEGACY",font=label,fill=(196,208,232))
    draw.text((555,62),"V11   /   CINEMATIC DIRECTOR",font=label,fill=(186,238,213))
    for i,(time,description) in enumerate(STILLS):
        y = 100+i*354
        draw.text((15,y),f"{time:05.2f}s   {description}",font=label,fill=(240,246,255))
        canvas.paste(still(legacy,time),(15,y+35))
        canvas.paste(still(cinematic,time),(555,y+35))
    canvas.save(output,quality=87,optimize=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("legacy",type=Path)
    p.add_argument("cinematic",type=Path)
    p.add_argument("output",type=Path)
    args = p.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    contact_sheet(args.legacy,args.cinematic,args.output/"contact-sheet.jpg")
    screening(args.legacy,args.cinematic,args.output/"showcase.mp4")


if __name__ == "__main__":
    main()
