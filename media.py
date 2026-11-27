# -*- coding: utf-8 -*-
"""
media.py - sisipkan screenshot (gambar) dan video milik user ke dalam adegan.

Dipakai oleh adegan.py lewat field `media[]` (lihat references/format-adegan.md).
- Gambar: png jpg jpeg webp bmp
- Video : mp4 mov m4v webm mkv avi gif  (frame diekstrak sekali ke out/media/<kunci>/ lalu dipakai ulang)

Tidak ada instalasi tambahan: hanya Pillow + ffmpeg/ffprobe yang sudah dipakai mesin lain.
"""
import os, glob, json, hashlib, subprocess
from PIL import Image, ImageOps, ImageDraw, ImageFilter, ImageChops

IMG_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
VID_EXT = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi", ".gif"}
MAKS_DETIK = 180            # klip yang lebih panjang dipotong segini saat diekstrak
_SRC = {}


def resolve(projdir, f):
    """Path absolut berkas media, atau None bila tidak ada / format tidak didukung."""
    if not f or not isinstance(f, str):
        return None
    p = f if os.path.isabs(f) else os.path.join(projdir, f)
    p = os.path.abspath(p)
    ext = os.path.splitext(p)[1].lower()
    if not os.path.isfile(p) or ext not in IMG_EXT | VID_EXT:
        return None
    return p


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type",
                        "-of", "json", path], capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)
        dur = float(d.get("format", {}).get("duration") or 0)
        aud = any(s.get("codec_type") == "audio" for s in d.get("streams", []))
        return dur, aud
    except Exception:
        return 0.0, False


class Sumber:
    """Satu berkas media yang sudah siap dipakai (gambar dimuat, video diekstrak jadi frame)."""

    def __init__(self, path, W, fps, cache_root):
        self.path = path
        self.fps = fps
        self.video = os.path.splitext(path)[1].lower() in VID_EXT
        self.dur, self.audio, self.n, self.im = 0.0, False, 0, None
        self._last = (None, None)
        if self.video:
            self.dur, self.audio = probe(path)
            self.dur = min(self.dur, MAKS_DETIK)
            st = os.stat(path)
            key = hashlib.md5(f"{path}|{st.st_mtime_ns}|{st.st_size}|{W}|{fps}".encode()).hexdigest()[:12]
            self.dir = os.path.join(cache_root, key)
            ok = os.path.join(self.dir, ".ok")
            if not os.path.exists(ok):
                os.makedirs(self.dir, exist_ok=True)
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-t", str(MAKS_DETIK), "-i", path, "-an",
                                "-vf", f"fps={fps},scale='min({int(W)},iw)':-2", "-q:v", "3",
                                os.path.join(self.dir, "f%05d.jpg")], check=True)
                open(ok, "w").write("ok")
            self.n = len(glob.glob(os.path.join(self.dir, "f*.jpg")))
            if self.n == 0:
                raise RuntimeError(f"video tidak bisa dibaca: {path}")
        else:
            im = ImageOps.exif_transpose(Image.open(path)).convert("RGBA")
            m = int(max(W, 1) * 1.5)
            if max(im.size) > m:
                im.thumbnail((m, m), Image.LANCZOS)
            self.im = im

    def frame(self, ct, ulang=False):
        """Frame pada detik klip `ct` (video: ditahan di frame akhir bila tidak `ulang`)."""
        if not self.video:
            return self.im
        k = int(max(0.0, ct) * self.fps)
        k = k % self.n if ulang else min(k, self.n - 1)
        if self._last[0] != k:
            self._last = (k, Image.open(os.path.join(self.dir, f"f{k + 1:05d}.jpg")).convert("RGBA"))
        return self._last[1]


def buka(path, W, fps, cache_root):
    key = (path, int(W), int(fps))
    if key not in _SRC:
        _SRC[key] = Sumber(path, W, fps, cache_root)
    return _SRC[key]


# ------------------------------------------------------------------ gambar bantu
def cover(im, size):
    return ImageOps.fit(im.convert("RGB"), size, Image.BILINEAR)


def contain(im, size):
    s = min(size[0] / im.width, size[1] / im.height)
    return im.resize((max(2, int(im.width * s)), max(2, int(im.height * s))), Image.BILINEAR)


def kartu(fr, w, h, u, border=(30, 30, 44), zoom=1.0):
    """Kartu bersudut membulat + garis tepi + bayangan. Mengembalikan RGBA (sedikit lebih besar dari w x h)."""
    pad = int(26 * u)
    fr = fr.copy()
    if zoom > 1.001:
        cw, ch = fr.width / zoom, fr.height / zoom
        x0, y0 = (fr.width - cw) / 2, (fr.height - ch) / 2
        fr = fr.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch)))
    fr = fr.resize((w, h), Image.BILINEAR)
    bg = Image.new("RGBA", (w, h), (255, 255, 255, 255))
    bg.alpha_composite(fr)
    r = int(24 * u)
    k = 3
    mask = Image.new("L", (w * k, h * k), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w * k - 1, h * k - 1], radius=r * k, fill=255)
    mask = mask.resize((w, h), Image.LANCZOS)
    out = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, 90), (pad, pad + int(10 * u)), mask)
    sh = sh.filter(ImageFilter.GaussianBlur(14 * u))
    out.alpha_composite(sh)
    card = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    card.paste(bg, (0, 0), mask)
    bw = max(2, int(6 * u))
    ring = Image.new("L", (w * k, h * k), 0)
    dr = ImageDraw.Draw(ring)
    dr.rounded_rectangle([0, 0, w * k - 1, h * k - 1], radius=r * k, fill=255)
    dr.rounded_rectangle([bw * k, bw * k, w * k - 1 - bw * k, h * k - 1 - bw * k], radius=max(1, (r - bw)) * k, fill=0)
    ring = ring.resize((w, h), Image.LANCZOS)
    card.paste(Image.new("RGBA", (w, h), border + (255,)), (0, 0), ring)
    out.alpha_composite(card, (pad, pad))
    return out


def kali_alpha(im, a):
    if a >= 0.999:
        return im
    al = ImageChops.multiply(im.getchannel("A"), Image.new("L", im.size, int(255 * max(0.0, a))))
    im = im.copy()
    im.putalpha(al)
    return im
