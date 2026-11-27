# -*- coding: utf-8 -*-
"""
proyek_baru.py - siapkan folder proyek baru (tidak pernah menimpa folder berisi).

  python3 proyek_baru.py <folder> [--vo file.mp3] [--naskah file.txt] [--rasio 16:9|9:16] [--judul "Judul"] [--media file1.png file2.mp4 ...]

Hasil: <folder>/proyek.json (kerangka), <folder>/input/ (salinan VO + naskah bersih tanpa tag ElevenLabs),
<folder>/input/media/ (salinan screenshot/video user; dipakai lewat field `media[]` di proyek.json).
"""
import os, sys, json, re, shutil, argparse, subprocess

ap = argparse.ArgumentParser()
ap.add_argument("folder")
ap.add_argument("--vo")
ap.add_argument("--naskah")
ap.add_argument("--rasio", default="16:9")
ap.add_argument("--judul", default="Storytime Roblox")
ap.add_argument("--fps", type=int, default=30)
ap.add_argument("--media", nargs="*", default=[], help="screenshot/video user untuk disisipkan")
a = ap.parse_args()

if os.path.exists(a.folder) and os.listdir(a.folder):
    sys.exit(f"[GAGAL] {a.folder} sudah berisi file. Pilih folder baru.")
os.makedirs(os.path.join(a.folder, "input"), exist_ok=True)
vo = None
if a.vo:
    ext = os.path.splitext(a.vo)[1].lower() or ".mp3"
    vo = os.path.join("input", "vo" + ext)
    shutil.copy(a.vo, os.path.join(a.folder, vo))
if a.naskah:
    raw = open(a.naskah, encoding="utf-8", errors="ignore").read()
    clean = re.sub(r"\[[^\]]{1,40}\]", "", raw)            # tag [excited] [short pause] dll
    clean = re.sub(r"[ \t]+", " ", clean)
    open(os.path.join(a.folder, "input", "naskah.bersih.txt"), "w", encoding="utf-8").write(clean.strip() + "\n")
medias = []
if a.media:
    os.makedirs(os.path.join(a.folder, "input", "media"), exist_ok=True)
    for m in a.media:
        if not os.path.isfile(m):
            print(f"[PERIKSA] media tidak ditemukan: {m}")
            continue
        dst = os.path.join("input", "media", re.sub(r"[^\w.\-]+", "_", os.path.basename(m)))
        shutil.copy(m, os.path.join(a.folder, dst))
        medias.append(dst)
size = [1080, 1920] if a.rasio in ("9:16", "portrait", "vertikal") else [1920, 1080]
proj = {"judul": a.judul, "ukuran": size, "fps": a.fps, "vo": vo, "musik": "auto", "mood_musik": "semangat", "subtitle": True,
        "nametag": False, "tokoh": {"dreams": "dreams", "vanesa": "vanesa", "vivy": "vivy", "saka": "saka", "nuy": "nuy", "mak": "mak", "key": "key", "noob": "noob", "pro": "pro", "kiki": "kiki"}, "adegan": []}
if medias:
    proj["media_tersedia"] = medias          # daftar berkas; pakai di adegan lewat "media": [{"file": ...}]
json.dump(proj, open(os.path.join(a.folder, "proyek.json"), "w"), indent=1, ensure_ascii=False)
print("PROYEK", os.path.abspath(a.folder))
for m in medias:
    print("MEDIA", m)
if vo:
    d = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                        os.path.join(a.folder, vo)], capture_output=True, text=True).stdout.strip()
    print("DURASI_VO", d)
