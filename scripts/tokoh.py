# -*- coding: utf-8 -*-
"""
tokoh.py - rig avatar blok gaya Roblox (tanpa merek), gaya flat-vector berwarna: kepala besar bulat berkulit sawo matang,
badan berisi (lengan & kaki bervolume), rambut ber-highlight, bayangan lembut, garis tepi tipis berwarna.

Satuan lokal (skala 1): kaki di y=0, tinggi total ±470, jari-jari kepala 100.
Seragam opsional, tangan = bulatan kulit, sepatu gelap.
Kulit per tokoh lewat field `kulit` (RGB) atau nama di KULIT.
"""
import math
from stik import *
import benda

ROBLOX_WAJAH = True        # wajah simpel ala avatar Roblox: mata hitam polos, tanpa pipi/hidung/bulu mata, mulut senyum/D hitam
HEAD_R = 100.0           # dipakai gaya rambut lama (lingkaran acuan)
HEAD_W, HEAD_H = 170.0, 164.0   # kepala kotak membulat
HEAD_Y = -374.0          # pusat kepala (berdiri)
SHOULDER_Y = -292.0
HIP_Y = -150.0
TORSO_W = 140.0
SIT_DROP = 70.0
UP_ARM = 70.0
FORE_ARM = 70.0
ARM_W = 46.0
LEG_W = 62.0
SHOULDER_X = 93.0

# ------------------------------------------------------------------ casting
# Semua field opsional. rambut: jambul keriting rapi botak kuncir bob uban acak
# Avatar: headphone hoodie selempang garis_tebal lengan_warna ransel (lihat preset 'avatar')
KULIT = {"pucat": (236, 214, 200), "terang": (236, 190, 150), "sawo": (214, 160, 116), "sawo_tua": (186, 130, 90), "coklat": (158, 104, 72),
         "kuning_langsat": (240, 202, 160)}
SRG = (146, 152, 168)        # abu-abu seragam SMA
SRG_TUA = (104, 110, 128)
PRESET = {
    # --- tokoh utama (sesuai avatar): Dreams (cowok) dan Vanesa (cewek). seragam=true -> pakai seragam (opsional)
    "dreams":  dict(kulit="terang", nama="Dreams", jk="l", rambut="dreams", rambut_warna=(150, 212, 116), headphone=True,
                    kemeja=PUTIH, kemeja_garis=(176, 226, 170), lengan="panjang", hoodie=True, selempang=True, ransel=PUTIH,
                    bawah="celana", bawah_warna=(164, 198, 200), tambal=True),
    "vanesa":  dict(kulit="pucat", nama="Vanesa", jk="p", rambut="vanesa", rambut_warna=(204, 190, 180), bulu_mata=True,
                    kemeja=PUTIH, kemeja_garis=(184, 230, 182), lengan="panjang", kelinci=True,
                    bawah="celana", bawah_warna=(170, 200, 222), tambal=True),
    # --- tokoh utama ke-3: Vi (Vivy). Gaya: rambut hitam panjang bergelombang, kacamata hitam merah+putih di kepala, jepit bunga merah,
    #     tank top merah, rok pendek merah, kaos kaki putih + sepatu merah, tas stroberi hati. (Tanpa logo/karakter merek.)
    "vivy":    dict(kulit="pucat", nama="Vi", jk="p", rambut="vivy", rambut_warna=(24, 22, 28), wajah_detail=True, bulu_mata=True,
                    kemeja=(226, 40, 48), kemeja_garis=None, lengan="pendek", lengan_warna=(236, 214, 200), tank=True, hati_dada=True,
                    bawah="rok", bawah_warna=(226, 40, 48), rok_pendek=True, sepatu=(226, 40, 48), krah=False, kancing=False,
                    stroberi=True, kacamata_kepala=True, jepit_bunga=True, kalung=True, anting=True),
    # --- tokoh utama baru (dari lembar referensi): Nuy, Mak (Matcha), Key. Semua wajah detail (mata berwarna, bulu mata, pipi).
    #     Nuy (20, tokoh utama, cute-calm-classy): rambut lurus ash-taupe berponi lurus + pita hitam besar, blazer hitam + pita putih,
    #     rok kotak hitam-abu, kaki putih bergaris hitam + sepatu platform hitam, tas boneka kelinci hitam berhati.
    "nuy":     dict(kulit="pucat", nama="Nuy", jk="p", rambut="nuy", rambut_warna=(176, 154, 150), wajah_detail=True, bulu_mata=True,
                    mata_warna=(84, 170, 214), pita=(26, 24, 30),
                    kemeja=(34, 32, 40), kemeja_garis=None, lengan="panjang", dasi=PUTIH, kancing=False,
                    bawah="rok", bawah_warna=(58, 58, 68), rok_pendek=True, rok_kotak=(176, 178, 192),
                    kaki_warna=(250, 248, 252), kaki_garis=(26, 24, 30), sepatu=(26, 24, 30),
                    kelinci=True, kelinci_warna=(30, 28, 36)),
    #     Mak / Matcha (20, tokoh utama, calm-soft-smart): topi putih polos (tanpa logo), rambut hitam panjang bergelombang jatuh ke satu sisi,
    #     atasan knit putih gaya cheongsam (kancing kodok hitam), celana lebar putih berenda.
    "mak":     dict(kulit=(240, 220, 206), nama="Mak", jk="p", rambut="mak", rambut_warna=(24, 22, 28), wajah_detail=True, bulu_mata=True,
                    mata_warna=(64, 46, 46), topi=PUTIH,
                    kemeja=(250, 250, 252), kemeja_garis=None, lengan="panjang", krah=False, kancing=False, kancing_cina=True,
                    bawah="celana", bawah_warna=(248, 248, 250), renda=True, sepatu=(248, 248, 250)),
    #     Key (18, teman dekat, cute-calm-sporty): topi putih berbintang abu, rambut hitam dua kuncir panjang berponi lurus,
    #     tank top belang mint, celana lebar krem bermotif kucing, tas ransel beruang putih.
    "key":     dict(kulit=(246, 218, 196), lengan_warna=(246, 218, 196), nama="Key", jk="p", rambut="key", rambut_warna=(24, 22, 28), wajah_detail=True, bulu_mata=True,
                    mata_warna=(64, 156, 166), topi=PUTIH, topi_bintang=(170, 172, 182),
                    kemeja=PUTIH, kemeja_garis=(168, 224, 210), lengan="pendek", tank=True, tanpa_lengan=True, krah=False, kancing=False,
                    bawah="celana", bawah_warna=(240, 228, 208), motif_kucing=True, sepatu=(240, 228, 208),
                    ransel=PUTIH, tas_beruang=True),
    #     Saka (22, tokoh utama, santai-cerdas-humoris-setia; teman Dreams): topi putih bercoret wajah-wajah kecil, rambut hitam berponi acak,
    #     kacamata kotak hitam, hoodie putih + dasi merah piksel, celana pendek putih, sepatu putih, tas botol minyak bayi pink (polos, tanpa merek).
    "saka":    dict(kulit=(244, 210, 190), nama="Saka", jk="l", rambut="acak", rambut_warna=(24, 22, 28),
                    kacamata="kotak", topi=PUTIH, topi_coret=True,
                    kemeja=PUTIH, kemeja_garis=None, lengan="pendek", hoodie=PUTIH, tanpa_tali=True, dasi=(176, 22, 40),
                    bawah="celana", bawah_warna=PUTIH, celana_pendek=True, sepatu=PUTIH, tas_botol=True),
    # --- NPC / pemeran pendukung: pemain Roblox-style (avatar blok). Nama bisa diganti lewat field "nama" / id di proyek.json
    "noob":    dict(jk="l", kulit=(246, 214, 84), nama="Noob", rambut="botak", kemeja=(60, 120, 220), kemeja_garis=None, lengan="pendek",
                    bawah="celana", bawah_warna=(90, 190, 100)),
    "pro":     dict(jk="l", kulit="terang", nama="Pro", rambut="jambul", rambut_warna=HITAM, kacamata=True, kemeja=(46, 50, 66), lengan="panjang",
                    hoodie=True, bawah="celana", bawah_warna=(70, 76, 96)),
    "kiki":    dict(jk="p", kulit="sawo", nama="Kiki", hijab=(255, 170, 200), hijab_tua=PINK_TUA, kemeja=(255, 236, 150), lengan="panjang",
                    bawah="rok", bawah_warna=(120, 160, 240), bulu_mata=True),
    "bayu":    dict(jk="l", kulit="sawo_tua", nama="Bayu", rambut="keriting", rambut_warna=(62, 40, 34), kemeja=(255, 150, 90), lengan="pendek",
                    bawah="celana", bawah_warna=(60, 70, 110), headphone=True),
    "mira":    dict(jk="p", kulit="terang", nama="Mira", rambut="bob", rambut_warna=(120, 70, 50), kemeja=(200, 150, 240), lengan="pendek",
                    bawah="rok", bawah_warna=(60, 60, 90), bulu_mata=True),
    "admin":   dict(jk="l", kulit="sawo", nama="Admin", rambut="rapi", rambut_warna=HITAM, kemeja=(30, 34, 46), dasi=MERAH_TUA, lengan="panjang",
                    bawah="celana", bawah_warna=(30, 34, 46), kacamata=True, skala=1.05),
    # --- dunia nyata (di balik layar) ---
    "ayah":    dict(jk="l", kulit="sawo_tua", nama="Ayah", rambut="rapi", rambut_warna=(70, 70, 80), kumis=True, kemeja=(200, 224, 250), dasi=None, bawah="celana", bawah_warna=NAVY, skala=1.08),
    "ibu":     dict(jk="p", kulit="sawo", nama="Ibu", hijab=HIJAU, hijab_tua=HIJAU_TUA, kemeja=(250, 236, 214), dasi=None, bawah="rok", bawah_warna=COKLAT_TUA, bulu_mata=True, skala=1.04),
    "adik":    dict(jk="p", kulit="kuning_langsat", nama="Adik", rambut="bob", rambut_warna=HITAM, kemeja=(255, 226, 120), dasi=None, bawah="rok", bawah_warna=PINK_TUA, bulu_mata=True, skala=0.8),
}


# V2: penyelarasan tujuh pemeran dengan lembar referensi baru.
PRESET["dreams"].update(rambut_warna=(143, 196, 120), kemeja_garis=(185, 213, 171), bawah_warna=(166, 192, 199), kuping_kucing=True)
PRESET["vanesa"].update(wajah_detail=True, mata_warna=(76, 59, 76), rambut_warna=(195, 181, 179), kemeja_garis=(187, 217, 173))
PRESET["vivy"].update(nama="Vivy", bawah="celana", bawah_warna=(244, 220, 205), hati_dada=False, huruf_dada=True, mata_warna=(83, 52, 47))
PRESET["nuy"].update(rambut_warna=(190, 169, 172), mata_warna=(72, 158, 207))
PRESET["mak"].update(topi_emblem=True)
PRESET["key"].update(mata_warna=(53, 130, 143), bawah_warna=(242, 231, 214))
PRESET["saka"].update(rambut_warna=(20, 19, 24))

PRESET["vi"] = PRESET["vivy"]
PRESET["matcha"] = PRESET["mak"]


def casting(spec):
    """spec = nama preset (str) atau dict {'dasar': 'raka', ...override}. Kembalikan dict lengkap."""
    if isinstance(spec, str):
        spec = {"dasar": spec}
    source = spec.get("dasar","dreams")
    base = {} if source=="classic_generated" else dict(PRESET.get(source,PRESET["dreams"]))
    if source=="classic_generated":
        base["generated_character"] = True
    base.update({k: (tuple(v) if isinstance(v, list) and len(v) == 3 and all(isinstance(i, int) for i in v) else v)
                 for k, v in spec.items() if k != "dasar"})
    base.setdefault("skala", 1.0)
    base.setdefault("kulit", "sawo")
    if base.get("seragam"):         # ganti pakaian jadi seragam SMA, rambut + aksesori tetap
        base.update(kemeja=PUTIH, kemeja_garis=None, lengan="pendek", dasi=SRG_TUA, hoodie=False, selempang=False,
                    kelinci=False, tambal=False, bawah="celana" if base.get("jk", "l") == "l" else "rok", bawah_warna=SRG)
    return base


def kulit_of(p):
    """Warna kulit tokoh (RGB) dari p['kulit']: nama di KULIT atau tuple/list RGB."""
    k = p.get("kulit", "sawo")
    if isinstance(k, str):
        return KULIT.get(k, KULIT["sawo"])
    return tuple(k)


WARNA = {"putih": PUTIH, "hitam": HITAM, "merah": MERAH, "biru": BIRU, "biru_tua": BIRU_TUA, "pink": PINK, "kuning": KUNING,
         "hijau": HIJAU, "ungu": UNGU, "oranye": ORANYE, "coklat": COKLAT, "abu": ABU, "navy": NAVY, "krem": KRIM,
         "biru_muda": BIRU_MUDA, "pink_muda": PINK_MUDA, "hijau_muda": HIJAU_MUDA, "merah_tua": MERAH_TUA}


def warna(v, default=None):
    if v is None:
        return default
    if isinstance(v, str):
        return WARNA.get(v, default)
    return tuple(v)


# ------------------------------------------------------------------ ekspresi
# eyes: oval arc_up arc_dn half wide spark wink dot | mouth: open smile o frown flat wave smirk grin pout yawn
EKSPRESI = {
    "senang":   dict(eyes="oval", mouth="open", open=0.62, blush=0.55),
    "tenang":   dict(eyes="oval", mouth="smile", blush=0.35),
    "tertawa":  dict(eyes="arc_up", mouth="grin", open=1.0, blush=0.9),
    "kaget":    dict(eyes="wide", mouth="o", brow=(14, 0, 0), blush=0.0),
    "marah":    dict(eyes="oval", mouth="gigit", brow=(-4, -1.0, -1.0), blush=0.0, vein=True, small=0.9),
    "mikir":    dict(eyes="oval", mouth="flat_miring", brow=(0, 0.2, 1.2), blush=0.0, look=(0.35, -0.5)),
    "sedih":    dict(eyes="oval", mouth="frown", brow=(0, 0.9, 0.9), blush=0.0, tear=True, hl=1.3),
    "malu":     dict(eyes="arc_up", mouth="wave", blush=1.0, sweat=True, small=0.8),
    "ngantuk":  dict(eyes="half", mouth="flat", blush=0.0),
    "menguap":  dict(eyes="arc_dn", mouth="yawn", blush=0.0),
    "tidur":    dict(eyes="arc_dn", mouth="smile", blush=0.4),
    "semangat": dict(eyes="spark", mouth="grin", open=0.9, blush=0.8),
    "panik":    dict(eyes="dot", mouth="wave_o", brow=(8, 0.8, 0.8), blush=0.0, sweat=True),
    "bangga":   dict(eyes="half", mouth="smirk", blush=0.4, brow=(0, -0.3, -0.3)),
    "jahil":    dict(eyes="wink", mouth="smirk", blush=0.5),
    "cemberut": dict(eyes="oval", mouth="pout", blush=0.9, brow=(-2, -0.5, -0.5)),
    "cemas":    dict(eyes="oval", mouth="wave", brow=(2, 0.9, 0.9), blush=0.0, sweat=True),
    "lega":     dict(eyes="arc_dn", mouth="open", open=0.35, blush=0.5, sweat=True),
    "terpana":  dict(eyes="spark", mouth="o", brow=(10, 0, 0), blush=0.6),
    "datar":    dict(eyes="dot", mouth="flat", blush=0.0),
}
ALIAS_EKS = {"senyum": "tenang", "kecewa": "sedih", "bingung": "mikir", "gembira": "senang", "ketawa": "tertawa",
             "heran": "kaget", "kesal": "cemberut", "takut": "panik", "ngakak": "tertawa", "ceria": "senang"}


def eks(name):
    name = ALIAS_EKS.get(name, name)
    return EKSPRESI.get(name, EKSPRESI["senang"])


def expression(st):
    ex = eks(st.get("expr", "senang"))
    weights = st.get("face")
    if not weights or len(weights) == 1:
        return ex
    ex = dict(ex)
    for key, default in (("blush", 0), ("open", .5), ("hl", 1), ("small", 1)):
        ex[key] = sum(eks(name).get(key, default) * weight for name, weight in weights.items())
    ex["brow"] = tuple(sum(eks(name).get("brow", (0, 0, 0))[i] * weight
                           for name, weight in weights.items()) for i in range(3))
    return ex


# ------------------------------------------------------------------ pose
# lengan: (a, e, tangan) a=bahu (0 turun,90 samping,180 atas) e=siku (+ terus keluar/atas, - melipat). tangan: m p t f
def _P(L, R, **k):
    d = dict(L=L, R=R, legs="stand", sit=0.0, lean=0.0, tilt=0.0)
    d.update(k)
    return d


POSE = {
    "diam":        _P((14, 10, "m"), (14, 10, "m")),
    "santai":      _P((10, 6, "m"), (10, 6, "m")),
    "lambai":      _P((14, 10, "m"), (150, 22, "m"), wave="R"),
    "lambai2":     _P((150, 22, "m"), (150, 22, "m"), wave="LR"),
    "tunjuk":      _P((26, -80, "m"), (84, -6, "p"), tilt=-2),
    "tunjuk_kiri": _P((84, -6, "p"), (26, -80, "m"), tilt=2),
    "tunjuk_atas": _P((26, -86, "m"), (168, 14, "p")),
    "ide":         _P((26, -86, "m"), (166, 18, "p"), tilt=-3),
    "pinggang":    _P((46, -112, "m"), (46, -112, "m")),
    "jempol":      _P((46, -112, "m"), (92, 46, "t")),
    "silang":      _P((28, -128, "m"), (28, -128, "m")),
    "sorak":       _P((158, 18, "m"), (158, 18, "m"), lean=-3),
    "peregangan":  _P((168, 8, "m"), (168, 8, "m"), lean=-5, tilt=-4),
    "garuk":       _P((164, 36, "m"), (14, 10, "m"), tilt=6),
    "mikir":       _P((24, -150, "m"), (50, -150, "m"), tilt=-6),
    "dagu":        _P((14, 10, "m"), (56, -158, "m"), tilt=7),
    "kaget":       _P((100, 24, "m"), (100, 24, "m"), lean=-5),
    "sedih":       _P((6, 4, "m"), (6, 4, "m"), lean=3, tilt=8),
    "marah":       _P((40, -108, "f"), (40, -108, "f"), lean=3),
    "kepal":       _P((16, -110, "f"), (16, -110, "f")),
    "menyerahkan": _P((62, -14, "m"), (62, -14, "m")),
    "angkat_tangan": _P((14, 10, "m"), (170, 6, "m")),
    "angkat_bahu": _P((52, -104, "m"), (52, -104, "m"), tilt=-4),
    "tepuk":       _P((42, -118, "m"), (42, -118, "m")),
    "menguap":     _P((14, 10, "m"), (30, -150, "m"), tilt=-3),
    "pegang_dada": _P((14, 10, "m"), (30, -138, "m")),
    "hormat":      _P((14, 10, "m"), (150, -112, "m")),
    "jalan":       _P((14, 10, "m"), (14, 10, "m"), legs="walk", swing=1.0),
    "lari":        _P((38, -80, "m"), (38, -80, "m"), legs="walk", swing=1.9, lean=9),
    "berjinjit":   _P((14, 10, "m"), (14, 10, "m"), legs="walk", swing=0.5),
    "duduk":       _P((26, -92, "m"), (26, -92, "m"), legs="stand", sit=1.0),
    "duduk_santai": _P((18, -40, "m"), (18, -40, "m"), sit=1.0, lean=-4),
    "duduk_hp":    _P((34, -128, "m"), (34, -128, "m"), sit=1.0, tilt=10, lean=3),
    "duduk_nulis": _P((30, -70, "m"), (40, -112, "m"), sit=1.0, tilt=12, lean=10),
    "duduk_game":  _P((36, -118, "m"), (36, -118, "m"), sit=1.0, tilt=4, lean=-3),
    "duduk_sorak": _P((158, 18, "m"), (158, 18, "m"), sit=1.0, lean=-4),
    "pegang_hp":   _P((34, -128, "m"), (34, -128, "m"), tilt=8),
    "pegang_buku": _P((34, -122, "m"), (34, -122, "m")),
    "menulis":     _P((30, -70, "m"), (40, -112, "m"), tilt=10, lean=6),
    "membungkuk":  _P((22, 4, "m"), (22, 4, "m"), lean=22, tilt=6),
    "bersandar":   _P((14, 10, "m"), (14, 10, "m"), lean=-8),
    "memeluk":     _P((30, -142, "m"), (30, -142, "m")),
    "tidur":       _P((8, 6, "m"), (8, 6, "m"), lean=-82),
    "tidur_kanan": _P((8, 6, "m"), (8, 6, "m"), lean=82),
    "hormat_bendera": _P((14, 10, "m"), (150, -118, "m")),
}
POSE.update({
    "bicara_aktif": _P((40,-70,"m"),(65,-35,"m")),
    "melambaikan": _P((14,10,"m"),(150,22,"m"),wave="R"),
    "menari": _P((70,20,"m"),(70,20,"m"),legs="wide"),
    "mengangguk": _P((14,10,"m"),(14,10,"m")),
    "lompat": _P((95,20,"m"),(95,20,"m")),
})
ALIAS_POSE = {"berdiri": "diam", "salam": "lambai", "nunjuk": "tunjuk", "cheer": "sorak", "jongkok": "duduk"}


def pose_def(name):
    return POSE.get(ALIAS_POSE.get(name, name), POSE["diam"])


# ------------------------------------------------------------------ tokoh
def _cham(pts, ch):
    """Potong sudut poligon (chamfer) sehingga blok terlihat membulat sedikit."""
    out, n = [], len(pts)
    for i in range(n):
        v, pv, nx = pts[i], pts[i - 1], pts[(i + 1) % n]
        for q in (pv, nx):
            dx, dy = q[0] - v[0], q[1] - v[1]
            L = math.hypot(dx, dy) or 1.0
            k = min(ch, L * 0.45) / L
            out.append((v[0] + dx * k, v[1] + dy * k))
    # urutan: tiap titik -> (menuju sebelumnya, menuju berikutnya)
    return out


def _rr(cx, cy, w, h, r, n=5):
    """Persegi panjang membulat (titik-titik)."""
    pts = []
    for (sx, sy, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        ccx, ccy = cx + sx * (w / 2 - r), cy + sy * (h / 2 - r)
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((ccx + r * math.cos(a), ccy + r * math.sin(a)))
    return pts


def _head_shape(cx, cy, w, h, n=18):
    """Soft crown, rounded jaw, classic block-like cheeks."""
    pts=[]
    for sx,sy,a0 in ((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
        rx=w*(.40 if sy>0 else .50); ry=h*(.34 if sy>0 else .50)
        for i in range(n+1):
            a=math.radians(a0+90*i/n)
            pts.append((cx+sx*(w/2-rx)+rx*math.cos(a),cy+sy*(h/2-ry)+ry*math.sin(a)))
    return pts


def _quad(p0, p1, w, f0=0.0, f1=1.0, ext0=0.0, ext1=0.0):
    """Balok dari p0 ke p1 selebar w; f0..f1 = potongan sepanjang balok. Kembalikan 4 sudut."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy) or 1.0
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    a = (p0[0] + dx * f0 - ux * ext0, p0[1] + dy * f0 - uy * ext0)
    b = (p0[0] + dx * f1 + ux * ext1, p0[1] + dy * f1 + uy * ext1)
    h = w / 2
    return [(a[0] + nx * h, a[1] + ny * h), (b[0] + nx * h, b[1] + ny * h), (b[0] - nx * h, b[1] - ny * h), (a[0] - nx * h, a[1] - ny * h)]


def _star(cx, cy, r, rot=0.0):
    pts = []
    for i in range(10):
        a = math.radians(-90 + rot + i * 36)
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    return pts


def _rot(p, ang):
    c, s = math.cos(ang), math.sin(ang)
    return (p[0] * c - p[1] * s, p[0] * s + p[1] * c)


def _capt(m=11.0, n=7):
    """Garis atas rambut yang MEMBUNGKUS kepala balok (tepi kiri -> atas -> tepi kanan) dengan margin m,
    supaya sudut kepala yang membulat tidak pernah menembus rambut."""
    # Symmetric elliptical crown, split exactly at the centre.
    rx, ry = HEAD_W/2+m+5, HEAD_H/2+m+5
    return [(-rx,-4)] + [(rx*math.cos(math.pi+math.pi*i/(2*n)), ry*math.sin(math.pi+math.pi*i/(2*n))) for i in range(2*n+1)] + [(rx,-4)]


def _capL(m=11.0, n=7):
    return _capt(m,n)[:n+2]


def _capR(m=11.0, n=7):
    return _capt(m,n)[n+1:]


def _ellpts(cx, cy, rx, ry, n=44):
    return [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)]


class Tokoh:
    def __init__(self, spec):
        self.p = casting(spec)

    # st: x y s flip lean tilt sit look expr talk blink arms legs phase amp bob squash bawa
    def draw(self, c, st):
        p = self.p
        if st.get("hadap") in ("kiri", "kanan"):
            from sideview import draw_profile
            return draw_profile(c, p, st)
        s = st["s"] * p["skala"]
        arm_state = st if st.get("arm_r2") else None
        if st.get("seat_constraint"):
            from interaction_polish import align_seat
            st = align_seat(st,HIP_Y-6,s)
        fl = st["flip"]
        sx, sy = st.get("squash", (1.0, 1.0))
        lean = math.radians(st.get("lean", 0))
        sit = st.get("sit", 0.0)
        dy = SIT_DROP * sit + st.get("body_drop", 0)
        X0, Y0 = st["x"], st["y"] + st.get("hop", 0)
        cl, sl = math.cos(lean), math.sin(lean)

        def T(lx, ly, nodrop=False):
            if not nodrop:
                ly = ly + dy                      # badan turun saat duduk
            lx = lx * fl
            rx, ry = lx * cl - ly * sl, lx * sl + ly * cl
            return (X0 + rx * s * sx, Y0 + ry * s * sy)

        def TT(pts):
            return [T(*q) for q in pts]

        def inverse(x, y):
            rx = (x - X0) / (s * sx)
            ry = (y - Y0) / (s * sy)
            return ((rx * cl + ry * sl) * fl, -rx * sl + ry * cl - dy)

        def hair_points(pts):
            sway = st.get("hair_sway", 0)
            return [T(x + sway * clamp((y + 390) / 250)**2, y) for x, y in pts]

        ow = 4.2 * s
        kemeja = warna(p.get("kemeja"), PUTIH)
        kemeja2 = warna(p.get("kemeja_garis"))
        dasi = warna(p.get("dasi"))
        bawah_c = warna(p.get("bawah_warna"), HITAM)
        sepatu = warna(p.get("sepatu"), (250, 250, 252))
        skin = kulit_of(p)
        skin_t = gelap(skin, 0.14)
        self._ctx = dict(T=T, TT=TT, s=s, fl=fl, ow=ow, skin=skin, kemeja=kemeja, kemeja2=kemeja2, bawah_c=bawah_c, sepatu=sepatu)
        self._ctx["contact_accurate"] = st.get("polished_interactions", False)
        if st.get("polished"):
            self._ctx["shoulder_sway"] = st["shoulder_sway"]
        c.bayang(st["x"], st["y"] + 3 * s, 92 * s, 14 * s, a=70)

        # ---- belakang: ransel + rambut panjang
        rn = st.get("ransel") or p.get("ransel")
        if rn:
            rc = warna(rn, UNGU) if not isinstance(rn, bool) else UNGU
            if p.get("tas_beruang"):       # ransel beruang: kuping bulat mengintip di atas bahu
                for sg in (-1, 1):
                    c.poly(TT(_ellpts(sg * 52, -292, 20, 20, 14)), rc, ow, OUT)
                    c.poly(TT(_ellpts(sg * 52, -292, 10, 10, 10)), (236, 214, 200))
            c.poly(TT(_cham([(-78, -282), (78, -282), (78, -166), (-78, -166)], 12)), rc, ow, OUT)
            c.poly(TT(_cham([(-60, -214), (60, -214), (60, -176), (-60, -176)], 8)), terang(rc, .12), ow * .7, OUT)
        if p.get("tas_botol"):             # botol minyak bayi pink (polos): miring, ujung atas mengintip di bahu
            th = math.radians(24 + st.get("bag_sway", 0))
            ct, st_ = math.cos(th), math.sin(th)
            def _bt(pts_, cx_=70, cy_=-236):
                return [(cx_ + x_ * ct - y_ * st_, cy_ + x_ * st_ + y_ * ct) for (x_, y_) in pts_]
            c.poly(TT(_cham(_bt([(-24, -84), (24, -84), (28, 70), (-28, 70)]), 12)), (252, 252, 254), ow, OUT)
            c.poly(TT(_cham(_bt([(-26, -18), (26, -18), (27, 40), (-27, 40)]), 8)), (246, 146, 186), ow * .6, OUT)
            c.poly(TT(_ellpts(*_bt([(0, 10)])[0], 9, 9, 10)), (255, 226, 238))
            c.poly(TT(_cham(_bt([(-13, -118), (13, -118), (15, -84), (-15, -84)]), 5)), (244, 130, 176), ow, OUT)
            c.poly(TT(_cham(_bt([(-9, -132), (9, -132), (11, -118), (-11, -118)]), 4)), (252, 252, 254), ow * .8, OUT)
        if p.get("rambut") == "nuy":       # lurus panjang di belakang badan
            hc = warna(p.get("rambut_warna"), HITAM)
            c.poly(hair_points(_cham([(-108, -430), (108, -430), (112, -300), (104, -150), (-104, -150), (-112, -300)], 16)), hc, ow, OUT)
            for gx in (-70, -35, 0, 35, 70):
                c.line(hair_points([(gx, -300), (gx * 1.04, -160)]), gelap(hc, .12), 3.4 * s, False)
        if p.get("rambut") == "key":       # dua kuncir panjang jatuh di sisi badan
            hc = warna(p.get("rambut_warna"), HITAM)
            for sg in (-1, 1):
                c.poly(hair_points(_cham([(sg * 92, -420), (sg * 150, -400), (sg * 160, -300), (sg * 152, -170), (sg * 132, -96), (sg * 100, -150), (sg * 96, -290)], 14)), hc, ow, OUT)
                c.line(hair_points([(sg * 128, -380), (sg * 140, -250), (sg * 132, -140)]), (70, 68, 78), 3.0 * s, False)
        if p.get("rambut") in ("vivy", "mak"):      # panjang bergelombang di belakang badan
            hc = warna(p.get("rambut_warna"), HITAM)
            Lk = [(-98 - 10 * math.sin(k * 1.1 + 1) * (k / 10.0), -392 + k * 26) for k in range(11)]
            Rk = [(98 + 10 * math.sin(k * 1.1) * (k / 10.0), -392 + k * 26) for k in range(11)]
            c.poly(hair_points(Lk + [(-72, -132), (-34, -158), (8, -128), (46, -156), (90, -134)] + Rk[::-1]), hc, ow, OUT)
            for gx in (-80, -44, 40, 76):
                c.curve(hair_points([(gx, -300), (gx * 1.06 + 6, -250), (gx * 1.02 - 6, -205), (gx * 1.08, -165)]), gelap(hc, .0) if False else (70, 68, 78), 3.2 * s)
        if p.get("rambut") == "vanesa":
            hc = warna(p.get("rambut_warna"), HITAM)
            c.poly(hair_points(_cham([(-104, -430), (104, -430), (108, -300), (96, -180), (-96, -180), (-108, -300)], 16)), hc, ow, OUT)
            for gx in (-70, -35, 0, 35, 70):
                c.line(hair_points([(gx, -300), (gx * 1.05, -190)]), gelap(hc, .12), 3.4 * s, False)

        # ---- kaki
        feet, knees, hip = self._legs(st, T, sit)
        if "interaction_geometry" in st:
            st["interaction_geometry"].update(hip_y=sum(v[1] for v in hip)/2,
                                               foot_y=[v[1]+7*s for v in feet])
        skirt = p.get("bawah") == "rok"
        for i in (0, 1):
            ax, ay = hip[i]
            kx, ky = knees[i]
            fx, fy = feet[i]
            lw = (LEG_W - (10 if skirt else 0)) * s
            short_ = (not skirt) and p.get("celana_pendek")
            lc = (warna(p.get("kaki_warna"), skin) if skirt else (skin if short_ else bawah_c))
            ext = 6 * s
            for (u0, u1, f0, f1) in ((hip[i], knees[i], 0.0, 1.0), (knees[i], feet[i], 0.0, 1.0)):
                q = _quad(u0, u1, lw, ext0=ext if u0 is hip[i] else 0.0, ext1=ext * .6)
                c.poly(_cham(q, 6 * s), lc, ow, OUT)
            if short_:                                  # celana pendek: menutup paha sampai sekitar lutut
                q = _quad(hip[i], knees[i], lw * 1.16, ext0=ext, f0=0.0, f1=0.84, ext1=0.0)
                c.poly(_cham(q, 6 * s), bawah_c, ow, OUT)
                c.poly(_quad(hip[i], knees[i], lw * 1.16, f0=0.74, f1=0.84), gelap(bawah_c, .07))
            # sepatu = bagian bawah betis
            q = _quad(knees[i], feet[i], lw * 1.06, f0=0.66, f1=1.0, ext1=7 * s)
            c.poly(_cham(q, 7 * s), sepatu, ow, OUT)
            q = _quad(knees[i], feet[i], lw * 1.06, f0=0.9, f1=1.0, ext1=7 * s)
            c.poly(q, gelap(sepatu, .09))
            if skirt and p.get("kaos_kaki", True) and not p.get("kaki_warna"):
                q = _quad(knees[i], feet[i], lw * 1.02, f0=0.4, f1=0.68)
                c.poly(q, PUTIH)
            if skirt and p.get("kaki_garis"):      # pita garis di betis (kaus kaki / celana panjang bergaris)
                gc_ = warna(p["kaki_garis"], HITAM)
                for (g0, g1) in ((0.46, 0.54), (0.60, 0.68)):
                    c.poly(_quad(knees[i], feet[i], lw * 1.01, f0=g0, f1=g1), gc_)
            if not skirt and p.get("tambal"):
                self._tambal(c, (ax, ay), (kx, ky), s, i)
            if not skirt and p.get("renda"):       # renda putih di ujung celana
                c.poly(_quad(knees[i], feet[i], lw * 1.0, f0=0.50, f1=0.60), (228, 228, 236))
                for k_ in range(5):
                    t_ = -0.4 + k_ * 0.2
                    mx_ = knees[i][0] + (feet[i][0] - knees[i][0]) * 0.55 + t_ * lw * .7
                    my_ = knees[i][1] + (feet[i][1] - knees[i][1]) * 0.55
                    c.ell(mx_, my_, 2.4 * s, 2.4 * s, PUTIH)
            if not skirt and p.get("motif_kucing"):    # kucing kecil bercoret coklat di ujung celana
                cc_ = (150, 104, 76)
                bx_ = knees[i][0] + (feet[i][0] - knees[i][0]) * 0.80
                by_ = knees[i][1] + (feet[i][1] - knees[i][1]) * 0.80
                c.ell(bx_, by_, 9 * s, 8 * s, cc_)
                for sg_ in (-1, 1):
                    c.poly([(bx_ + sg_ * 3 * s, by_ - 6 * s), (bx_ + sg_ * 9 * s, by_ - 6 * s), (bx_ + sg_ * 7 * s, by_ - 14 * s)], cc_)
        if skirt:
            hem = HIP_Y + (38 if p.get("rok_pendek") else 70) + dy * 0.9
            c.poly(TT(_cham([(-72, HIP_Y - 14), (72, HIP_Y - 14), (84, hem), (-84, hem)], 8)), bawah_c, ow, OUT)
            for gx in (-50, -25, 0, 25, 50):
                c.line(TT([(gx * .85, HIP_Y - 6), (gx * 1.1, hem - 2)]), gelap(bawah_c, .13), 3.2 * s, False)
            if p.get("rok_kotak"):                 # motif kotak-kotak (plaid)
                pc_ = warna(p["rok_kotak"], ABU)
                for gx in (-56, -28, 0, 28, 56):
                    c.line(TT([(gx * .9, HIP_Y - 8), (gx * 1.08, hem - 3)]), pc_, 2.6 * s, False)
                for k_ in (0.34, 0.68):
                    yy_ = HIP_Y - 14 + (hem - HIP_Y + 14) * k_
                    c.line(TT([(-78 * (0.9 + .1 * k_), yy_), (78 * (0.9 + .1 * k_), yy_)]), pc_, 2.6 * s, False)

        # ---- torso (blok)
        torso = [(-TORSO_W / 2, SHOULDER_Y), (TORSO_W / 2, SHOULDER_Y), (TORSO_W / 2, HIP_Y), (-TORSO_W / 2, HIP_Y)]
        c.poly(TT(_cham(torso, 9)), kemeja, ow, OUT)
        if kemeja2:
            n = 8
            for k in range(n):
                if k % 2 == 0:
                    y0 = SHOULDER_Y + (HIP_Y - SHOULDER_Y) * k / n
                    y1 = SHOULDER_Y + (HIP_Y - SHOULDER_Y) * (k + 1) / n
                    c.poly(TT([(-TORSO_W / 2 + 2, y0 + (2 if k == 0 else 0)), (TORSO_W / 2 - 2, y0 + (2 if k == 0 else 0)), (TORSO_W / 2 - 2, y1 - (2 if k == n - 2 else 0)), (-TORSO_W / 2 + 2, y1 - (2 if k == n - 2 else 0))]), kemeja2)
            c.poly(TT(_cham(torso, 9)), None, ow * .8, gelap(kemeja2, .30))
        if p.get("component_uniform"):
            from character_creator import draw_component
            draw_component(c,p,T,s,"component_uniform","front")
        if p.get("tank"):            # tank top: pita kulit di atas dada (bahu terbuka)
            c.poly(TT(_cham([(-TORSO_W / 2, SHOULDER_Y), (TORSO_W / 2, SHOULDER_Y), (TORSO_W / 2, SHOULDER_Y + 20), (-TORSO_W / 2, SHOULDER_Y + 20)], 3)), skin, ow, OUT)
        if p.get("hati_dada"):       # hati putih di dada (pengganti logo)
            hx_, hy_ = 0, -222
            for sg in (-1, 1):
                c.ell(*T(sg * 11, hy_ - 6), 13 * s, 13 * s, PUTIH)
            c.poly(TT([(-23, hy_ - 2), (23, hy_ - 2), (0, hy_ + 26)]), PUTIH)
        if p.get("huruf_dada"):
            c.text(*T(0, -222), "m", 43 * s, fill=PUTIH)
        if p.get("kalung"):
            c.curve(TT([(-36, SHOULDER_Y + 4), (0, SHOULDER_Y + 28), (36, SHOULDER_Y + 4)]), (206, 210, 224), 3.2 * s)
        if p.get("kancing_cina"):        # kerah tegak + kancing kodok hitam (atasan gaya cheongsam)
            c.poly(TT(_cham([(-24, SHOULDER_Y - 6), (24, SHOULDER_Y - 6), (22, SHOULDER_Y + 16), (-22, SHOULDER_Y + 16)], 5)), (240, 240, 246), ow * .7, OUT)
            for yy in (SHOULDER_Y + 40, SHOULDER_Y + 76, SHOULDER_Y + 112):
                c.line(TT([(-16, yy), (0, yy + 5), (16, yy)]), HITAM, 3.4 * s, False)
                c.ell(*T(-16, yy), 3.6 * s, 3.6 * s, HITAM)
                c.ell(*T(16, yy), 3.6 * s, 3.6 * s, HITAM)
            c.line(TT([(0, SHOULDER_Y + 16), (0, SHOULDER_Y + 112)]), (214, 214, 224), 2.4 * s, False)
        # bayangan sisi kanan + ikat pinggang
        c.poly(TT([(40, SHOULDER_Y + 4), (TORSO_W / 2 - 3, SHOULDER_Y + 4), (TORSO_W / 2 - 3, HIP_Y - 4), (40, HIP_Y - 4)]), (30, 24, 60, 30))
        if p.get("bawah") == "celana" and not kemeja2:
            c.line(TT([(-TORSO_W / 2 + 2, HIP_Y - 6), (TORSO_W / 2 - 2, HIP_Y - 6)]), gelap(bawah_c, .42), 8 * s, False)
        if not p.get("hijab") and not p.get("hoodie"):
            c.poly(TT([(0, SHOULDER_Y + 30), (-26, SHOULDER_Y), (26, SHOULDER_Y)]), skin_t)
        # krah + dasi (seragam)
        if p.get("krah", True) and not kemeja2 and not p.get("hoodie"):
            c.poly(TT([(0, SHOULDER_Y + 32), (-28, SHOULDER_Y - 2), (-6, SHOULDER_Y - 2)]), PUTIH, ow * .7, OUT)
            c.poly(TT([(0, SHOULDER_Y + 32), (28, SHOULDER_Y - 2), (6, SHOULDER_Y - 2)]), PUTIH, ow * .7, OUT)
        if dasi:
            c.poly(TT([(-8, SHOULDER_Y + 14), (8, SHOULDER_Y + 14), (6, SHOULDER_Y + 28), (-6, SHOULDER_Y + 28)]), dasi, ow * .7, OUT)
            c.poly(TT([(-6, SHOULDER_Y + 28), (6, SHOULDER_Y + 28), (11, SHOULDER_Y + 66), (0, SHOULDER_Y + 82), (-11, SHOULDER_Y + 66)]), dasi, ow * .7, OUT)
        elif p.get("kancing", True) and not kemeja2 and not p.get("hoodie"):
            for yy in (-250, -222, -194):
                c.ell(*T(0, yy), 3.6 * s, 3.6 * s, (150, 154, 170))
        if kemeja == PUTIH and not kemeja2 and not p.get("hoodie"):
            c.poly(TT(_cham([(-50, -250), (-30, -250), (-30, -222), (-40, -212), (-50, -222)], 4)), BIRU, 2 * s, OUT)
            c.ell(*T(-40, -237), 3.4 * s, 3.4 * s, KUNING_MUDA)
        if st.get("tali_ransel"):
            for sgn in (-1, 1):
                c.line(TT([(sgn * 40, SHOULDER_Y), (sgn * 40, HIP_Y - 8)]), warna(st["ransel"], UNGU) if not isinstance(st["ransel"], bool) else UNGU, 12 * s, False)

        # ---- hijab: drape di bawah dagu
        if p.get("hijab"):
            hj, hjd = warna(p["hijab"]), warna(p.get("hijab_tua"), gelap(warna(p["hijab"]), .15))
            c.blob(TT([(-118, -366), (-130, -312), (-112, -256), (-60, -222), (0, -208), (60, -222), (112, -256), (130, -312), (118, -366), (0, -420)]), hj, ow, OUT, n=7)
            c.curve(TT([(-76, -266), (-34, -246), (0, -236)]), hjd, 5 * s)
            c.curve(TT([(76, -266), (34, -246), (0, -236)]), hjd, 5 * s)
            c.curve(TT([(-104, -300), (-64, -270)]), hjd, 4 * s)
            c.curve(TT([(104, -300), (64, -270)]), hjd, 4 * s)
            if dasi:
                c.poly(TT([(-7, -220), (7, -220), (5, -206), (-5, -206)]), dasi, ow * .7, OUT)
                c.poly(TT([(-5, -206), (5, -206), (10, -172), (0, -160), (-10, -172)]), dasi, ow * .7, OUT)

        # ---- kerah hoodie putih + tali (di bawah kepala)
        if p.get("hoodie"):
            hd = warna(p["hoodie"], PUTIH) if not isinstance(p["hoodie"], bool) else PUTIH
            c.poly(TT(_cham([(-62, SHOULDER_Y - 18), (62, SHOULDER_Y - 18), (66, SHOULDER_Y + 14), (30, SHOULDER_Y + 40), (-30, SHOULDER_Y + 40), (-66, SHOULDER_Y + 14)], 14)), hd, ow, OUT)
            c.poly(TT([(-30, SHOULDER_Y + 8), (30, SHOULDER_Y + 8), (24, SHOULDER_Y + 32), (-24, SHOULDER_Y + 32)]), gelap(skin, .12))
            for sg in (() if p.get("tanpa_tali") else (-1, 1)):
                c.line(TT([(sg * 9, SHOULDER_Y + 34), (sg * 11, SHOULDER_Y + 82)]), (96, 100, 112), 4.6 * s, False)
                c.line(TT([(sg * 11, SHOULDER_Y + 74), (sg * 11, SHOULDER_Y + 86)]), HITAM, 5.6 * s, False)
                c.ell(*T(sg * 10, SHOULDER_Y + 30), 3.6 * s, 3.6 * s, (120, 124, 136))

        # ---- tali selempang + tas kelinci
        if p.get("selempang"):
            c.poly(TT([(-50, SHOULDER_Y), (-34, SHOULDER_Y), (-26, HIP_Y - 8), (-42, HIP_Y - 8)]), (200, 202, 210), 2 * s, OUT)
            c.poly(TT(_cham([(-52, -238), (-32, -238), (-32, -214), (-52, -214)], 3)), (214, 216, 222), 2 * s, OUT)
            c.line(TT([(-46, -231), (-38, -231)]), (120, 124, 136), 3 * s, False)
        def bag_point(x, y):
            return T(x + st.get("bag_sway", 0) * clamp((y - SHOULDER_Y) / 110), y)

        def bag_points(points):
            return [bag_point(*point) for point in points]

        if p.get("kelinci"):
            self._kelinci(c, bag_point, bag_points, s, ow)
        if p.get("stroberi"):
            self._stroberi(c, bag_point, bag_points, s, ow)

        # ---- lengan (di depan badan)
        arms = st["arms"]
        hands = {}
        for side, key in (("L", -1), ("R", 1)):
            a, e, hk = arms[side]
            hands[side] = self._arm(c, T, s, key, a, e, hk, warna(p.get("lengan_warna"), kemeja),
                                    ow, st.get("reach", {}).get(side), inverse, st.get("v10", False),
                                    arm_state)

        # ---- kepala
        self._head(c, st, T, s, fl, ow)
        return hands

    # ------------------------------------------------------------ aksesori
    def _kelinci(self, c, T, TT, s, ow):
        kc = warna(self.p.get("kelinci_warna"), PUTIH)       # warna boneka (hitam untuk Nuy)
        gelapk = sum(kc) < 300
        mata_k = PUTIH if gelapk else HITAM
        c.poly(TT([(-46, SHOULDER_Y), (-32, SHOULDER_Y), (40, -196), (28, -190)]), (236, 236, 242) if not gelapk else (60, 58, 70), 1.6 * s, OUT)
        bx, by = 32, -178
        for sg in (-1, 1):
            c.poly(TT(_ellpts(bx + sg * 14, by - 44, 9, 24, 12)), kc, ow * .7, OUT)
            c.poly(TT(_ellpts(bx + sg * 14, by - 42, 4, 15, 10)), (250, 206, 216) if not gelapk else (96, 92, 108))
        c.poly(TT(_ellpts(bx, by + 6, 24, 24, 16)), kc, ow * .7, OUT)
        c.poly(TT(_ellpts(bx, by - 18, 26, 22, 16)), kc, ow * .7, OUT)
        for sg in (-1, 1):
            c.ell(*T(bx + sg * 9, by - 18), 2.4 * s, 2.8 * s, mata_k)
            c.poly(TT(_ellpts(bx + sg * 16, by - 12, 5, 3.4, 8)), (250, 160, 180, 190))
        c.line(TT([(bx - 3, by - 11), (bx, by - 8), (bx + 3, by - 11)]), (120, 90, 100) if not gelapk else (220, 214, 224), 1.8 * s, False)
        for sg in (-1, 1):
            c.poly(TT(_ellpts(bx + sg * 16, by + 30, 11, 8, 10)), kc, ow * .6, OUT)
        if gelapk:                                            # hati putih di perut + renda di telinga
            for sg in (-1, 1):
                c.ell(*T(bx + sg * 5, by + 2), 6 * s, 6 * s, PUTIH)
            c.poly(TT([(bx - 11, by + 4), (bx + 11, by + 4), (bx, by + 18)]), PUTIH)
            for sg in (-1, 1):
                for k_ in range(3):
                    c.ell(*T(bx + sg * 22, by - 28 + k_ * 9), 3.4 * s, 3.4 * s, (236, 236, 242))

    def _stroberi(self, c, T, TT, s, ow):
        """Tas selempang stroberi berbentuk hati (merah, biji putih, daun hijau)."""
        mr = (226, 40, 48)
        c.line(TT([(64, SHOULDER_Y + 2), (62, -240), (56, -210)]), mr, 7 * s, False)
        bx, by = 56, -168
        c.blob(TT([(bx, by + 46), (bx - 34, by + 10), (bx - 38, by - 14), (bx - 20, by - 32), (bx, by - 18), (bx + 20, by - 32), (bx + 38, by - 14), (bx + 34, by + 10)]), mr, ow, OUT, n=7)
        c.poly(TT(_ellpts(bx - 18, by - 16, 9, 5, 10)), (255, 120, 120, 150))      # kilau
        for (dx, dy) in ((-18, -4), (6, -8), (22, 4), (-6, 14), (12, 22), (-22, 14), (2, 34)):
            c.ell(*T(bx + dx, by + dy), 3.6 * s, 5 * s, PUTIH)
        gr = (64, 170, 70)
        for sg in (-1, 1):
            c.poly(TT([(bx, by - 26), (bx + sg * 30, by - 46), (bx + sg * 22, by - 22)]), gr, ow * .7, OUT)
        c.ell(*T(bx, by - 28), 8 * s, 8 * s, terang(gr, .1), ow * .6, OUT)

    def _rb(self):
        """True = wajah simpel ala Roblox (mata hitam polos). Karakter dengan wajah_detail=True memakai mata berkilau, bulu mata, pipi."""
        return ROBLOX_WAJAH and not self.p.get("wajah_detail")

    def _tambal(self, c, p0, p1, s, i):
        """Tambalan kotak-kotak hijau + garis putus-putus di paha (celana patchwork)."""
        G1, G2 = (84, 148, 106), (210, 232, 214)
        if i == 0:
            q = _quad(p0, p1, 24 * s, f0=0.30, f1=0.58)
            c.poly(q, G1)
            mid = lambda a, b, t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            qa = _quad(p0, p1, 11 * s, f0=0.33, f1=0.42)
            c.poly(qa, G2)
            qb = _quad(p0, p1, 11 * s, f0=0.46, f1=0.55)
            c.poly(qb, G2)
        else:
            q = _quad(p0, p1, 22 * s, f0=0.18, f1=0.50)
            c.poly(q, G2)
            for k in (0.22, 0.34, 0.46):
                c.poly(_quad(p0, p1, 22 * s, f0=k, f1=k + 0.06), G1 + (170,))
            c.poly(_quad(p0, p1, 11 * s, f0=0.18, f1=0.50), G1 + (170,))
        # jahitan putus-putus
        for k in (0.64, 0.7, 0.76):
            c.poly(_quad(p0, p1, 24 * s, f0=k, f1=k + 0.03), (255, 255, 255, 220))

    # ------------------------------------------------------------ kaki
    def _legs(self, st, T, sit):
        stance = st.get("legs", "stand")
        ph, amp = st.get("phase", 0.0), st.get("amp", 0.0)
        feet, knees, hips = [], [], []
        for sgn in (-1, 1):
            hx = sgn * 33
            fx, fy = sgn * 33, 0.0
            if stance == "walk" and amp > 0.01:
                q = ph + (0 if sgn < 0 else math.pi)
                hx = sgn * 33 * (1 - 0.6 * min(1.0, amp))
                fx = hx + math.sin(math.sin(q) * 0.5 * amp) * 150
                fy = -max(0.0, -math.cos(q)) * 18 * amp
            elif st.get("jump_pose", 0) > 0:
                j = st["jump_pose"]; fx += sgn * 24*j; fy -= (30 if sgn < 0 else 55)*j
            elif stance == "wide":
                fx = sgn * 66
            hipw = T(hx, HIP_Y - 6)
            f_stand, f_sit = T(fx, fy - 4, True), T(hx + 96, -4.0, True)
            if st.get("v10"):
                dx, dy = st["feet"][int(sgn > 0)]
                dx += sgn * 33 * (1 + st["width"])
                scale = st["s"] * self.p["skala"]
                sx, sy = st["squash"]
                foot_y = st["y"] + st.get("hop", 0) + (dy - 7) * scale * sy
                f_stand = (st["x"] + dx * st["flip"] * scale * sx, foot_y)
                f_sit = (st["x"] + (hx + 96) * st["flip"] * scale * sx, foot_y)
            foot = (lerp(f_stand[0], f_sit[0], sit), lerp(f_stand[1], f_sit[1], sit))
            if "seat_feet" in st:
                sx, sy = st["seat_feet"][int(sgn > 0)]
                foot = (sx, sy - 7 * st["s"] * self.p["skala"])
            mid = ((hipw[0] + foot[0]) / 2, (hipw[1] + foot[1]) / 2)
            k_sit = T(hx + 88, HIP_Y + SIT_DROP - 4, True)
            knee = (lerp(mid[0], k_sit[0], sit), lerp(mid[1], k_sit[1], sit))
            feet.append(foot)
            knees.append(knee)
            hips.append(hipw)
        return feet, knees, hips

    # ------------------------------------------------------------ lengan
    def _arm(self, c, T, s, sgn, a, e, hk, sleeve, ow, target, inverse, v10, arm_state=None):
        ctx = self._ctx
        skin, kemeja2 = ctx["skin"], ctx["kemeja2"]
        if arm_state is not None:
            from arm_rig import projected_arm
            rig = projected_arm(arm_state,s,"L" if sgn < 0 else "R")
            S,E,H = (rig[key] for key in ("shoulder","elbow","tip"))
        else:
            S,E,H,grip = self._legacy_arm_points(T,sgn,a,e,target,inverse,v10)
        w = ARM_W * s
        panjang = self.p.get("lengan", "pendek" if not kemeja2 else "panjang") == "panjang"
        # lengan atas
        q = _quad(S, E, w, ext0=w * 0.45, ext1=w * 0.10)
        c.poly(_cham(q, 6 * s), sleeve, ow, OUT)
        if kemeja2 and not self.p.get("tanpa_lengan"):
            self._belang(c, S, E, w, kemeja2, ext0=w * 0.45, ext1=w * 0.10, n=5)
        if not panjang:       # lengan baju pendek: sisa lengan atas = kulit
            q = _quad(S, E, w * .96, f0=0.62, f1=1.0, ext1=w * 0.10)
            c.poly(_cham(q, 5 * s), skin, ow, OUT)
        # lengan bawah
        q = _quad(E, H, w * .97, ext0=w * 0.10)
        c.poly(_cham(q, 6 * s), skin if not panjang else sleeve, ow, OUT)
        if panjang:
            if kemeja2:
                self._belang(c, E, H, w * .97, kemeja2, ext0=w * 0.10, n=5, hingga=0.84)
            q = _quad(E, H, w * .90, f0=0.82, f1=1.0)
            c.poly(_cham(q, 5 * s), skin, ow, OUT)
        # bayangan lengan
        c.poly(_quad(S, E, w * .26, ext0=w * 0.40), (30, 24, 60, 26)) if False else None
        dirv = (H[0] - E[0], H[1] - E[1])
        ang = math.atan2(dirv[1], dirv[0])
        if hk == "p":
            fe = (H[0] + math.cos(ang) * 28 * s, H[1] + math.sin(ang) * 28 * s)
            c.poly(_cham(_quad(H, fe, 14 * s, ext0=4 * s), 3 * s), skin, ow * .8, OUT)
        if hk == "t":
            c.poly(_cham(_quad((H[0], H[1] - 6 * s), (H[0] + sgn * 2 * s, H[1] - 26 * s), 15 * s), 3 * s), skin, ow * .8, OUT)
        # titik pegang = tengah blok tangan
        if arm_state is not None:
            return rig
        hc = (H[0] - math.cos(ang) * 12 * s, H[1] - math.sin(ang) * 12 * s)
        if ctx["contact_accurate"] and target and target[2]:
            hc = T(*grip)
        return {"pos": hc, "ang": ang, "elbow": E}

    def _legacy_arm_points(self, T, sgn, a, e, target, inverse, v10):
        ctx = self._ctx
        grip = None
        if v10:
            weight = e_io((max(a, abs(e)) - 14) / 20)
            a, e = a * lerp(.35, 1, weight), e * lerp(.35, 1, weight)
        elif 0 <= a <= 24 and abs(e) <= 24:      # lengan balok menggantung hampir lurus (tidak mengembang)
            a, e = a * 0.35, e * 0.35
        ar, br = math.radians(a), math.radians(a + e)
        shift = 0 if target else ctx.get("shoulder_sway",0)*sgn
        sh = (sgn * SHOULDER_X, SHOULDER_Y + 20 + shift)
        el = (sh[0] + sgn * math.sin(ar) * UP_ARM, sh[1] + math.cos(ar) * UP_ARM)
        hd = (el[0] + sgn * math.sin(br) * FORE_ARM, el[1] + math.cos(br) * FORE_ARM)
        if target and target[2]:
            from animation import reach_arm
            grip = (hd[0] - sgn * math.sin(br) * 12, hd[1] - math.cos(br) * 12)
            el, grip = reach_arm(sh, el, grip, UP_ARM, FORE_ARM - 12, target, inverse, sgn)
            length = math.dist(el, grip)
            if length > 1e-6:
                hd = tuple(g + (g - j) * 12 / length for j, g in zip(el, grip))
        return T(*sh), T(*el), T(*hd), grip

    def _belang(self, c, p0, p1, w, col, ext0=0.0, ext1=0.0, n=5, hingga=1.0):
        """Belang melintang pada balok lengan (n pita, selang-seling)."""
        for k in range(n):
            if k % 2 == 1:
                f0, f1 = k / n * hingga, (k + 1) / n * hingga
                c.poly(_quad(p0, p1, w - 4 * self._ctx["s"], f0=f0, f1=f1, ext0=0), col)

    # ------------------------------------------------------------ kepala
    def _head(self, c, st, T, s, fl, ow):
        p = self.p
        ex = expression(st)
        tilt = math.radians(st.get("tilt", 0))
        look = st.get("look", (0.0, 0.0))
        lk = ex.get("look")
        if lk and abs(look[0]) < .01 and abs(look[1]) < .01:
            look = lk
        fem = bool(p.get("hijab")) or p.get("bulu_mata")
        hij = bool(p.get("hijab"))
        cx, cy = st.get("head_shift", 0.0), HEAD_Y
        face_rx, face_ry = (HEAD_W / 2 - 4, HEAD_H / 2 - 4) if hij else (HEAD_W / 2, HEAD_H / 2)
        fcy = cy + (8 if hij else 0)

        def H(lx, ly):
            lx += st.get("hair_sway", 0) * clamp((ly - 75) / 165)**2
            rx, ry = _rot((lx, ly), tilt * fl)
            return T(cx + rx, fcy + ry)

        def HH(pts):
            return [H(*q) for q in pts]

        # belakang rambut
        hair_c = warna(p.get("rambut_warna"), HITAM)
        r = p.get("rambut")
        skin = kulit_of(p)
        skin_t = gelap(skin, 0.10)
        if hij:
            hj, hjd = warna(p["hijab"]), warna(p.get("hijab_tua"), gelap(warna(p["hijab"]), .15))
            c.poly(HH(_cham(_rr(0, -8, 236, 226, 60), 6)), hj, ow, OUT)
            c.poly(HH(_rr(-6, -18, 218, 208, 56)), hj)
        if r in ("kuncir",) and not hij:
            c.ell(*H(-100, -66), 30 * s, 30 * s, hair_c, ow, OUT)
            c.ell(*H(100, -66), 30 * s, 30 * s, hair_c, ow, OUT)
        if r == "keriting" and not hij:
            for i, a in enumerate(range(188, 353, 15)):
                rr = 94 + (6 if i % 2 else 0)
                c.ell(*H(math.cos(math.radians(a)) * rr, math.sin(math.radians(a)) * rr * .9 - 6), 30 * s, 30 * s, hair_c, ow * .9, OUT)
        # wajah: balok kepala membulat; lapisan terang bergeser = bayangan bawah-kanan
        face = HH(_head_shape(0, 0, face_rx * 2, face_ry * 2))
        c.poly(face, skin_t, ow, OUT)
        c.poly(HH(_head_shape(-3, -5, face_rx * 2 - 8, face_ry * 2 - 10)), skin)
        if r in (None, "botak") and not hij:
            c.curve(HH(arc_pts(0, 0, face_rx*.83, face_ry*.83, 218, 285, 18)), terang(skin,.18), 3*s)
        # rambut depan
        if not hij:
            self._hair_front(c, H, HH, s, ow, r, hair_c, p)
        else:
            hjd2 = warna(p.get("hijab_tua"), gelap(warna(p["hijab"]), .15))
            c.curve(HH(arc_pts(0, -2, face_rx + 1, face_ry + 1, 205, 335, 12)), hjd2, 4.2 * s)
        if p.get("headphone") and not hij:
            gc = (60, 62, 74)
            c.curve(HH(arc_pts(0, 2, face_rx + 14, face_ry + 18, 184, 356, 26)), gelap(gc, .3), 17 * s)
            c.curve(HH(arc_pts(0, 2, face_rx + 14, face_ry + 18, 184, 356, 26)), gc, 11 * s)
            for sg in (-1, 1):
                c.poly(HH(_cham(_rr(sg * (face_rx + 8), -4, 26, 62, 8), 3)), gc, ow, OUT)
                c.poly(HH(_rr(sg * (face_rx + 3), -4, 8, 44, 3)), (96, 98, 112))
            for (sg, ang) in ((-1, -14), (1, 12)):      # jepit bintang coklat di bando
                a0 = math.radians(-90 + sg * 62)
                bx, by = math.cos(a0) * (face_rx + 14), math.sin(a0) * (face_ry + 18) + 2
                if p.get("kuping_kucing"):
                    c.poly(HH([(bx-16, by+8), (bx, by-25), (bx+19, by+8)]), gc, ow * .8, (150, 96, 66))
                else:
                    c.poly(HH(_star(bx + sg * 2, by - 6, 21, ang)), (150, 96, 66), ow * .9, OUT)
        if p.get("pita") and not hij:        # pita besar di atas kepala (Nuy)
            pc = warna(p["pita"], HITAM)
            for sg in (-1, 1):
                c.blob(HH([(sg * 6, -100), (sg * 40, -128), (sg * 76, -122), (sg * 70, -86), (sg * 40, -80), (sg * 6, -92)]), pc, ow, OUT, n=6)
                c.line(HH([(sg * 14, -98), (sg * 48, -112)]), terang(pc, .22), 2.6 * s, False)
                c.line(HH([(sg * 14, -92), (sg * 50, -92)]), terang(pc, .22), 2.6 * s, False)
            c.blob(HH([(-12, -112), (12, -112), (14, -84), (-14, -84)]), gelap(pc, .0) if False else terang(pc, .08), ow, OUT, n=5)
        if p.get("kacamata_kepala") and not hij:
            def sun(cx, cy, ang, col, lens):
                a_ = math.radians(ang)
                for sg in (-1, 1):
                    for (w_, h_, fill, o_) in ((58, 26, col, ow * .8), (44, 15, lens, 0)):
                        q_ = [_rot(pt, a_) for pt in _rr(sg * 31, 0, w_, h_, 10 if w_ > 50 else 6)]
                        q_ = [(cx + x_, cy + y_) for x_, y_ in q_]
                        c.poly(HH(_cham(q_, 3) if w_ > 50 else q_), fill, o_, OUT if o_ else None)
                bx_, by_ = _rot((0, 0), a_)
                c.line(HH([(cx - 5, cy), (cx + 5, cy)]), col, 5 * s, False)
            sun(4, -104, -5, (226, 40, 48), (34, 30, 40))
            sun(-2, -84, -3, (250, 250, 252), (252, 214, 228))
        if p.get("jepit_bunga") and not hij:
            for k in range(5):
                a_ = math.radians(k * 72 - 90)
                c.poly(HH(_ellpts(-68 + math.cos(a_) * 9, -58 + math.sin(a_) * 9, 7, 7, 10)), (230, 50, 60), ow * .5, OUT)
            c.poly(HH(_ellpts(-68, -58, 4.5, 4.5, 8)), (255, 214, 90))
        if p.get("anting") and not hij:
            sway = st.get("bag_sway", 0)
            c.line(HH([(face_rx + 6, 14), (face_rx + 8 + sway, 66)]), (206, 210, 222), 2.6 * s, False)
            c.poly(HH(_star(face_rx + 8 + sway, 74, 8, 0)), (214, 218, 228), ow * .5, OUT)
        if p.get("component_hair") or p.get("component_face"):
            from character_creator import draw_component
            draw_component(c,p,H,s,"component_hair","front")
            draw_component(c,p,H,s,"component_face","front")
        # topi/peci
        if p.get("peci"):
            c.poly(HH([(-78, -72), (-70, -118), (0, -130), (70, -118), (78, -72), (0, -58)]), HITAM, ow, OUT)
        if p.get("topi"):
            tc = warna(p["topi"] if not isinstance(p["topi"], bool) else "merah", MERAH)
            c.blob(HH([(-92, -50), (-84, -112), (0, -138), (84, -112), (92, -50), (0, -44)]), tc, ow, OUT)
            c.poly(HH([(40, -56), (136, -48), (136, -36), (40, -42)]), gelap(tc, .15), ow * .8, OUT)
            if p.get("topi_coret"):            # coretan wajah-wajah kecil abu-abu (topi bersulam)
                gc = (136, 138, 152)
                for (fx_, fy_, rr_) in ((-58, -92, 10), (-14, -112, 9), (34, -100, 11), (66, -80, 8), (-34, -70, 7)):
                    pts_ = _ellpts(fx_, fy_, rr_, rr_, 14)
                    c.line(HH(pts_ + [pts_[0]]), gc, 2.2 * s, False)
                    c.ell(*H(fx_ - rr_ * .35, fy_ - rr_ * .2), 1.5 * s, 1.5 * s, gc)
                    c.ell(*H(fx_ + rr_ * .35, fy_ - rr_ * .2), 1.5 * s, 1.5 * s, gc)
                    c.line(HH([(fx_ - rr_ * .4, fy_ + rr_ * .4), (fx_ + rr_ * .4, fy_ + rr_ * .4)]), gc, 1.8 * s, False)
                c.line(HH([(-76, -66), (-60, -60), (-44, -68)]), gc, 2.0 * s, False)
                c.line(HH([(8, -76), (24, -64), (40, -74)]), gc, 2.0 * s, False)
            if p.get("topi_emblem"):
                # Siluet atlet generik, mengikuti aksen hitam pada referensi.
                c.poly(HH(_ellpts(0, -109, 5, 5, 12)), HITAM)
                c.line(HH([(0,-103),(0,-88),(-15,-75)]), HITAM, 5*s, False)
                c.line(HH([(0,-88),(14,-79),(21,-90)]), HITAM, 5*s, False)
                c.line(HH([(-17,-97),(0,-101),(15,-116)]), HITAM, 4*s, False)
            if p.get("topi_bintang"):          # bintang abu di depan topi (Key)
                c.poly(HH(_star(0, -92, 17, 0)), warna(p["topi_bintang"], ABU), ow * .5, OUT)

        # fitur wajah
        lx_, ly_ = look
        fs = 0.92 if hij else 1.0
        fx0, fy0 = lx_ * 15, ly_ * 8
        eyes = ex["eyes"]
        blink = st.get("blink", 0.0)
        ec = (-34 * fs, 34 * fs)
        eye_y = -4 * fs + fy0
        ew, eh = (9.5, 15.5) if self._rb() else (11.5, 17.5 * (1.12 if fem else 1.0))
        hlk = ex.get("hl", 1.0)
        for i, ex_ in enumerate(ec):
            ex_ = ex_ + fx0
            if eyes in ("oval", "wide", "spark", "dot", "half", "wink") and not (eyes == "wink" and i == 1):
                sc = 1.3 if eyes == "wide" else 1.0
                hh = eh * sc * (1 - 0.9 * blink)
                if eyes == "half":
                    hh = eh * 0.52 * (1 - 0.9 * blink if st.get("v10") else 1)
                if eyes == "dot":
                    lid = 1 - .9 * blink if st.get("v10") else 1
                    c.poly(HH(_ellpts(ex_, eye_y, 13, 13 * lid, 16)), PUTIH, ow * .8, OUT)
                    c.poly(HH(_ellpts(ex_ + lx_ * 3, eye_y, 4.5, 4.5 * lid, 10)), OUT)
                else:
                    mcol = warna(p.get("mata_warna"))
                    if mcol and hh > 6:        # iris berwarna + pupil gelap (mata besar ekspresif)
                        c.poly(HH(_ellpts(ex_, eye_y, ew * sc, hh, 18)), mcol, ow * .6, OUT)
                        c.poly(HH(_ellpts(ex_ + lx_ * 2, eye_y + hh * .1, ew * sc * .62, hh * .66, 16)), OUT)
                    else:
                        c.poly(HH(_ellpts(ex_, eye_y, ew * sc, hh, 18)), OUT)
                    if eyes == "half":
                        c.poly(HH([(ex_ - ew - 2, eye_y - hh - 2), (ex_ + ew + 2, eye_y - hh - 2), (ex_ + ew + 2, eye_y - hh * 0.2), (ex_ - ew - 2, eye_y - hh * 0.2)]), None)
                    if hh > 6 and eyes != "wide" and not self._rb():
                        c.poly(HH(_ellpts(ex_ - 3.5, eye_y - hh * .38, 4.6 * hlk, 4.6 * hlk, 10)), PUTIH)
                    if eyes == "wide" and hh > 6 and not self._rb():
                        c.poly(HH(_ellpts(ex_ - 3, eye_y - hh * .3, 4, 4, 10)), PUTIH)
                if eyes == "spark":
                    c.poly(HH(_ellpts(ex_ + 4, eye_y + 6, 3.6, 3.6, 8)), PUTIH)
                if eyes == "half":  # kelopak
                    c.line(HH([(ex_ - ew - 3, eye_y - hh * .4), (ex_ + ew + 3, eye_y - hh * .4)]), OUT, 5 * s)
            if eyes == "arc_up" or (eyes == "wink" and i == 1):      # ^ ^
                c.curve(HH(arc_pts(ex_, eye_y + 8, 15, 15, 200, 340, 10)), OUT, 5.2 * s)
            if eyes == "arc_dn":                                       # ⌣ ⌣
                c.curve(HH(arc_pts(ex_, eye_y - 4, 15, 12, 20, 160, 10)), OUT, 5.2 * s)
            if fem and not self._rb() and p.get("bulu_mata", True) and eyes in ("oval", "wide", "spark", "half", "wink", "dot"):
                sg = -1 if i == 0 else 1
                for k in (0, 1):
                    c.line(HH([(ex_ + sg * 11, eye_y - 10 + k * 7), (ex_ + sg * (19 + k * 2), eye_y - 18 + k * 8)]), OUT, 3.6 * s)
        # kacamata
        if p.get("kacamata") == "kotak":       # bingkai kotak hitam tebal
            for ex_ in ec:
                c.poly(HH(_rr(ex_ + fx0, eye_y, 62, 44, 9, 5)), (255, 255, 255, 36), 4.6 * s, (22, 20, 26))
            c.line(HH([(ec[0] + 31 + fx0, eye_y - 6), (ec[1] - 31 + fx0, eye_y - 6)]), (22, 20, 26), 4.0 * s)
            for sg in (-1, 1):
                c.line(HH([(sg * (ec[1] + 31) + fx0 * 0, eye_y - 8), (sg * (ec[1] + 44), eye_y - 12)]), (22, 20, 26), 3.4 * s)
        elif p.get("kacamata"):
            for ex_ in ec:
                c.poly(HH(_ellpts(ex_ + fx0, eye_y, 30, 30, 22)), (255, 255, 255, 60), 3.0 * s, TINTA)
            c.line(HH([(ec[0] + 30 + fx0, eye_y - 4), (ec[1] - 30 + fx0, eye_y - 4)]), TINTA, 3.4 * s)
        # alis
        br = ex.get("brow")
        if br:
            lift, tl, tr = br
            for i, (bx, tv) in enumerate(((ec[0], tl), (ec[1], tr))):
                sg = -1 if i == 0 else 1
                by = eye_y - 34 * fs - lift
                outer = (bx + fx0 + sg * 17, by + tv * 11)
                inner = (bx + fx0 - sg * 17, by - tv * 11)
                mid = (bx + fx0, by - 6 + (4 if abs(tv) > .5 else 0) + (-6 if lift > 6 else 0))
                c.curve(HH([outer, mid, inner]), OUT, 5.6 * s)
        # pipi
        bl = ex.get("blush", 0.0)
        if bl > 0.02 and not self._rb():
            for sg in (-1, 1):
                pc = mix(skin, (236, 84, 100), .6)
                c.poly(HH(_ellpts(sg * 58 * fs + fx0 * .6, 28 * fs + fy0 * .4, 17, 10.5, 16)), pc + (int(185 * bl),))
        # hidung kecil (garis bayangan)
        if not self._rb():
            c.curve(HH(arc_pts(fx0 * .8, 17 * fs + fy0 * .5, 6.5, 4.5, 25, 155, 6)), gelap(skin, .34), 3.0 * s)
        # mulut
        self._mouth(c, st, ex, HH, s, ow, fs, fx0, fy0)
        # kumis jenggot
        if p.get("kumis"):
            uc = hair_c if p.get("rambut") != "botak" else (220, 220, 224)
            c.blob(HH([(-40, 28), (-18, 20), (0, 24), (18, 20), (40, 28), (20, 36), (0, 30), (-20, 36)]), uc, ow * .8, OUT)
        if p.get("jenggot"):
            c.blob(HH([(-60, 52), (-30, 82), (0, 100), (30, 82), (60, 52), (40, 70), (0, 76), (-40, 70)]), (224, 224, 228), ow * .8, OUT)
        # tetes keringat / air mata / urat marah
        if ex.get("sweat"):
            sx, sy = 72, -52
            c.poly(HH([(sx, sy - 24), (sx + 12, sy), (sx + 8, sy + 14), (sx - 8, sy + 14), (sx - 12, sy)]), BIRU_MUDA, ow * .7, OUT)
        if ex.get("tear"):
            for sg in (-1, 1):
                c.poly(HH([(sg * 40, 22), (sg * 40 + 8, 46), (sg * 40, 56), (sg * 40 - 8, 46)]), BIRU_MUDA, ow * .6, OUT)
        if ex.get("vein"):
            vx, vy = 58, -76
            for ang in (0, 90):
                a = math.radians(ang)
                for sg in (-1, 1):
                    pts = [(vx + sg * 4 * math.cos(a), vy + sg * 4 * math.sin(a)), (vx + sg * 13 * math.cos(a), vy + sg * 13 * math.sin(a))]
                c.curve(HH(arc_pts(vx - 7, vy - 7, 9, 9, 90, 0, 6)), MERAH, 4.4 * s)
                c.curve(HH(arc_pts(vx + 7, vy - 7, 9, 9, 180, 90, 6)), MERAH, 4.4 * s)
                c.curve(HH(arc_pts(vx - 7, vy + 7, 9, 9, 0, -90, 6)), MERAH, 4.4 * s)
                c.curve(HH(arc_pts(vx + 7, vy + 7, 9, 9, -90, -180, 6)), MERAH, 4.4 * s)
                break

    def _hair_front(self, c, H, HH, s, ow, r, hc, p):
        if r in (None, "botak"):
            return
        # Continuous crown foundation prevents gaps between individual locks.
        crown = _capt(11, 18)
        c.poly(HH(crown + [(0,-48)]), hc)
        self._hair_front0(c, H, HH, s, ow, r, hc, p)

    def _hair_front0(self, c, H, HH, s, ow, r, hc, p):
        if r == "dreams":      # berantakan, ujung runcing, jumbai di sisi
            outer = []
            n = 9
            for i in range(n * 2 + 1):
                a = math.radians(182 + 176 * i / (n * 2))
                k = 1.0 + (0.09 if i % 2 else 0.02)
                outer.append((math.cos(a) * 104 * k, math.sin(a) * 108 * k - 6))
            bang = [(92, 0), (86, -22), (66, -2), (52, -34), (32, -6), (12, -40), (-10, -4), (-32, -38), (-54, -2), (-74, -30), (-92, -4)]
            c.poly(HH(outer + bang), hc, ow * .8, OUT)
            for sg in (-1, 1):
                c.poly(HH([(sg * 86, -56), (sg * 124, -26), (sg * 94, -10)]), hc, ow * .8, OUT)
                c.poly(HH([(sg * 90, -12), (sg * 128, 18), (sg * 92, 26)]), hc, ow * .8, OUT)
            for (x0, y0, x1, y1) in ((-40, -94, -30, -60), (14, -98, 22, -62), (52, -90, 58, -62)):
                c.line(HH([(x0, y0), (x1, y1)]), gelap(hc, .16), 4 * s, False)
            return
        if r in ("nuy", "key"):   # poni lurus (blunt bangs) + helai samping; Key: tanpa helai panjang depan (kuncir di belakang)
            top = _capt()
            bangs = [(96, -4), (92, -44), (46, -48), (0, -46), (-46, -48), (-92, -44), (-96, -4)]
            c.poly(HH(top + bangs), hc, ow * .8, OUT)
            for gx in (-60, -30, 0, 30, 60):
                c.line(HH([(gx, -94), (gx * 1.05, -52)]), gelap(hc, .14), 3.0 * s, False)
            if r == "nuy":
                for sg in (-1, 1):
                    c.poly(HH([(sg * 96, -30), (sg * 112, 40), (sg * 118, 120), (sg * 96, 150), (sg * 80, 110), (sg * 80, -10)]), hc, ow * .8, OUT)
                    c.line(HH([(sg * 96, 10), (sg * 104, 120)]), gelap(hc, .12), 3.0 * s, False)
            else:
                for sg in (-1, 1):
                    c.poly(HH([(sg * 96, -30), (sg * 104, 30), (sg * 98, 70), (sg * 84, 40), (sg * 82, -10)]), hc, ow * .8, OUT)
                    c.poly(HH(_ellpts(sg * 100, -50, 9, 9, 10)), (60, 58, 68), ow * .6, OUT)      # ikat kuncir
            return
        if r == "mak":         # belah tengah, gelombang jatuh ke bahu kiri-layar, helai pendek di kanan
            for sg in (-1, 1):
                if sg > 0:
                    top = _capR()
                    pts = top + [(96, -4), (84, 10), (68, -14), (44, -38), (18, -58), (2, -74)]
                else:
                    top = _capL()
                    pts = top + [(-2, -74), (-18, -58), (-44, -38), (-68, -14), (-84, 10), (-96, -4)]
                c.poly(HH(pts), hc, ow * .8, OUT)
            c.line(HH([(0, -88), (0, -72)]), (70, 68, 78), 3.4 * s, False)
            for sg, ln, amp in ((-1, 280, 11), (1, 150, 7)):
                pts = [(sg * 98, -20)]
                for k in range(1, 9):
                    pts.append((sg * (106 + amp * math.sin(k * 1.25)) + sg * k * 1.2, -20 + k * ln / 8))
                pts.append((sg * 84, -20 + ln + 6))
                for k in range(8, 0, -1):
                    pts.append((sg * (78 + amp * .8 * math.sin(k * 1.25 + .7)), -20 + k * ln / 8))
                pts.append((sg * 78, 12))
                c.poly(HH(pts), hc, ow * .8, OUT)
                for gx in (84, 94):
                    c.curve(HH([(sg * gx, 6), (sg * (gx + 6), ln * .35), (sg * (gx - 3), ln * .62), (sg * (gx + 5), ln * .88)]), (70, 68, 78), 3.0 * s)
            return
        if r == "vivy":        # panjang bergelombang, belah tengah, helai panjang di depan bahu
            for sg in (-1, 1):
                if sg > 0:
                    top = _capR()
                    pts = top + [(96, -4), (84, 10), (68, -14), (44, -38), (18, -58), (2, -74)]
                else:
                    top = _capL()
                    pts = top + [(-2, -74), (-18, -58), (-44, -38), (-68, -14), (-84, 10), (-96, -4)]
                c.poly(HH(pts), hc, ow * .8, OUT)
            c.line(HH([(0, -88), (0, -72)]), gelap(hc, .34) if False else (70, 68, 78), 3.4 * s, False)

            def lock(sg, ln, amp):
                pts = [(sg * 98, -20)]
                for k in range(1, 9):
                    pts.append((sg * (106 + amp * math.sin(k * 1.25)) + sg * k * 1.2, -20 + k * ln / 8))
                pts.append((sg * 84, -20 + ln + 6))
                for k in range(8, 0, -1):
                    pts.append((sg * (78 + amp * .8 * math.sin(k * 1.25 + .7)), -20 + k * ln / 8))
                pts.append((sg * 78, 12))
                c.poly(HH(pts), hc, ow * .8, OUT)
                for gx in (84, 94):
                    c.curve(HH([(sg * gx, 6), (sg * (gx + 6), ln * .35), (sg * (gx - 3), ln * .62), (sg * (gx + 5), ln * .88)]), (70, 68, 78), 3.0 * s)
            lock(-1, 262, 10)
            lock(1, 214, 9)
            return
        if r == "vanesa":      # panjang, belah tengah, poni menyamping
            for sg in (-1, 1):
                top = arc_pts(0, 0, 94, 98, 270 + (0 if sg > 0 else -90), 360 + (0 if sg > 0 else -90) if sg > 0 else 270, 12)
                if sg > 0:
                    top = _capR()
                    pts = top + [(96, -4), (84, 10), (68, -14), (44, -38), (18, -58), (2, -74)]
                else:
                    top = _capL()
                    pts = top + [(-2, -74), (-18, -58), (-44, -38), (-68, -14), (-84, 10), (-96, -4)]
                c.poly(HH(pts), hc, ow * .8, OUT)
            c.line(HH([(0, -88), (0, -72)]), gelap(hc, .34), 3.4 * s, False)
            c.poly(HH([(-98, -20), (-112, 50), (-122, 130), (-100, 176), (-76, 126), (-76, 12)]), hc, ow * .8, OUT)
            c.poly(HH([(98, -20), (110, 46), (114, 110), (96, 150), (78, 108), (78, 12)]), hc, ow * .8, OUT)
            for gx in (-98, -92, 92):
                c.line(HH([(gx, 10), (gx * 1.12, 120)]), gelap(hc, .12), 3.2 * s, False)
            for (sx_, sy_, rr_, ang) in ((-70, -70, 17, -10), (-50, -52, 13, 14), (72, -66, 17, 8), (86, -48, 12, -12)):
                c.poly(HH(_star(sx_, sy_, rr_, ang)), (206, 210, 222), ow * .8, OUT)
            return
        if r == "jambul":
            outer, inner = [], []
            n = 8
            for i in range(n * 2 + 1):
                a = 196 + (344 - 196) * i / (n * 2)
                rr = HEAD_R + (36 if i % 2 else 10) + (10 if 5 <= i <= 11 and i % 2 else 0)
                outer.append((math.cos(math.radians(a)) * rr, math.sin(math.radians(a)) * rr))
            for i in range(14, -1, -1):
                a = 196 + (344 - 196) * i / 14
                rr = HEAD_R * (0.74 + 0.08 * math.sin(i * 1.7))
                inner.append((math.cos(math.radians(a)) * rr * 1.0, math.sin(math.radians(a)) * rr * 1.0 + 6))
            c.poly(HH(outer + inner), hc, ow * .8, OUT)
        elif r == "acak":      # rambut acak berponi, ujung runcing (avatar)
            outer = []
            n = 10
            for i in range(n * 2 + 1):
                a = 190 + (350 - 190) * i / (n * 2)
                rr = HEAD_R + (38 if i % 2 else 10)
                outer.append((math.cos(math.radians(a)) * rr, math.sin(math.radians(a)) * rr))
            bang = [(90 - 17.6 * k, -28 if k % 2 == 0 else -56) for k in range(11)]
            c.poly(HH(outer + bang), hc, ow * .8, OUT)
            for sg in (-1, 1):   # jumbai di sisi kepala
                c.poly(HH([(sg * 98, -40), (sg * 134, -18), (sg * 100, -6)]), hc, ow * .8, OUT)
                c.poly(HH([(sg * 96, -78), (sg * 136, -70), (sg * 104, -50)]), hc, ow * .8, OUT)
            c.line(HH([(-28, -92), (-20, -58)]), gelap(hc, .18), 4 * s, False)
            c.line(HH([(24, -94), (34, -60)]), gelap(hc, .18), 4 * s, False)
        elif r == "keriting":
            for i, a in enumerate(range(200, 345, 18)):
                rr = HEAD_R * 0.8
                c.ell(*H(math.cos(math.radians(a)) * rr, math.sin(math.radians(a)) * rr + 4), 26 * s, 26 * s, hc, ow * .8, OUT)
        elif r in ("rapi", "uban"):
            top = arc_pts(0, 0, HEAD_R + 10, HEAD_R + 10, 188, 352, 20)
            fringe = [(70, -50), (40, -62), (10, -48), (-18, -60), (-48, -46), (-72, -52)]
            c.poly(HH(top + fringe), hc, ow * .8, OUT)
        elif r == "bob":
            top = arc_pts(0, 0, HEAD_R + 10, HEAD_R + 10, 176, 364, 22)
            fr = [(88, 4), (80, -48), (40, -58), (0, -48), (-40, -58), (-80, -48), (-88, 4)]
            c.poly(HH(top + fr), hc, ow * .8, OUT)
        elif r == "kuncir":
            top = arc_pts(0, 0, HEAD_R + 10, HEAD_R + 10, 190, 350, 18)
            fr = [(74, -46), (44, -64), (14, -50), (-14, -66), (-48, -50), (-76, -50)]
            c.poly(HH(top + fr), hc, ow * .8, OUT)
            c.ell(*H(0, -HEAD_R - 22), 24 * s, 24 * s, hc, ow * .8, OUT)

    def _mouth(self, c, st, ex, HH, s, ow, fs, fx0, fy0):
        kind = ex.get("mouth", "open")
        talk = st.get("talk")
        viseme = st.get("viseme")
        op = ex.get("open", 0.6)
        if talk is not None:
            if kind in ("o", "yawn"):
                op = 0.5 + 0.5 * talk
            else:
                kind = "open"
                op = 0.12 + 0.88 * talk
        mx, my = fx0 * .6, 44 * fs + fy0 * .4
        k = ex.get("small", 1.0)

        def D(w, d):
            top = [(mx - w, my - 1), (mx - w * .5, my - 4), (mx + w * .5, my - 4), (mx + w, my - 1)]
            bot = arc_pts(mx, my - 1, w, d, 0, 180, 14)
            c.poly(HH(top + bot), (40, 24, 32) if self._rb() else MERAH_TUA, ow * .85, OUT)
            if d > 14 and not self._rb():
                c.poly(HH(_ellpts(mx, my + d * .62, w * .5, d * .32, 14)), LIDAH)
            return
        if viseme == "closed":
            c.line(HH([(mx - 16 * k, my), (mx, my + 2), (mx + 16 * k, my)]), OUT, max(1, 2.8 * s))
        elif viseme:
            width = {"round": 13, "wide": 27, "open": 23}[viseme]
            D(width * k, lerp(3, 30 if viseme != "wide" else 18, talk))
        elif kind == "open":
            D(23 * k, lerp(5, 30, op))
        elif kind == "grin":
            D(31, lerp(14, 38, op))
        elif kind == "smile":
            c.curve(HH(arc_pts(mx, my - 14, 25, 22, 28, 152, 10)), OUT, 4.8 * s)
        elif kind == "o":
            c.poly(HH(_ellpts(mx, my + 6, 12 + 4 * (op - 0.6), 15 + 6 * (op - 0.6), 16)), MERAH_TUA, ow * .85, OUT)
        elif kind == "yawn":
            c.poly(HH(_ellpts(mx, my + 8, 21, 28 * (0.7 + 0.3 * op), 18)), MERAH_TUA, ow * .85, OUT)
            c.poly(HH(_ellpts(mx, my + 20, 12, 8, 12)), LIDAH)
        elif kind == "frown":
            c.curve(HH(arc_pts(mx, my + 22, 22, 15, 205, 335, 10)), OUT, 4.8 * s)
        elif kind == "flat":
            c.line(HH([(mx - 15, my + 4), (mx + 15, my + 4)]), OUT, 4.8 * s)
        elif kind == "flat_miring":
            c.line(HH([(mx - 14, my + 8), (mx + 16, my)]), OUT, 4.8 * s)
        elif kind == "gigit":     # marah menggeram
            c.poly(HH([(mx - 26, my + 2), (mx + 26, my + 2), (mx + 22, my + 20), (mx - 22, my + 20)]), PUTIH, ow * .8, OUT)
            for xx in (-12, 0, 12):
                c.line(HH([(mx + xx, my + 2), (mx + xx, my + 20)]), OUT, 2.8 * s)
        elif kind == "wave":
            pts = [(mx - 22 + i * 4.4, my + 6 + 4.2 * math.sin(i * 1.6)) for i in range(11)]
            c.line(HH(pts), OUT, 4.4 * s)
        elif kind == "wave_o":
            c.poly(HH(_ellpts(mx, my + 8, 14, 12, 14)), MERAH_TUA, ow * .85, OUT)
        elif kind == "smirk":
            c.curve(HH([(mx - 20, my + 2), (mx + 4, my + 10), (mx + 24, my - 8)]), OUT, 4.8 * s)
        elif kind == "pout":
            c.curve(HH(arc_pts(mx, my + 14, 13, 8, 205, 335, 8)), OUT, 4.8 * s)


def pose_state(name, t=0.0):
    """Nama pose -> dict lengan/kaki/duduk/miring pada waktu t (animasi lambai dsb. ikut t)."""
    d = pose_def(name)
    L, R = list(d["L"]), list(d["R"])
    w = d.get("wave", "")
    if "R" in w:
        R[1] += 24 * math.sin(t * 9.0)
        R[0] += 4 * math.sin(t * 4.5)
    if "L" in w:
        L[1] += 24 * math.sin(t * 9.0 + 1.3)
    name = ALIAS_POSE.get(name, name)
    tilt, lean = d["tilt"], d["lean"]
    q = math.sin(t * 5)
    if name == "tepuk":
        for arm in (L,R):
            arm[0] += 18*q; arm[1] -= 35*q
    elif name in ("bicara_aktif", "menari", "sorak", "marah", "angkat_bahu"):
        L[0] += 22*q; R[0] -= 22*q
        L[1] += 18*math.cos(t*5); R[1] -= 18*math.cos(t*5)
        lean += 3*q; tilt += 3*q
    elif name in ("menulis", "duduk_nulis", "pegang_hp", "duduk_hp", "duduk_game"):
        R[1] += 9*math.sin(t*11); L[1] += 4*math.cos(t*9)
    elif name in ("tunjuk", "tunjuk_kiri", "tunjuk_atas", "ide", "garuk", "jempol"):
        arm = L if name in ("tunjuk_kiri", "garuk") else R
        arm[0] += 8*q; arm[1] += 6*q
    elif name == "mengangguk":
        tilt += 12*q
    elif name in ("diam", "santai"):
        L[0] += 3*q; R[0] -= 3*q
    return dict(arms={"L": tuple(L), "R": tuple(R)}, legs=d["legs"], sit=d["sit"], lean=lean, tilt=tilt,
                swing=d.get("swing", 1.0))


def blink_at(t, seed=0.0):
    """0..1 kedip: sekali tiap ±3.3 detik."""
    q = (t + seed * 1.7) % 3.3
    return 1.0 - abs(q - 3.22) / 0.08 if 3.14 < q < 3.30 else 0.0


def state(pose="diam", expr="senang", x=0, y=0, s=1.0, flip=1, t=0.0, **over):
    st = dict(x=x, y=y, s=s, flip=flip, expr=expr, look=(0.0, 0.0), blink=0.0, phase=0.0, amp=0.0)
    ps = pose_state(pose, t)
    st.update(ps)
    st.update(over)
    return st
