# -*- coding: utf-8 -*-
"""
adegan.py - satu adegan: aktor (tokoh + gerak), kamera virtual, benda, balon, teks, efek.

Waktu di dalam adegan selalu DETIK RELATIF terhadap awal adegan. Setiap item boleh memakai
  "t": 1.5                      -> detik tetap
  "kata": "jam tujuh"           -> saat frasa itu diucapkan di narasi adegan (+ "geser": -0.2 untuk maju/mundur)
"""
import math, re
from PIL import Image, ImageDraw, ImageFilter, ImageChops
from stik import *
import tokoh as TK
from animation_polish import MODE as POLISH_MODE, PolishedAnimation, progress as polished_progress
from animation import Animation, contact_times, facing_track, travel
from arm_rig import MODE as ARM_MODE, draw_debug as arm_debug
from interaction_polish import apply as apply_interactions, cabin_panel
from world_scale import REVISION_2, SCALE_MODES
from cinematic import CinematicCamera
from camera_geometry import Box, actor_box, project, project_box
from interactions import InteractionDirector
from navigation import path_lengths, path_position
import benda as BD
import wildlife
import dunia as DN
import living as LW
import crowd
import media as MD
import os

SS_DEFAULT = 2

# ---------------------------------------------------------------- ukuran bidikan (zoom, y pusat relatif tokoh berskala 1)
UKURAN = {
    "sangat_lebar": (0.56, -330),
    "lebar": (0.86, -300),
    "penuh": (1.25, -228),
    "sedang": (1.9, -330),
    "dekat": (3.0, -338),
    "sangat_dekat": (5.2, -352),
}
URUT_UKURAN = ["sangat_lebar", "lebar", "penuh", "sedang", "dekat", "sangat_dekat"]


def norm(s):
    return re.sub(r"[^\w\s]", "", s.lower().replace("-", " ")).split()


class ScreenCanvas(Canvas):
    """Kanvas ruang-layar (piksel, tanpa kamera) transparan untuk balon, teks, efek."""
    lembut = False

    def __init__(self, W, H, ss):
        super().__init__(W, H, ss, Cam(), 1.0)
        self.im = Image.new("RGBA", (W * ss, H * ss), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def _refresh(self):
        self.k = self.ss
        self.ox = self.oy = 0.0

    def set_depth(self, d):
        pass


# =================================================================== AKTOR
class Aktor:
    def __init__(self, sc, spec, cast):
        self.sc = sc
        director = getattr(sc, "director", None)
        self.navigation = director.navigation if director else None
        self.grounded = spec.get("pijak", True)
        self.id = spec.get("id") or spec.get("dasar") or "dreams"
        dasar = spec.get("dasar", self.id)
        base = cast.get(self.id, cast.get(dasar, dasar))
        if isinstance(base, str):
            base = {"dasar": base}
        base = dict(base)
        for k in ("kacamata", "hijab", "rambut", "kemeja", "dasi", "bawah", "bawah_warna", "skala_dasar", "seragam", "kulit", "lengan"):
            if k in spec:
                base[k] = spec[k]
        self.tk = TK.Tokoh(base)
        self.nametag = spec.get("nametag", cast.get("_nametag", False))
        if self.nametag is True:
            self.nametag = base.get("nama") or self.id
        self.s = float(spec.get("skala", 1.0))
        self.x0, self.y0 = float(spec.get("x", 0)), float(spec.get("y", 0))
        self.seed = (hash(self.id) % 97) / 10.0
        self.layer = spec.get("lapis", 0)
        state_keys = ("pose", "ekspresi", "hadap", "bawa", "ransel", "bicara", "lihat", "skala", "tali_ransel")
        project = getattr(getattr(sc,"film",None),"proj",{})
        mode = spec.get("animasi",getattr(sc,"s",{}).get("animasi",project.get("animasi")))
        quality = getattr(sc,"s",{}).get("interaction_quality",project.get("interaction_quality"))
        arm_mode = spec.get("arm_rig",getattr(sc,"s",{}).get("arm_rig",project.get("arm_rig")))
        self.arm_r2 = arm_mode == ARM_MODE or (arm_mode is None and quality == POLISH_MODE)
        if self.arm_r2:
            mode = POLISH_MODE
        self.polished = mode == POLISH_MODE
        use_v10 = mode in ("v10",POLISH_MODE)
        if use_v10:
            state_keys += ("kepala", "tangan", "jangkau", "baur")
        base_state = {k: spec[k] for k in state_keys if k in spec and k != "skala"}
        base_state.setdefault("pose", "diam")
        base_state.setdefault("ekspresi", "senang")
        base_state["t"] = 0.0
        self.keys = [base_state]
        self.moves = []
        self.icons = []
        self.t_in, self.t_out = None, None
        self.in_style, self.out_style = None, None
        pos = (self.x0, self.y0)
        acts = []
        for a in spec.get("aksi", []):
            acts.append((sc.when(a), a))
        # masuk / keluar
        mk = spec.get("masuk")
        if mk:
            t0 = sc.when(mk)
            dur = float(mk.get("dur", 0.9))
            gaya = mk.get("gaya", "jalan" if mk.get("dari", "kiri") in ("kiri", "kanan") else mk.get("dari"))
            dr = mk.get("dari", "kiri")
            self.t_in = t0
            self.in_style = (gaya, dr, dur)
            if dr in ("kiri", "kanan"):
                sx = self.x0 + (-1 if dr == "kiri" else 1) * float(mk.get("jarak", 1300))
                self.moves.append(dict(t0=t0, t1=t0 + dur, x0=sx, y0=self.y0, x1=self.x0, y1=self.y0, gaya=gaya if gaya in ("jalan", "lari", "geser") else "jalan"))
                self.keys.append(dict(t=t0, hadap="kanan" if dr == "kiri" else "kiri"))
                self.keys.append(dict(t=t0 + dur, hadap=mk.get("hadap_akhir", "depan")))
        xk = spec.get("keluar")
        if xk:
            t0 = sc.when(xk)
            dur = float(xk.get("dur", 1.0))
            dr = xk.get("ke", "kanan")
            self.t_out = t0 + (dur if dr in ("kiri", "kanan") else 0.3)
            self.out_style = (xk.get("gaya", "jalan"), dr, dur)
            acts.append((t0, dict(ke_x_rel=(1 if dr == "kanan" else -1) * float(xk.get("jarak", 1300)), durasi=dur, gaya=xk.get("gaya", "jalan"))))
        acts.sort(key=lambda z: z[0])
        cur = pos
        for t, a in acts:
            st = {k: a[k] for k in state_keys if k in a}
            if st:
                st["t"] = t
                self.keys.append(st)
            if "ke_x" in a or "ke_y" in a or "ke_x_rel" in a:
                # posisi awal gerak = posisi terakhir (hasil gerak sebelumnya)
                px, py = a.get("_origin", self._pos_end(cur))
                tx = a["ke_x"] if "ke_x" in a else (px + a["ke_x_rel"] if "ke_x_rel" in a else px)
                ty = a.get("ke_y", py)
                dur = float(a.get("durasi", max(0.4, abs(tx - px) / 300.0)))
                gaya = a.get("gaya", "jalan" if abs(tx - px) > 20 else "geser")
                move = dict(t0=t, t1=t + dur, x0=px, y0=py, x1=tx, y1=ty, gaya=gaya)
                if "_gravity" in a:
                    move["gravity"] = a["_gravity"]
                if "_rute" in a:
                    move["route"] = a["_rute"]
                    move["lengths"] = path_lengths(move["route"])
                self.moves.append(move)
                if abs(tx - px) > 30 and "hadap" not in a and gaya in ("jalan", "lari", "geser", "lompat"):
                    self.keys.append(dict(t=t, hadap="kanan" if tx > px else "kiri"))
                    if a.get("hadap_akhir"):
                        self.keys.append(dict(t=t + dur, hadap=a["hadap_akhir"]))
            if "efek" in a:
                self.icons.append(dict(t0=t, t1=t + float(a.get("efek_dur", 1.4)), jenis=a["efek"], dx=a.get("efek_x", None), dy=a.get("efek_y", None)))
        self.moves.sort(key=lambda m: m["t0"])
        self.keys.sort(key=lambda k: k["t"])
        if use_v10 and any(m["t1"] <= m["t0"] or (i and m["t0"] < self.moves[i - 1]["t1"] - 1e-9)
                          for i, m in enumerate(self.moves)):
            raise ValueError(f"{self.id}: gerakan V10 harus berdurasi positif dan tidak bertumpuk")
        if self.polished:
            self.animation = PolishedAnimation(base_state,self.keys,self.moves,self.id,base.get("dasar",dasar),
                                               self.s*self.tk.p["skala"])
        else:
            self.animation = Animation(base_state,self.keys,self.moves,self.id) if use_v10 else None
        self.views = facing_track(self.keys,base_state.get("hadap","depan")) if director or self.polished else None
        # bicara: daftar jendela waktu
        self.talk_win = []
        bc = spec.get("bicara")
        if bc is True:
            self.talk_win.append((0, 1e9))
        elif isinstance(bc, list):
            for w in bc:
                if isinstance(w, (list, tuple)):
                    self.talk_win.append((sc.when(w[0]), sc.when(w[1])))

    def _pos_end(self, cur):
        if self.moves:
            m = self.moves[-1]
            return (m["x1"], m["y1"])
        return cur

    # --- keadaan diskret pada waktu t
    def disc(self, t):
        d = {}
        last_pose_t = 0.0
        prev_pose = None
        pose_t = 0.0
        for k in self.keys:
            if k["t"] <= t + 1e-6:
                if "pose" in k and k["pose"] != d.get("pose"):
                    prev_pose = d.get("pose")
                    pose_t = k["t"]
                d.update({kk: vv for kk, vv in k.items() if kk != "t"})
        d["_pose_t"] = pose_t
        d["_prev_pose"] = prev_pose
        return d

    def pos(self, t):
        if getattr(self.sc, "v13", False) and self.sc.director:
            director = self.sc.director
            for name, start, end, offset, base in director.riders.get(self.id, ()):
                if start <= t < end:
                    x,y = director.position(name,t) or base
                    return x+offset[0],y+offset[1],None,0.,None
        x, y = self.x0, self.y0
        gaya, p, mv = None, 0.0, None
        for m in self.moves:
            if t >= m["t1"]:
                x, y = m["x1"], m["y1"]
            elif t > m["t0"] or (self.polished and t == m["t0"] and m["gaya"] in ("jalan","lari")):
                p = (t - m["t0"]) / (m["t1"] - m["t0"])
                e = e_io(p)
                if m["gaya"] in ("jalan", "lari"):
                    if self.polished:
                        e = polished_progress(m,p)
                    else:
                        e = travel(p) if self.animation else 0.65 * p + 0.35 * e
                if "route" in m:
                    x, y = path_position(m["route"], m["lengths"], e * m["lengths"][-1])
                else:
                    x, y = lerp(m["x0"], m["x1"], e), lerp(m["y0"], m["y1"], e)
                gaya, mv = m["gaya"], m
                break
            else:
                x, y = m["x0"], m["y0"]
                break
        return x, y, gaya, p, mv

    def visible(self, t):
        if self.t_in is not None and t < self.t_in - 1e-6:
            return False
        if self.t_out is not None and t > self.t_out + 1e-6:
            return False
        return True

    def talk_level(self, t):
        for a, b in self.talk_win:
            if a <= t <= b:
                return True
        d = self.disc(t)
        return bool(d.get("bicara")) is True and d.get("bicara") is True

    # --- state penuh untuk digambar
    def state(self, t, level=None):
        d = self.disc(t)
        x, y, gaya, p, mv = self.pos(t)
        if self.animation:
            hadap = d.get("hadap", "depan")
            scale = self.s * d.get("skala", 1.0)
            talk = clamp(level) if level is not None and self.talk_level(t) else None
            st = dict(x=x, y=y, s=scale, hadap=hadap, flip=-1 if hadap == "kiri" else 1,
                      talk=talk, squash=(1.0, 1.0), ransel=d.get("ransel"),
                      tali_ransel=d.get("tali_ransel", d.get("ransel")), bawa=d.get("bawa"))
            st["arm_r2"] = self.arm_r2
            self.animation.sample(st, t, mv, p, scale * self.tk.p["skala"])
            if self.polished:
                self._perform_dialogue(st,t,d.get("lihat") is not None)
            if mv and "gravity" in mv:
                elapsed = t - mv["t0"]
                duration = mv["t1"] - mv["t0"]
                st["hop"] = lerp(mv["y0"], mv["y1"], p) - y - .5 * mv["gravity"] * elapsed * (duration - elapsed)
            if getattr(self.sc,"scale_mode",None) in SCALE_MODES and st["sit"] > 0 and self.sc.director:
                for a,b,ground in self.sc.director.seat_floors.get(self.id, ()):
                    if a <= t < b:
                        actor_scale = scale * self.tk.p["skala"]
                        amount = 1. if self.sc.scale_mode == REVISION_2 else st["sit"]
                        offset = (ground - y) / actor_scale * amount
                        st["feet"] = [(fx,fy+offset) for fx,fy in st["feet"]]
                        break
            if getattr(self.sc, "director", None) and self.sc.director.polished_interactions:
                st["polished_interactions"] = True
                apply_interactions(self.sc.director,self,st,t)
            self._entrance(st, t)
            return st
        pose_name = d.get("pose", "diam")
        base = TK.pose_state(pose_name, t - d["_pose_t"])
        pt = d["_pose_t"]
        if d["_prev_pose"] and t - pt < 0.3:                  # campur pose lama -> baru
            q = e_io((t - pt) / 0.3)
            old = TK.pose_state(d["_prev_pose"], t)
            for side in "LR":
                a0, a1 = old["arms"][side], base["arms"][side]
                base["arms"][side] = (lerp(a0[0], a1[0], q), lerp(a0[1], a1[1], q), a1[2] if q > .5 else a0[2])
            for kk in ("sit", "lean", "tilt"):
                base[kk] = lerp(old[kk], base[kk], q)
        hadap = d.get("hadap", "depan")
        flip = -1 if hadap == "kiri" else 1
        look = (0.8 * (1 if hadap == "kanan" else -1 if hadap == "kiri" else 0), 0.0)
        if "lihat" in d and d["lihat"] is not None:
            look = tuple(d["lihat"])
        walking = gaya in ("jalan", "lari") and mv is not None
        hop = 0.0
        squash = (1.0, 1.0)
        phase, amp = 0.0, 0.0
        bob = 0.0
        if walking:
            sp = 2.3 if gaya == "lari" else 1.0
            dist = abs(mv["x1"] - mv["x0"]) * (0.65 * p + 0.35 * e_io(p))
            phase = dist / 78.0 * math.pi * (1.0 if gaya == "jalan" else 1.15)
            amp = 1.0 if gaya == "jalan" else 1.5
            base["legs"] = "walk"
            if pose_name in ("diam", "santai", "jalan", "lari"):
                sw = math.sin(phase) * (30 if gaya == "jalan" else 52)
                base["arms"]["L"] = (16 + sw, 10, "m") if gaya == "jalan" else (36 + sw, -78, "m")
                base["arms"]["R"] = (16 - sw, 10, "m") if gaya == "jalan" else (36 - sw, -78, "m")
            if gaya == "lari":
                base["lean"] = max(base["lean"], 9)
            bob = abs(math.sin(phase)) * (7 if gaya == "jalan" else 14)
            hop = -bob
        elif mv is not None and gaya == "lompat":
            hop = -4 * 70 * p * (1 - p)
            j = math.sin(math.pi*p)
            for side in "LR":
                a,e,h = base["arms"][side]
                base["arms"][side] = (a+85*j,e+25*j,h)
            base["lean"] += 5*j
            compress = .10 * math.sin(2*math.pi*p)**2 * (1-j)
            squash = (1+compress,1-compress)
        else:
            amp = 0.0
        # napas (hidup)
        life = math.sin(t * 2.1 + self.seed) * 2.6
        if not walking:
            hop += life * 0.4
        blink = TK.blink_at(t, self.seed)
        talk = None
        if level is not None and (self.talk_level(t)):
            talk = clamp(level)
        st = dict(x=x, y=y, s=self.s * d.get("skala", 1.0), flip=flip, expr=d.get("ekspresi", "senang"), look=look, blink=blink,
                  phase=phase, amp=amp, hop=hop, squash=squash, talk=talk,
                  ransel=d.get("ransel"), tali_ransel=d.get("ransel"), bawa=d.get("bawa"))
        st.update(base)
        st["hadap"] = hadap
        st["jump_pose"] = math.sin(math.pi * p) if mv is not None and gaya == "lompat" else 0.0
        if st.get("legs") != "walk":
            st["amp"] = 0.0
        if st["expr"] in ("tidur",) or pose_name == "tidur":
            st["blink"] = 0
        st["bob"] = bob
        self._entrance(st, t)
        return st

    def _entrance(self, st, t):
        # masuk: pop / jatuh
        if self.t_in is not None and self.in_style:
            gya, dr, dur = self.in_style
            q = t - self.t_in
            if gya == "pop" and 0 <= q < 0.6:
                k = e_back(q / 0.45, 2.4)
                if self.animation:
                    k = max(k, 1e-5)
                st["squash"] = (k, k)
            elif gya == "jatuh" and 0 <= q < dur + 0.35:
                h0 = 900
                if q < dur:
                    st["hop"] = -h0 * (1 - e_in(q / dur))
                else:
                    z = (q - dur) / 0.35
                    st["squash"] = (1 + 0.28 * math.sin(math.pi * z) * (1 - z), 1 - 0.28 * math.sin(math.pi * z) * (1 - z))
            elif gya == "lompat" and 0 <= q < dur:
                z = q / dur
                st["hop"] = -4 * 160 * z * (1 - z)

    # --- gambar
    def _perform_dialogue(self, state, t, eye_lock):
        from audio_timeline import RATE, samples
        clips = getattr(self.sc,"performance_clips",())
        if not clips:
            return
        now = samples(self.sc.start+t)
        active = [clip for clip in clips if clip["start"] <= now < clip["end"]]
        if not active:
            return
        cue = next((cue for cue in active if cue["speaker"]==self.id),active[0])
        speaking = cue["speaker"]==self.id
        speaker = getattr(self.sc,"by_id",{}).get(cue["speaker"])
        direction = dict(cue["direction"])
        if not speaking:
            if speaker is None or not speaker.visible(t):
                return
            distance = speaker.pos(t)[0]-state["x"]
            direction["look_x"] = clamp(distance/170,-.8,.8)
            if state["walking"]:
                return
        self.animation.perform(state,t,(cue["start"]/RATE-self.sc.start,cue["end"]/RATE-self.sc.start),
                               speaking,direction,eye_lock)

    def draw(self, c, t, level, grips=None):
        if not self.visible(t):
            return None
        st = self.state(t, level)
        if getattr(self.sc.film, "audio_v12", None) is not None:
            shape, opening = self.sc.film.actor_mouth(self.sc.idx, self.id, t)
            st.update(viseme=shape, talk=opening)
            expression = self.sc.film.actor_expression(self.sc.idx, self.id, t)
            if expression and not self.polished:
                st.update(expr=expression, face={expression:1.0})
        hands = self.draw_rig(c, t, st) if self.views else self.tk.draw(c, st)
        if grips is not None:
            grips[self.id] = hands
        if self.nametag:
            self._nametag(c, st)
        bawa = st.get("bawa")
        if bawa:
            self._bawa(c, st, hands, bawa, t)
        return st

    def draw_rig(self, c, t, st):
        weights = [(facing, weight) for facing, weight in self.views.sample(t).items() if weight > 1e-4]
        if len(weights) == 1 or st.get("polished"):
            facing,weight = max(weights,key=lambda row:row[1])
            if st.get("polished") and len(weights)>1:
                sx,sy = st["squash"]
                # Weight spread is continuous even if a third view is present.
                squeeze = .85+.15*max(0.,2*weight-1) if self.arm_r2 else .85+.15*abs(2*weight-1)
                st = dict(st,squash=(sx*squeeze,sy))
                if self.arm_r2:
                    total = sum(amount for _,amount in weights)
                    st["arm_views"] = [(view,amount/total) for view,amount in weights]
            hands = self.tk.draw(c,self.view_state(st,facing))
            for side, angle in st.get("held_angles", {}).items():
                hands[side]["object_angle"] = angle
            return hands
        background = c.im.copy()
        rendered, grip, total = None, {}, 0.
        for facing, weight in weights:
            c.im = background.copy()
            c.d = ImageDraw.Draw(c.im, "RGBA")
            hands = self.tk.draw(c, self.view_state(st, facing))
            for side, hand in hands.items():
                pos = grip.get(side, (0., 0.))
                grip[side] = tuple(a + b * weight for a, b in zip(pos, hand["pos"]))
            rendered = c.im if rendered is None else Image.blend(rendered, c.im, weight / (total + weight))
            total += weight
        c.im, c.d = rendered, ImageDraw.Draw(rendered, "RGBA")
        return {side: {"pos": tuple(v / total for v in pos)} for side, pos in grip.items()}

    def view_state(self, st, facing):
        flip = -1 if facing == "kiri" else 1
        feet = [(x * st["flip"] * flip, y) for x, y in st["feet"]]
        if st.get("world_feet") and not st["hop"] and not st["sit"]:
            scale = st["s"] * self.tk.p["skala"]
            sx,sy = st["squash"]
            feet = []
            for i,(x,y) in enumerate(st["world_feet"]):
                if self.grounded and self.navigation and self.navigation.stairs:
                    support = self.navigation.surface(x,y)
                    if support is not None and abs(support-y)<85:
                        y=support
                lateral = (2*i-1)*(33*(1+st["width"]) if facing=="depan" else 9*st["width"])
                feet.append(((x-st["x"])/(flip*scale*sx)-lateral,
                             (y-st["y"])/(scale*sy)+st["foot_lift"][i]))
            return dict(st,hadap=facing,flip=flip,feet=feet)
        if self.grounded and self.navigation and self.navigation.stairs and not st["hop"] and not st["sit"]:
            scale = st["s"] * self.tk.p["skala"]
            for i, (fx, fy) in enumerate(feet):
                foot_x = st["x"] + (fx + ((2*i - 1) * 33 if facing == "depan" else 10)) * flip * scale
                ground = self.navigation.surface(foot_x, st["y"])
                if ground is not None and abs(ground - st["y"]) <= 84:
                    feet[i] = (fx, (ground - st["y"]) / scale + st["foot_lift"][i])
        return dict(st, hadap=facing, flip=flip, feet=feet)

    def _nametag(self, c, st):
        """Label nama gaya game di atas kepala (kapsul gelap transparan, teks putih)."""
        s = st["s"] * self.tk.p["skala"]
        txt = str(self.nametag)
        size = 46 * max(0.8, s)
        tw, th = c.text_size(txt, size, "judul")
        w, h = tw + 36 * s, th + 18 * s
        cx = st["x"]
        cy = st["y"] - 478 * s + TK.SIT_DROP * st.get("sit", 0) * s + st.get("hop", 0)
        c.rect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, (24, 28, 40, 170), 0, OUT, r=h / 2)
        c.text(cx, cy + 1, txt, size, (255, 255, 255), "judul")
        c.set_depth(1.0)

    def _bawa(self, c, st, hands, bawa, t):
        s = st["s"] * self.tk.p["skala"]
        if isinstance(bawa, str):
            bawa = {"jenis": bawa}
        jenis = bawa["jenis"]
        side = bawa.get("tangan", "kanan")
        pose_hand = {"kanan": "R", "kiri": "L"}.get(side, "R")
        h = hands[pose_hand]
        hx, hy = h["pos"]
        px, py = hx, hy
        rot = bawa.get("rot", 0)
        if st.get("v10"):
            s *= bawa.get("skala", 1)
        offset = {"hp": -8, "stik": -6, "pensil": 0}.get(jenis, -16) * s
        if st.get("v10"):
            offset = bawa.get("dy", offset)
        if not st.get("reach", {}).get(pose_hand) and jenis in ("hp", "buku", "kertas", "laptop", "stik"):
            if jenis == "hp" and st["arms"]["R"][0] > 20 and st["arms"]["R"][1] < -100:
                # dua tangan memegang: taruh di tengah kedua tangan
                lx, ly = hands["L"]["pos"]
                px, py = (hx + lx) / 2, (hy + ly) / 2
        if st.get("v10"):
            wx, wy = px, py  # Both rigs return hand positions in world coordinates.
        else:
            wx, wy = (px - c.ox) / c.k, (py - c.oy) / c.k
        if jenis == "hp":
            rot = rot or (-8 if pose_hand == "R" else 8)
            BD.gambar(c, "hp", wx, wy + offset, s * .95, rot, t, layar=tuple(bawa.get("layar", (120, 182, 255))), play=bawa.get("play"))
        elif jenis == "stik":
            BD.gambar(c, "stik", wx, wy + offset, s * 1.05, rot, t)
        elif jenis == "pensil":
            BD.gambar(c, "pensil", wx, wy + offset, s * .8, rot or 36, t)
        else:
            BD.gambar(c, jenis, wx, wy + offset, s * (0.9 if jenis in ("buku", "kertas", "laptop") else 1.0), rot, t, **{k2: v for k2, v in bawa.items() if k2 in ("buka", "warna", "isi", "layar", "jam", "aset")})
        c.set_depth(1.0)

    def head_world(self, t):
        st = self.state(t)
        s = st["s"] * self.tk.p["skala"]
        dy = TK.SIT_DROP * st.get("sit", 0)
        hop = st.get("hop", 0)
        return (st["x"] + st.get("head_shift", 0) * s * st["flip"],
                st["y"] + (TK.HEAD_Y - 120 + dy + st.get("body_drop", 0)) * s + hop)


# =================================================================== ADEGAN
class Adegan:
    def __init__(self, spec, W, H, start, end, fps, film, idx=0):
        self.scale_mode = spec.get("world_scale", getattr(film, "proj", {}).get("world_scale"))
        if self.scale_mode in SCALE_MODES:
            from world_scale import map_props, scale_prop
            props = [scale_prop(prop,self.scale_mode) for prop in spec.get("benda", [])]
            if self.scale_mode == REVISION_2:
                map_name = spec.get("latar", DN.DEFAULT_SET)
                map_name = DN.ALIAS.get(map_name,map_name)
                if map_name=="rumah_depan" or spec.get("opsi",{}).get("living_world",True):
                    props.extend(map_props(map_name))
            spec = {**spec, "benda":props}
        self.s = spec
        self.W, self.H = W, H
        self.start, self.end = start, end
        self.dur = max(0.2, end - start)
        self.fps = fps
        self.film = film
        self.idx = idx
        self.performance_clips = [
            clip for clip in (getattr(film,"audio_v12",None) or {}).get("clips",[])
            if clip["scene"]==idx and clip["bus"]=="dialogue"
        ]
        self.u = H / 1080.0 if W >= H else W / 1080.0 * 1.25
        self.ss = film.ss
        self.opts = dict(spec.get("opsi", {}))
        if self.scale_mode in SCALE_MODES:
            self.opts["world_scale"] = self.scale_mode
        for k in ("waktu", "jam", "papan", "warna", "alarm", "papan_tulis", "selimut", "lampu_nyala", "meja_depan"):
            if k in spec:
                self.opts[k] = spec[k]
        self.words = film.words_rel(idx)
        self.warn = []
        self.setb, self.setf = DN.set_of(spec.get("latar", DN.DEFAULT_SET))
        self.world_name = DN.ALIAS.get(spec.get("latar", DN.DEFAULT_SET), spec.get("latar", DN.DEFAULT_SET))
        self.living = self.world_name in LW.MAPS and self.opts.get("living_world", True)
        self.director = None
        self.physics = None
        self.v13 = spec.get("physics_mode", getattr(film, "proj", {}).get("physics_mode")) == "v13"
        enabled = self.v13 or spec.get("interaksi") is not None or getattr(film, "proj", {}).get("interaksi") == "v10.1"
        if enabled and spec.get("sutradara") is not False:
            if self.v13:
                from director_v13 import ActionDirector
                self.director = ActionDirector(self, spec, getattr(film, "interactive_items", {}))
            else:
                self.director = InteractionDirector(self, spec, getattr(film, "interactive_items", {}))
        cast = self.director.actors.values() if self.director else spec.get("tokoh", [])
        self.actors = [Aktor(self, a, film.cast) for a in cast]
        self.by_id = {a.id: a for a in self.actors}
        self.props = [p for p in spec.get("benda", []) if not (self.director and p.get("kelola"))]
        if self.director:
            self.director.validate(self.by_id)
        if self.v13 and self.director:
            from director_v13 import PhysicsScene
            prior = getattr(film, "v13_state", {})
            self.physics = PhysicsScene(self, prior.get(self.world_name, {}))
        self.balon = spec.get("balon", []) + (self.director.dialogues if self.director else [])
        if getattr(film, "audio_v12", None) is not None:
            self.balon = []
            if film.proj.get("audio_v12", {}).get("subtitle", {}).get("bubble"):
                from audio_timeline import RATE, samples
                origin = samples(self.start)
                self.balon = [
                    {"t": (clip["start"] - origin) / RATE, "sampai": (clip["end"] - origin) / RATE,
                     "oleh": clip["speaker"], "teks": clip["text"]}
                    for clip in film.audio_v12["clips"] if clip["scene"] == idx and clip["bus"] == "dialogue"
                ]
        self.teks = spec.get("teks", [])
        self.efek = spec.get("efek", [])
        self.media = self._muat_media(spec.get("media", []))
        kam = spec.get("kamera", {})
        if self.physics and kam.get("physics_beats", True) and "shots" not in kam:
            kam = dict(kam)
            beats = list(kam.get("beats", []))
            last = -5.
            for action in self.director.actions:
                if action["action"] not in ("drive","obby","jump","open","handoff","high_five"):
                    continue
                time = action["start_sample"] / 48000
                if time < .8 or time-last < 3. or time > self.dur-.9:
                    continue
                target = action.get("target")
                if target in self.director.props or target in self.director.items:
                    targets, kind = [target], "object"
                else:
                    targets, kind = [action["actor"]], "action"
                beats.append(dict(start=time,kind=kind,targets=targets))
                last = time
            kam["beats"] = beats
        self.auto_follow = self.living and kam.get("auto_follow", not bool(kam.get("gerak")))
        self.follow_id = kam.get("follow_id", self.actors[0].id if self.actors else None)
        self._build_camera(kam)
        mode = kam.get("mode", getattr(film, "proj", {}).get("kamera"))
        # Comic cues are compiled before the comic camera reads their timestamps.
        self.cinematic = None
        self.comic = None
        config = spec.get("comic_fx",film.proj.get("comic_fx"))
        if config is not None and not isinstance(config,dict):
            raise ValueError("comic_fx must be an object")
        if config is not None and config.get("enabled",True):
            from comic_fx import ComicDirector
            self.comic = ComicDirector(self,config)
        try:
            if mode == "comic":
                from comic_camera import ComicCamera
                self.cinematic = ComicCamera(self,kam)
            elif mode == "v11":
                self.cinematic = CinematicCamera(self,kam)
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(f"adegan {idx + 1}, kamera {mode}: {error}") from error
        if self.cinematic:
            self.warn.extend(self.cinematic.flags)
        self.vign = None

    # ------------------------------------------------------------ media (screenshot / video user)
    def _muat_media(self, items):
        out = []
        for m in items:
            p = MD.resolve(self.film.dir, m.get("file"))
            if not p:
                self.warn.append(f"adegan {self.idx + 1}: media '{m.get('file')}' tidak ditemukan atau formatnya tidak didukung (dilewati)")
                continue
            try:
                out.append((m, MD.buka(p, self.W, self.fps, os.path.join(self.film.dir, "out", "media"))))
            except Exception as e:
                self.warn.append(f"adegan {self.idx + 1}: media '{m.get('file')}' gagal dibaca ({e}); dilewati")
        return out

    def _media_span(self, m, src):
        t0 = self.when(m)
        kec = float(m.get("kecepatan", 1.0)) or 1.0
        ss = float(m.get("mulai_klip", 0.0))
        dflt = t0 + (max(0.5, src.dur - ss) / kec if src.video else 3.0)
        t1 = self.when_end(m, "sampai", dflt)
        return t0, max(t1, t0 + 0.3), ss, kec

    def audio_klip(self):
        """Daftar suara dari video yang diberi "suara": true -> (detik_mulai_absolut, path, mulai_klip, durasi, gain)."""
        out = []
        for m, src in self.media:
            if m.get("suara") and src.video and src.audio:
                t0, t1, ss, kec = self._media_span(m, src)
                if abs(kec - 1.0) > 1e-6:
                    self.warn.append(f"adegan {self.idx + 1}: suara klip dilewati karena kecepatan != 1")
                    continue
                out.append((self.start + t0, src.path, ss, min(t1 - t0, max(0.1, src.dur - ss)), float(m.get("volume", 0.8))))
        return out

    def _media_draw(self, img, t):
        if not self.media:
            return img
        W, H = self.W, self.H
        land = W >= H
        out = None
        for m, src in self.media:
            t0, t1, ss, kec = self._media_span(m, src)
            if not (t0 - 1e-3 <= t <= t1 + 0.35):
                continue
            loc = max(0.0, t - t0)
            fr = src.frame(ss + loc * kec, bool(m.get("ulang", False)))
            alpha = 1.0 - e_in(prog(t, t1, t1 + 0.3))
            qin = clamp(loc / 0.45)
            masuk = m.get("masuk", "pop")
            zoom = 1.0 + (float(m.get("zoom", 1.0)) - 1.0) * clamp(loc / max(0.5, t1 - t0))
            if out is None:
                out = img.convert("RGBA")
            if m.get("gaya", "kartu") == "penuh":
                ly = Image.new("RGBA", (W, H), (0, 0, 0, 255))
                if m.get("pas", "muat") == "isi":
                    z = fr
                    if zoom > 1.001:
                        cw, ch = z.width / zoom, z.height / zoom
                        z = z.crop((int((z.width - cw) / 2), int((z.height - ch) / 2), int((z.width + cw) / 2), int((z.height + ch) / 2)))
                    ly = MD.cover(z, (W, H)).convert("RGBA")
                else:
                    bgim = MD.cover(fr, (W // 4, H // 4)).filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BILINEAR)
                    ly = bgim.point(lambda v: int(v * 0.5)).convert("RGBA")
                    fg = MD.contain(fr, (W, H))
                    if zoom > 1.001:
                        fg = fg.resize((int(fg.width * zoom), int(fg.height * zoom)), Image.BILINEAR)
                        fg = fg.crop(((fg.width - W) // 2 if fg.width > W else 0, (fg.height - H) // 2 if fg.height > H else 0,
                                      (fg.width + W) // 2 if fg.width > W else fg.width, (fg.height + H) // 2 if fg.height > H else fg.height))
                    ly.alpha_composite(fg.convert("RGBA"), ((W - fg.width) // 2, (H - fg.height) // 2))
                out.alpha_composite(MD.kali_alpha(ly, alpha * e_io(qin)))
                continue
            # kartu / inset
            lebar = float(m.get("lebar", 0.56 if land else 0.84))
            w = max(40, int(lebar * W))
            h = max(40, int(w * fr.height / fr.width))
            maxh = H * (0.66 if land else 0.5)
            if h > maxh:
                w, h = int(w * maxh / h), int(maxh)
            pos = m.get("posisi", "tengah")
            if isinstance(pos, (list, tuple)):
                fx, fy = float(pos[0]), float(pos[1])
            else:
                fx, fy = {"tengah": (0.5, 0.42), "kiri": (0.27, 0.42), "kanan": (0.73, 0.42), "atas": (0.5, 0.28),
                          "bawah": (0.5, 0.58), "kiri_atas": (0.27, 0.28), "kanan_atas": (0.73, 0.28)}.get(pos, (0.5, 0.42))
            cx, cy = fx * W, fy * H
            cy = min(cy, H * (0.78 if land else 0.74) - h / 2)       # jangan menutup subtitle
            cy = max(cy, H * 0.04 + h / 2)
            card = MD.kartu(fr, w, h, self.u, zoom=zoom)
            if masuk == "pop":
                sc = max(0.05, e_back(qin, 1.8))
            elif masuk == "fade":
                sc = 1.0
            else:                                                       # geser dari sisi terdekat
                sc = 1.0
                cx += (-1 if cx < W / 2 else 1) * (1 - e_out(qin)) * W * 0.5
            sc_end = 1.0 - 0.06 * e_in(prog(t, t1, t1 + 0.3))
            sc *= sc_end
            if abs(sc - 1.0) > 0.003:
                card = card.resize((max(2, int(card.width * sc)), max(2, int(card.height * sc))), Image.BILINEAR)
            ang = float(m.get("sudut", 0.0))
            if abs(ang) > 0.01:
                card = card.rotate(ang, resample=Image.BICUBIC, expand=True)
            a = alpha * (e_io(qin) if masuk in ("fade", "geser") else min(1.0, qin * 2.2))
            card = MD.kali_alpha(card, a)
            out.paste(card, (int(cx - card.width / 2), int(cy - card.height / 2)), card)
        return out.convert("RGB") if out is not None else img

    # ------------------------------------------------------------ waktu
    def cue(self, phrase, nth=0):
        """Detik (relatif adegan) saat frasa mulai diucapkan. Cocok per kata, abaikan tanda baca/huruf besar."""
        ws = norm(phrase)
        if not ws:
            return 0.0
        toks = []                      # (token, indeks kata)
        for i, w in enumerate(self.words):
            for tk in norm(w[0]):
                toks.append((tk, i))
        names = [t[0] for t in toks]
        hits = [i for i in range(len(names) - len(ws) + 1) if names[i:i + len(ws)] == ws]
        if not hits:                   # longgar: awalan 4 huruf (kata berimbuhan)
            hits = [i for i in range(len(names) - len(ws) + 1)
                    if all(names[i + j][:4] == ws[j][:4] for j in range(len(ws)))]
        if hits:
            i = hits[min(nth, len(hits) - 1)]
            return max(0.0, self.words[toks[i][1]][1] - self.start)
        self.warn.append(f"adegan {self.idx + 1}: frasa '{phrase}' tidak ditemukan di narasi (dipakai t=0)")
        return 0.0

    def when(self, a):
        if isinstance(a, (int, float)):
            return float(a)
        if isinstance(a, str):
            return self.cue(a[5:] if a.startswith("kata:") else a)
        if isinstance(a, dict):
            if "kata" in a:
                return self.cue(a["kata"], int(a.get("urutan", 0))) + float(a.get("geser", 0))
            return float(a.get("t", 0)) + float(a.get("geser", 0))
        return 0.0

    def when_end(self, a, key="sampai", default=None):
        if key + "_kata" in a:
            ws = norm(a[key + "_kata"])
            t = self.cue(a[key + "_kata"])
            return t + 0.35 * len(ws) + 0.25
        if key in a:
            v = a[key]
            return self.when(v) if not isinstance(v, (int, float)) else float(v)
        return default

    # ------------------------------------------------------------ kamera
    def _target(self, ke, t, base=None):
        """Spesifikasi target -> Cam. ke: {ukuran, fokus, x, y, z, r, blur, z_kali}"""
        base = base or Cam()
        if isinstance(ke, str):
            ke = {"ukuran": ke}
        p = base.copy()
        uk = ke.get("ukuran")
        fok = ke.get("fokus")
        ids = [fok] if isinstance(fok, str) else (fok or [])
        acts = [self.by_id[i] for i in ids if i in self.by_id]
        if acts:
            xs, ys = [], []
            zmin = 9
            for a in acts:
                st = a.state(t)
                xs.append(st["x"])
                ys.append(st["y"])
            if uk:
                z0, yo = UKURAN.get(uk, UKURAN["lebar"])
                a0 = acts[0]
                st0 = a0.state(t)
                sk = st0["s"] * a0.tk.p["skala"]
                sit_drop = TK.SIT_DROP * st0.get("sit", 0) if uk in ("sedang", "dekat", "sangat_dekat", "penuh") else 0
                p.y = float(np_mean(ys)) + (yo + sit_drop) * sk
                p.z = z0 / (sk if uk not in ("lebar", "sangat_lebar") else 1.0) if False else z0
                if len(acts) > 1:      # dua bidikan: muat semua
                    span = max(xs) - min(xs) + 520
                    p.z = min(z0, max(0.5, (self.W / self.u) * 0.9 / span))
                else:
                    p.z = z0
                # ruang pandang: geser sedikit ke arah hadap
                fl = 1 if a0.disc(t).get("hadap") == "kanan" else -1 if a0.disc(t).get("hadap") == "kiri" else 0
                p.x = float(np_mean(xs)) + fl * (0.05 * self.W / self.u / p.z)
            else:
                p.x = float(np_mean(xs))
        if uk and not acts:
            z0, yo = UKURAN.get(uk, UKURAN["lebar"])
            p.z = z0
            p.y = yo
        for k in ("x", "y", "z", "r", "blur"):
            if k in ke and not (k in ("x", "y") and False):
                if k in ("x", "y") and ke.get("relatif"):
                    setattr(p, k, getattr(p, k) + ke[k])
                else:
                    setattr(p, k, ke[k])
        if "dx" in ke:
            p.x += ke["dx"]
        if "dy" in ke:
            p.y += ke["dy"]
        if "z_kali" in ke:
            p.z *= ke["z_kali"]
        return p

    def _build_camera(self, kam):
        self.cam_segs = []
        self.follows = []
        self.punches = []
        self.shakes = []
        self.ayun = []
        self.idle = kam.get("hidup", True)
        self.creep = kam.get("dorong_pelan", 0.05)
        awal = kam.get("awal", "lebar" if self.actors else {"x": 0, "y": -300, "z": 1.0})
        if isinstance(awal, str):
            awal = {"ukuran": awal, "fokus": [a.id for a in self.actors[:1]]}
        elif "ukuran" in awal and "fokus" not in awal and self.actors:
            awal = dict(awal, fokus=[self.actors[0].id])
        self.cam0 = self._target(awal, 0.0)
        cur = self.cam0.copy()
        gerak = sorted(kam.get("gerak", []), key=lambda g: self.when(g))
        self.whips = []
        for g in gerak:
            j = g.get("jenis", "pindah")
            t0 = self.when(g)
            dur = float(g.get("dur", 1.5))
            ease = g.get("ease", "io")
            ke = dict(g.get("ke", {})) if isinstance(g.get("ke", {}), dict) else {"ukuran": g.get("ke")}
            for k in ("ukuran", "fokus", "x", "y", "z", "r", "blur", "dx", "dy", "z_kali"):
                if k in g and k not in ke:
                    ke[k] = g[k]
            tend = t0 + dur
            if j in ("pindah", "push", "pull", "mendekat", "menjauh", "pan", "tilt", "terbang", "whip", "zoom_cepat", "crane", "potong", "miring", "fokus", "reveal"):
                if j in ("push", "mendekat") and not any(k in ke for k in ("ukuran", "z", "z_kali")):
                    ke["z_kali"] = float(g.get("kali", 1.4))
                if j in ("pull", "menjauh") and not any(k in ke for k in ("ukuran", "z", "z_kali")):
                    ke["z_kali"] = 1.0 / float(g.get("kali", 1.4))
                if j in ("push", "mendekat", "pull", "menjauh", "pan", "tilt", "crane", "miring", "fokus", "zoom_cepat") and "fokus" not in ke and "ukuran" not in ke:
                    pass
                tgt = cur.copy()
                if j == "pan":
                    if "fokus" in ke or "x" in ke or "dx" in ke:
                        tp = self._target(dict(ke, ukuran=None) if "fokus" in ke else ke, tend, cur)
                        tgt.x = tp.x
                elif j == "tilt" or j == "crane":
                    tp = self._target(ke, tend, cur)
                    tgt.y = tp.y if ("y" in ke or "dy" in ke or "fokus" in ke) else cur.y
                elif j == "miring":
                    tgt.r = float(ke.get("r", g.get("r", 4)))
                elif j == "fokus":
                    tgt.blur = float(ke.get("blur", g.get("blur", 6)))
                elif j == "potong":
                    tgt = self._target(ke, t0, cur)
                    dur = 0.0
                    tend = t0
                else:
                    tgt = self._target(ke, tend, cur)
                if j == "whip":
                    dur = float(g.get("dur", 0.38))
                    tend = t0 + dur
                    ease = "io"
                    self.whips.append((t0, tend))
                if j == "zoom_cepat":
                    dur = float(g.get("dur", 0.25))
                    tend = t0 + dur
                    ease = "snap"
                dip = 0.0
                if j == "terbang":
                    dist = math.hypot((tgt.x - cur.x), (tgt.y - cur.y)) * cur.z
                    dip = float(g.get("dip", clamp(dist / 2600, 0.12, 0.5)))
                self.cam_segs.append(dict(t0=t0, t1=tend, p0=cur.copy(), p1=tgt.copy(), ease=ease, dip=dip, jenis=j))
                cur = tgt
            elif j == "ikut":
                fok = g.get("fokus") or (self.actors[0].id if self.actors else None)
                self.follows.append(dict(t0=t0, t1=float(self.when_end(g, "sampai", self.dur)), id=fok, dx=float(g.get("dx", g.get("ofset", 0))), lag=float(g.get("lag", 0.5)),
                                         z=g.get("z"), ukuran=g.get("ukuran")))
            elif j == "punch":
                self.punches.append((t0, float(g.get("kuat", 0.16)), float(g.get("dur", 0.45))))
            elif j == "goyang":
                self.shakes.append((t0, float(g.get("kuat", 14)), float(g.get("dur", 0.5))))
            elif j == "ayun":
                self.ayun.append((t0, float(g.get("sampai", self.dur)) if not isinstance(g.get("sampai"), str) else self.dur, float(g.get("kuat", 70)), float(g.get("periode", 6))))
            elif j == "diam":
                pass

    def cam_at(self, t):
        if self.cinematic:
            return self.cinematic.sample(t).camera
        # dasar
        c = self.cam0.copy()
        for sg in self.cam_segs:
            if t >= sg["t1"] - 1e-9:
                c = sg["p1"].copy()
            elif t >= sg["t0"]:
                q = EASE.get(sg["ease"], e_io)((t - sg["t0"]) / max(1e-6, sg["t1"] - sg["t0"]))
                a, b = sg["p0"], sg["p1"]
                lz = lerp(math.log(max(a.z, 1e-3)), math.log(max(b.z, 1e-3)), q) - sg["dip"] * math.sin(math.pi * q)
                c = Cam(lerp(a.x, b.x, q), lerp(a.y, b.y, q), math.exp(lz), lerp(a.r, b.r, q), lerp(a.blur, b.blur, q))
                break
            else:
                break
        # idle + dorong pelan
        if self.idle:
            c.x += 5 * math.sin(t * 0.37)
            c.y += 3 * math.sin(t * 0.51 + 1)
            c.z *= 1 + 0.004 * math.sin(t * 0.43)
        if self.creep:
            c.z *= 1 + self.creep * clamp(t / max(self.dur, 1.0))
        # ikut
        for f in self.follows:
            a = self.by_id.get(f["id"])
            if not a:
                continue
            w = e_io(prog(t, f["t0"] - 0.0, f["t0"] + 0.7)) * (1 - e_io(prog(t, f["t1"] - 0.5, f["t1"] + 0.3)))
            if w <= 0:
                continue
            n = 6
            xs = [a.pos(max(0, t - f["lag"] * i / n))[0] for i in range(n + 1)]
            tx = sum(xs) / len(xs) + f["dx"]
            hd = a.disc(t).get("hadap")
            tx += (1 if hd == "kanan" else -1 if hd == "kiri" else 0) * 130
            c.x = lerp(c.x, tx, w)
            if self.living:
                ys = [a.pos(max(0, t - f["lag"] * i / n))[1] for i in range(n + 1)]
                c.y = lerp(c.y, sum(ys)/len(ys) - 300, w)
            if f.get("z"):
                c.z = lerp(c.z, float(f["z"]), w)
        # punch
        for (t0, k, d) in self.punches:
            q = t - t0
            if 0 <= q < d:
                c.z *= 1 + k * (e_snap(q / 0.08) if q < 0.08 else (1 - e_io((q - 0.08) / (d - 0.08))))
        # ayun (orbit semu)
        for (t0, t1, amp, per) in self.ayun:
            if t0 <= t <= t1:
                w = e_io(prog(t, t0, t0 + 0.8)) * (1 - e_io(prog(t, t1 - 0.8, t1)))
                c.x += math.sin((t - t0) / per * 2 * math.pi) * amp * w
        # goyang
        sx = sy = 0.0
        for (t0, amp, d) in self.shakes:
            q = t - t0
            if 0 <= q < d:
                dec = (1 - q / d) ** 2
                sx += math.sin(q * 61.0) * amp * dec
                sy += math.cos(q * 53.0 + 1) * amp * 0.7 * dec
        c.shk_x, c.shk_y = sx / max(c.z * self.u, 0.01), sy / max(c.z * self.u, 0.01)
        if self.living:
            a = self.by_id.get(self.follow_id)
            if self.auto_follow and a:
                samples = [a.pos(max(0,t-i*.045)) for i in range(9)]
                c.x = sum(p[0] for p in samples)/len(samples)
                c.y = sum(p[1] for p in samples)/len(samples)-300
                c.z = self.cam0.z
            xmin,xmax,ymin,ymax = LW.BOUNDS[self.world_name]
            hw,hh = self.W/(2*self.u*c.z),self.H/(2*self.u*c.z)
            c.x = max(xmin+hw,min(xmax-hw,c.x)) if 2*hw<xmax-xmin else (xmin+xmax)/2
            c.y = max(ymin+hh,min(ymax-hh,c.y)) if 2*hh<ymax-ymin else (ymin+ymax)/2
        return c

    def whip_amount(self, t):
        for (a, b) in self.whips:
            if a - 0.02 <= t <= b + 0.02:
                return math.sin(math.pi * clamp((t - a) / (b - a))) ** 0.6
        return 0.0

    # ------------------------------------------------------------ render
    def render(self, t, absf=0):
        """Gambar frame pada waktu relatif t (boleh <0 atau >dur: ditahan)."""
        if self.cinematic:
            return self.cinematic.render(t, self._render_view)
        return self._render_view(max(0.0,t))

    def _render_view(self, tt, view=None):
        W, H = self.W, self.H
        cam = view.camera if view else self.cam_at(tt)
        c = Canvas(W, H, self.ss, cam, self.u)
        o = self.opts
        if self.living: LW.background(self.world_name,c,tt,o)
        else: self.setb(c, tt, o)
        if view and self.cinematic.atmosphere:
            fog = Image.new("RGB",c.im.size,self.cinematic.fog_color())
            c.im = Image.blend(c.im,fog,self.cinematic.atmosphere)
            c.d = ImageDraw.Draw(c.im,"RGBA")
        c.set_depth(1.0)
        if self.comic:
            self.comic.draw(c,tt,"background",omit=view.shot.foreground if view else None)
        if self.living:
            wildlife.ambient(c, self.world_name, tt, o)
            crowd.draw(c, self.world_name, tt, o, [a.pos(tt)[:2] for a in self.actors])
        # Separate authored foreground from regular scene props.
        blocked, near = self.cinematic.split_foreground(tt,cam) if view and self.cinematic.foreground else ([],[])
        for name in blocked:
            self._draw_prop(c,tt,self.cinematic.props[name])
        self._props(c, tt, "belakang")
        if self.scale_mode == REVISION_2 and self.director and self.director.polished_interactions:
            self._vehicle_open_doors(c,tt,exterior=True)
        if self.director:
            self.director.props_to_draw(c, tt, {}, "belakang")
        if cam.blur > 0.4:
            c.im = c.im.filter(ImageFilter.GaussianBlur(cam.blur * self.ss * 0.9))
            c.d = ImageDraw.Draw(c.im, "RGBA")
        if self.comic:
            self.comic.draw(c,tt,"behind",omit=view.shot.foreground if view else None)
        lv = self.film.level(self.start + tt)
        polished = self.director and self.director.polished_interactions
        def depth(actor):
            y = actor.pos(tt)[1]
            if polished:
                for span in self.director.seat_constraints.get(actor.id, ()):
                    if span.prepare <= tt < span.end:
                        y = span.floor
                        break
            return actor.layer, y
        order = sorted(self.actors, key=depth)
        states = {}
        debug_arms = self.s.get("arm_debug",self.film.proj.get("arm_debug",False))
        grips = {} if self.director or debug_arms else None
        furniture = []
        if polished:
            furniture = sorted(
                (p for p in self.props if p.get("lapis")=="interaksi"
                 and (not self.cinematic or p.get("id") not in self.cinematic.foreground)),
                key=lambda p: (p.get("depth_layer",0),p.get("y",0)))
        pending_props = iter(furniture)
        prop = next(pending_props,None)
        for a in order:
            while prop is not None and (prop.get("depth_layer",0),prop.get("y",0)) <= depth(a):
                self._draw_prop(c,tt,prop)
                prop = next(pending_props,None)
            if view and a.id == view.shot.foreground and view.shot.type in ("over_the_shoulder","point_of_view"):
                continue
            aperture = self._cabin_aperture(c,a,tt) if self.scale_mode in SCALE_MODES else None
            previous = c.im.copy() if aperture else None
            st = a.draw(c, tt, lv, grips)
            if polished and st:
                self.director.props_to_draw(c, tt, grips, "depan", owner=a.id)
            if previous is not None:
                mask = Image.new("L",c.im.size)
                ImageDraw.Draw(mask).polygon(aperture,fill=255)
                c.im = Image.composite(c.im,previous,mask)
                c.d = ImageDraw.Draw(c.im,"RGBA")
            if st:
                states[a.id] = st
                if not aperture and view and view.focus and cam.blur > .8 and view.focus.get(a.id,0.) < .999:
                    self._peripheral_softness(c,a,st,tt,view,min(1.25,cam.blur*.32)*(1-view.focus.get(a.id,0.)))
        while prop is not None:
            self._draw_prop(c,tt,prop)
            prop = next(pending_props,None)
        if self.scale_mode == REVISION_2:
            self._vehicle_open_doors(c,tt)
        self._props(c, tt, "depan")
        if self.director:
            self.director.props_to_draw(c, tt, grips, "depan")
        self._icons(c, tt, states)
        self.setf(c, tt, o)
        if view:
            c.set_depth(1.15)
            for name in near:
                self._draw_prop(c,tt,self.cinematic.props[name])
            c.set_depth(1.0)
            if view.shot.type == "over_the_shoulder" and view.shot.foreground:
                self._shoulder(c,tt,view)
        if self.comic:
            self.comic.draw(c,tt,"front",omit=view.shot.foreground if view else None)
        if debug_arms:
            for hands in grips.values():
                arm_debug(c,hands)
        img = c.finish()
        wa = self.whip_amount(tt)
        if wa > 0.02:
            img = motion_blur(img, int(wa * W * 0.05))
        img = self._media_draw(img, tt)
        # overlay layar
        ov = self._overlay(tt, cam, states, view)
        if ov is not None:
            img = img.convert("RGBA")
            img.alpha_composite(ov)
            img = img.convert("RGB")
        img = self._fx(img, tt)
        return img

    def _vehicle_open_doors(self, canvas, time, exterior=False):
        if not self.v13 or not self.director:
            return
        from world_scale import draw_open_door
        for spans in self.director.cabin_moves.values():
            for name,start,end,enter in spans:
                if not start <= time < end:
                    continue
                if self.director.polished_interactions:
                    a,b = self.director.cabin_crossings.get((start,end),(start,end))
                    outside = (enter and time < a) or (not enter and time >= b)
                    if exterior != outside:
                        continue
                prop = self.director.props[name]
                pos = self.prop_position(prop,time)
                if pos is None:
                    continue
                phase = prog(time,start,end)
                openness = self.director.cabin_door_amount(time,start,end) if self.director.polished_interactions else (
                    e_io(min(1., phase/.18, (1-phase)/.22)))
                transform = BD._T(pos[0],pos[1],pos[2],prop.get("rot",0))
                if self.director.polished_interactions:
                    if openness > .015:
                        points,handle = cabin_panel(prop["jenis"],openness)
                        paint = tuple(prop.get("warna",(90,137,157)))
                        canvas.poly([transform(*p) for p in points],gelap(paint,.24),3*pos[2],OUT)
                        x,y = handle
                        canvas.line([transform(x-13,y),transform(x+13,y)],(220,226,226),4*pos[2],False)
                else:
                    draw_open_door(prop["jenis"],canvas,transform,pos[2],openness,prop.get("warna"))

    def _cabin_aperture(self, canvas, actor, t):
        if not self.v13 or not self.director:
            return None
        occupants = [(name, a, b, 0.) for name,a,b,*_ in self.director.riders.get(actor.id, ()) if a <= t < b]
        for name,a,b,enter in self.director.cabin_moves.get(actor.id, ()):
            if a <= t < b:
                if self.director.polished_interactions:
                    crossing = self.director.cabin_crossings.get((a,b),(a,b))
                    if not crossing[0] <= t < crossing[1]:
                        continue
                    door = self.director.cabin_door_amount(t,a,b)
                else:
                    amount = e_io((t-a)/(b-a))
                    door = 1-amount if enter else amount
                # The transfer aperture takes precedence over the closed cabin.
                if self.director.polished_interactions:
                    occupants.insert(0,(name,a,b,door))
                else:
                    occupants.append((name,a,b,door))
        for name,_,_,door in occupants:
            prop = self.director.props[name]
            if not prop.get("scale_vehicle") or prop["jenis"] in ("sepeda","motor"):
                return None
            pos = self.prop_position(prop,t)
            if pos is None:
                return None
            from world_scale import H, vehicle_window
            transform = BD._T(pos[0],pos[1],pos[2],prop.get("rot",0))
            opening = []
            for i,(x,y) in enumerate(vehicle_window(prop["jenis"])):
                x += door * H * (-.62 if i<2 else .62)
                if i in (0,3):
                    # Keep the feet visible at the threshold until the door
                    # is almost closed and the actor has reached the seat.
                    y += min(1.,door / .30) * H * .88
                else:
                    y -= door * H * .39
                opening.append(canvas.P(*transform(x,y)))
            return opening
        return None

    def _peripheral_softness(self,c,actor,st,t,view,radius):
        # Keep the face, hair, and neckline sharp even for peripheral actors.
        box = actor_box(actor,st)
        face = actor_box(actor,st,"head")
        top = face.bottom+85*st["s"]
        if top >= box.bottom:
            return
        region = Box(box.left,top,box.right,box.bottom)
        for name, weight in view.focus.items():
            primary = self.by_id.get(name)
            if primary and weight > .01 and region.overlaps(actor_box(primary,self.cinematic.state(name,t))):
                return
        x0,y0 = c.P(box.left,top)
        x1,y1 = c.P(box.right,box.bottom)
        width,height = c.im.size
        rect = (max(0,int(x0)),max(0,int(y0)),min(width,int(x1)),min(height,int(y1)))
        if rect[2]>rect[0]+4 and rect[3]>rect[1]+4:
            crop = c.im.crop(rect).filter(ImageFilter.GaussianBlur(radius*self.ss))
            c.im.paste(crop,rect[:2])

    def _shoulder(self,c,t,view):
        a = self.by_id[view.shot.foreground]
        if not a.visible(t):
            return
        primary = next((n for n in view.shot.targets if n in self.by_id),None)
        st = a.state(t)
        reference = self.by_id[primary].pos(t)[0] if primary else c.cam.x
        side = -1 if st["x"] < reference else 1
        width,height = self.W/(self.u*c.cam.z),self.H/(self.u*c.cam.z)
        scale = st["s"]*1.58
        st = dict(st,x=c.cam.x+side*width*.48,y=c.cam.y+height*.37+245*scale,s=scale)
        # Leave the center and upper face area free using a side strip matte.
        original = c.im.copy()
        a.tk.draw(c,st)
        w,h = c.im.size
        amount = int(w * (.19 if self.H>self.W else .235))
        for box in self.cinematic.subjects(view.shot,t,crop="head").values():
            face = project_box(c.cam,self.W,self.H,self.u,box)
            clear = face.left if side<0 else self.W-face.right
            amount = max(0,min(amount,int((clear-22)*self.ss)))
        if amount <= 0:
            c.im,c.d = original,ImageDraw.Draw(original,"RGBA")
            return
        region = (0,int(h*.27),amount,h) if side<0 else (w-amount,int(h*.27),w,h)
        patch = c.im.crop(region)
        if c.cam.blur>.45:
            patch = patch.filter(ImageFilter.GaussianBlur(min(3.,c.cam.blur*.85)*self.ss))
        c.im = original
        c.im.paste(patch,region[:2])
        c.d = ImageDraw.Draw(c.im,"RGBA")

    # ------------------------------------------------------------ benda & ikon
    def prop_position(self,p,t):
        t0 = self.when(p)
        t1 = self.when_end(p, "sampai", 1e9)
        if t < t0 or t > t1 or (t == t1 and p.get("akhir_eksklusif")):
            return None
        if self.physics and (point := self.physics.position(p.get("id"), t)) is not None:
            return point[0],point[1],p.get("skala",1.0),t-t0
        if self.physics and (point := self.director.position(p.get("id"), t)) is not None:
            return point[0],point[1],p.get("skala",1.0),t-t0
        x, y = p.get("x", 0), p.get("y", 0)
        anch = p.get("ikut")
        if anch and anch in self.by_id:
            a = self.by_id[anch]
            hx, hy = a.head_world(t)
            x, y = hx + p.get("dx", 0), hy + p.get("dy", 0)
        q = 1.0 if p.get("tetap") else e_back((t - t0) / 0.35, 2.0)
        if "ke_x" in p or "ke_y" in p:
            u = max(0., min(1., (t-t0)/max(.001,float(p.get("durasi", 1)))))
            u = u*u*(3-2*u)
            x += (p.get("ke_x", x)-x)*u
            y += (p.get("ke_y", y)-y)*u
        s = p.get("skala", 1.0) * q
        if p.get("melayang"):
            y -= (t - t0) * float(p["melayang"])
        if p.get("goyang"):
            x += math.sin(t * 9) * float(p["goyang"])
        return x,y,s,t-t0

    def _draw_prop(self,c,t,p):
        pos = self.prop_position(p,t)
        if pos is not None:
            x,y,s,elapsed = pos
            style = {k:v for k,v in p.items() if k in ("jam","warna","isi","buka","layar","on","alarm","pita","bergerak","aset")}
            for field in ("stretch_x","scale_vehicle","environment_profile"):
                if field in p:
                    style[field] = p[field]
            angle = p.get("rot",0)
            if self.director and self.director.polished_interactions and p["jenis"]=="kursi":
                style["seat_profile"] = True
            if self.physics:
                name = p.get("id")
                if (point := self.physics.position(name,t)) is not None:
                    angle += point[2]
                if name in self.director.doors and (self.scale_mode in SCALE_MODES or p["jenis"].startswith("custom_")):
                    style["stretch_x"] = style.get("stretch_x",1) * (1 - .9 * self.director.openness(name,t))
                if name in self.director.motion:
                    style["bergerak"] = any(start <= t < end for start,end,_,_ in self.director.motion[name])
            BD.gambar(c,p["jenis"],x,y,s,angle,elapsed,**style)

    def _props(self, c, t, lapis):
        for p in self.props:
            layer = p.get("lapis","depan")
            if self.scale_mode in SCALE_MODES and self.v13 and self.director and p.get("scale_vehicle"):
                active = any(name==p.get("id") and a<=t<b for records in self.director.riders.values()
                             for name,a,b,*_ in records)
                transferring = any(name==p.get("id") and a<=t<b for rows in self.director.cabin_moves.values()
                                   for name,a,b,_ in rows)
                if active or transferring:
                    layer = "belakang"
            if layer == lapis and not (self.cinematic and p.get("id") in self.cinematic.foreground):
                self._draw_prop(c,t,p)

    def _icons(self, c, t, states):
        for a in self.actors:
            if a.id not in states:
                continue
            st = states[a.id]
            s = st["s"] * a.tk.p["skala"]
            for ic in a.icons:
                if not (ic["t0"] <= t <= ic["t1"]):
                    continue
                q = t - ic["t0"]
                k = e_back(q / 0.3, 2.2) * (1 - e_in(prog(t, ic["t1"] - 0.25, ic["t1"])))
                dx = ic["dx"] if ic["dx"] is not None else 118 * s
                dy = ic["dy"] if ic["dy"] is not None else -(470 + 36 + (62 if a.nametag else 0)) * s + TK.SIT_DROP * st.get("sit", 0) * s
                if ic["jenis"] in ("hati", "not", "musik"):
                    dy -= q * 40
                if ic["jenis"] in ("keringat",):
                    dy, dx = -330 * s, 96 * s
                if ic["jenis"] in ("zzz",):
                    dx, dy = 110 * s, -400 * s + TK.SIT_DROP * st.get("sit", 0) * s
                if ic["jenis"] == "bintang":
                    for i in range(3):
                        ang = q * 5 + i * 2.1
                        BD.gambar(c, "bintang", st["x"] + math.cos(ang) * 110 * s, st["y"] - 480 * s + math.sin(ang) * 26 * s + TK.SIT_DROP * st.get("sit", 0) * s, 0.45 * s * k, 0, t)
                    continue
                BD.gambar(c, ic["jenis"], st["x"] + dx * st["flip"] * (1 if st["flip"] > 0 else -1) * (1 if True else 1), st["y"] + dy + st.get("hop", 0), 0.9 * s * k, math.sin(q * 6) * 6, q)

    # ------------------------------------------------------------ overlay layar
    def _screen_pt(self, cam, x, y):
        k = self.u * cam.z
        return (self.W / 2 + (x - cam.x) * k, self.H / 2 + (y - cam.y) * k)

    def _overlay(self, t, cam, states, view=None):
        S = ScreenCanvas(self.W, self.H, self.ss)
        any_ = False
        # balon bicara
        for b in self.balon:
            t0 = self.when(b)
            t1 = self.when_end(b, "sampai", t0 + 2.5)
            if not (t0 <= t <= t1 + 0.2):
                continue
            a = self.by_id.get(b.get("oleh"))
            q = e_back((t - t0) / 0.3, 2.0) * (1 - e_in(prog(t, t1, t1 + 0.2)))
            if a is None:
                continue
            hx, hy = a.head_world(t)
            if view:
                sx,sy = project(cam,self.W,self.H,self.u,hx,hy)
                # When a reaction is held after the speaker is framed out,
                # keep its line readable without a floating tail in the middle.
                sx = clamp(sx,self.W*.13,self.W*.87)
                sy = clamp(sy,self.H*.20,self.H*.79)
            else:
                sx, sy = self._screen_pt(cam, hx, hy)
            self._balon(S, b, sx, sy, q, t - t0, a)
            any_ = True
        for tk in self.teks:
            t0 = self.when(tk)
            t1 = self.when_end(tk, "sampai", t0 + 2.2)
            if t0 <= t <= t1 + 0.3:
                self._teks(S, tk, t - t0, t1 - t0)
                any_ = True
        return S.finish() if any_ else None

    def _balon(self, S, b, sx, sy, q, tt, a):
        gaya = b.get("gaya", "bicara")
        fs = float(b.get("ukuran", 40))
        teks = b["teks"]
        f = font("teks", fs * S.k)
        maxw = float(b.get("lebar", 560))
        words = teks.split()
        lines, cur = [], ""
        for w in words:
            tst = (cur + " " + w).strip()
            if f.getlength(tst) / S.k > maxw and cur:
                lines.append(cur)
                cur = w
            else:
                cur = tst
        lines.append(cur)
        tw = max(f.getlength(l) for l in lines) / S.k
        pad = 30
        bw, bh = tw + pad * 2, len(lines) * fs * 1.22 + pad * 1.6
        sd = b.get("sisi", "auto")
        if sd == "auto":
            sd = "kanan" if sx < self.W / 2 else "kiri"
        cx = sx + (bw / 2 * 0.55 if sd == "kanan" else -bw / 2 * 0.55)
        cy = sy - bh / 2 - 46
        cx = clamp(cx, bw / 2 + 40, self.W - bw / 2 - 40)
        cy = clamp(cy, bh / 2 + 40, self.H - bh / 2 - 220)
        if q <= 0.01:
            return
        sc = q
        w2, h2 = bw / 2 * sc, bh / 2 * sc
        fill = PUTIH
        if gaya == "teriak":
            n = 14
            pts = []
            for i in range(n * 2):
                ang = math.pi * 2 * i / (n * 2)
                r = 1.0 if i % 2 == 0 else 0.78
                pts.append((cx + math.cos(ang) * (w2 * 1.12) * r, cy + math.sin(ang) * (h2 * 1.28) * r))
            S.poly(pts, (255, 240, 150), 5, OUT)
        elif gaya == "pikir":
            S.ell(cx, cy, w2, h2, fill, 5, OUT)
            for i, (dx, dy, r) in enumerate(((0.0, 1.0, 13), (-0.14, 1.28, 9), (-0.26, 1.5, 6))):
                S.ell(sx - 30 * (1 if sd == "kanan" else -1) * 0 + (cx - sx) * (0.0) + (sx + (cx - sx) * (0.28 - 0.1 * i)), cy + h2 + 26 + i * 24, r * sc, r * sc, fill, 4, OUT)
        else:
            S.rect(cx - w2, cy - h2, cx + w2, cy + h2, fill, 5, OUT, r=min(h2, 40 * sc))
            tx = clamp(sx + (18 if sd == "kanan" else -18), cx - w2 + 40, cx + w2 - 40)
            S.poly([(tx - 18 * sc, cy + h2 - 3), (tx + 18 * sc, cy + h2 - 3), (sx + (6 if sd == "kanan" else -6), min(sy - 20, cy + h2 + 52))], fill, 0)
            S.line([(tx - 18 * sc, cy + h2 + 1), (sx + (6 if sd == "kanan" else -6), min(sy - 20, cy + h2 + 52)), (tx + 18 * sc, cy + h2 + 1)], OUT, 5)
            S.line([(tx - 16 * sc, cy + h2 - 2), (tx + 16 * sc, cy + h2 - 2)], fill, 7, False)
        if sc > 0.6:
            col = tuple(b["warna"]) if isinstance(b.get("warna"), list) else (OUT if not b.get("warna") else TK.warna(b["warna"], OUT))
            y0 = cy - (len(lines) - 1) * fs * 1.22 / 2
            nchar = int(len(teks) * clamp(tt / max(0.4, 0.045 * len(teks)))) if b.get("ketik", True) else len(teks)
            used = 0
            for i, l in enumerate(lines):
                part = l[:max(0, nchar - used)]
                used += len(l) + 1
                if part:
                    S.text(cx, y0 + i * fs * 1.22, l if nchar >= used - 1 else part, fs * sc, col, "teks", "mm" if nchar >= used - 1 else "lm") if False else S.text(cx, y0 + i * fs * 1.22, l, fs * sc, col, "teks", "mm") if nchar >= used - 1 else self._ketik(S, cx, y0 + i * fs * 1.22, l, part, fs * sc, col)

    def _ketik(self, S, cx, y, full, part, size, col):
        f = font("teks", size * S.k)
        wfull = f.getlength(full) / S.k
        S.text(cx - wfull / 2, y, part, size, col, "teks", "lm")

    def _teks(self, S, tk, tt, dur):
        gaya = tk.get("gaya", "judul")
        isi = tk["isi"]
        pos = tk.get("posisi", "atas")
        W, H = self.W, self.H
        if isinstance(pos, (list, tuple)):
            px, py = pos[0] * W, pos[1] * H
        else:
            px, py = {"atas": (W / 2, H * 0.14), "tengah": (W / 2, H * 0.45), "bawah": (W / 2, H * 0.68), "kiri_atas": (W * 0.2, H * 0.09), "kanan_atas": (W * 0.8, H * 0.09)}.get(pos, (W / 2, H * 0.14))
        q = e_back(tt / 0.35, 2.0) * (1 - e_in(prog(tt, dur, dur + 0.3)))
        if q <= 0.01:
            return
        size = float(tk.get("ukuran", 62 if gaya in ("judul", "pil") else (40 if gaya == "kapsul" else 150)))
        col = TK.warna(tk.get("warna"), BIRU) if tk.get("warna") else (BIRU if gaya == "judul" else PUTIH)
        if gaya in ("judul", "pil", "kapsul"):
            f = font("judul", size * S.k)
            tw = f.getlength(isi) / S.k
            padx, pady = size * .8, size * .5
            w2, h2 = (tw / 2 + padx) * q, (size * .62 + pady * .5) * q
            if gaya == "kapsul":
                S.rect(px - w2, py - h2, px + w2, py + h2, PUTIH, 5, OUT, r=h2)
                S.text(px, py + 2, isi, size * q, OUT, "judul")
            else:
                S.rect(px - w2 + 5, py - h2 + 7, px + w2 + 5, py + h2 + 7, (0, 0, 0, 40), 0, r=h2)
                S.rect(px - w2, py - h2, px + w2, py + h2, col, 0, r=h2)
                S.text(px, py + 2, isi, size * q, PUTIH, "judul")
        elif gaya == "seru":
            tx = font("seru", size * S.k)
            bb = tx.getbbox(isi)
            wpx, hpx = int((bb[2] - bb[0]) + 60 * S.k), int((bb[3] - bb[1]) + 60 * S.k)
            lay = Image.new("RGBA", (wpx, hpx), (0, 0, 0, 0))
            dd = ImageDraw.Draw(lay)
            wob = 1 + 0.05 * math.sin(tt * 24)
            dd.text((wpx / 2, hpx / 2), isi, font=tx, fill=col if tk.get("warna") else (255, 206, 60), anchor="mm", stroke_width=int(12 * S.k), stroke_fill=OUT)
            ang = float(tk.get("sudut", -7))
            lay = lay.rotate(ang, resample=Image.BICUBIC, expand=True)
            k = q * wob
            lay = lay.resize((max(2, int(lay.width * k)), max(2, int(lay.height * k))), Image.BILINEAR)
            S.im.alpha_composite(lay, (int(px * S.k - lay.width / 2), int(py * S.k - lay.height / 2)))
        else:   # kata_besar: teks putih bergaris di tengah
            S.text(px, py, isi, size * q, col if tk.get("warna") else PUTIH, "judul", stroke=10, stroke_fill=OUT)

    # ------------------------------------------------------------ efek layar penuh
    def _fx(self, img, t):
        W, H = self.W, self.H
        for e in self.efek:
            j = e.get("jenis")
            t0 = self.when(e)
            t1 = self.when_end(e, "sampai", t0 + float(e.get("dur", 0.5)))
            if j == "flash" and t0 <= t <= t0 + float(e.get("dur", 0.35)):
                a = int(255 * (1 - (t - t0) / float(e.get("dur", 0.35))) * float(e.get("kuat", 0.9)))
                img = Image.alpha_composite(img.convert("RGBA"), Image.new("RGBA", img.size, (255, 255, 255, a))).convert("RGB")
            elif j == "gelap" and t0 <= t <= t1:
                a = int(float(e.get("kuat", 0.45)) * 255 * e_io(prog(t, t0, t0 + 0.4)) * (1 - e_io(prog(t, t1 - 0.4, t1))))
                img = Image.alpha_composite(img.convert("RGBA"), Image.new("RGBA", img.size, (10, 12, 40, a))).convert("RGB")
            elif j == "vinyet" and t0 <= t <= t1:
                img = vignette(img, float(e.get("kuat", 0.55)) * e_io(prog(t, t0, t0 + 0.5)))
            elif j == "garis_kecepatan" and t0 <= t <= t1:
                img = speed_lines(img, t - t0, float(e.get("kuat", 1.0)))
            elif j in ("hujan", "salju", "konfeti") and t0 <= t <= t1:
                img = particles(img, j, t, self.idx)
            elif j == "bar" and t0 <= t <= t1:
                q = e_io(prog(t, t0, t0 + 0.5)) * (1 - e_io(prog(t, t1 - 0.5, t1)))
                bh = int(H * 0.09 * q)
                d = ImageDraw.Draw(img)
                d.rectangle([0, 0, W, bh], fill=(0, 0, 0))
                d.rectangle([0, H - bh, W, H], fill=(0, 0, 0))
            elif j == "zoom_warna" and t0 <= t <= t1:
                pass
        return img

    # ------------------------------------------------------------ audio events
    def foot_contacts(self):
        for actor in self.actors:
            for move in actor.moves:
                if actor.animation and move["gaya"] in ("jalan", "lari"):
                    scale = actor.s * actor.tk.p["skala"] * actor.disc(move["t0"]).get("skala", 1)
                    for contact in contact_times(move, scale):
                        yield self.start + contact, actor.id

    def events(self):
        ev = []
        for a in self.actors:
            if a.t_in is not None and a.in_style:
                g = a.in_style[0]
                ev.append((self.start + a.t_in, "pop" if g == "pop" else ("boing" if g in ("jatuh", "lompat") else "step_a"), 0.8))
            for m in (() if self.physics else a.moves):
                if a.animation and m["gaya"] in ("jalan", "lari"):
                    scale = a.s * a.tk.p["skala"] * a.disc(m["t0"]).get("skala", 1)
                    ev.extend((self.start + tt, "langkah", 0.5) for tt in contact_times(m, scale))
                elif m["gaya"] in ("jalan", "lari"):
                    dist = abs(m["x1"] - m["x0"])
                    n = int(dist / 78.0 * (1.0 if m["gaya"] == "jalan" else 1.15))
                    for i in range(1, n + 1):
                        ph = i * math.pi
                        # waktu saat jarak tempuh = i*78*... (invers kasar easing)
                        frac = (i * 78.0 / (1.0 if m["gaya"] == "jalan" else 1.15)) / max(dist, 1)
                        tt = m["t0"] + (m["t1"] - m["t0"]) * clamp(frac)
                        if tt < m["t1"] and i % 1 == 0:
                            ev.append((self.start + tt, "langkah", 0.5))
                if m["gaya"] == "lompat":
                    ev.append((self.start + m["t0"], "boing", 0.8))
                    if a.animation:
                        ev.append((self.start + m["t1"], "thud", 0.48))
            for ic in a.icons:
                kind = {"tanda_seru": "ding", "seru": "ding", "tanya": "tanya", "hati": "sparkle", "bohlam": "sparkle", "kilau": "sparkle", "bintang": "sparkle", "zzz": "zzz", "keringat": "pop"}.get(ic["jenis"], "pop")
                ev.append((self.start + ic["t0"], kind, 0.8))
        for sg in self.cam_segs:
            if sg["jenis"] == "whip":
                ev.append((self.start + sg["t0"], "whoosh", 1.0))
            elif sg["jenis"] in ("terbang", "zoom_cepat") or (sg["t1"] - sg["t0"] > 0.2 and sg["p1"].z / max(sg["p0"].z, 1e-3) > 1.5):
                ev.append((self.start + sg["t0"], "whoosh_lembut", 0.7))
        for (t0, k, d) in self.punches:
            ev.append((self.start + t0, "thud", 0.8))
        for (t0, amp, d) in self.shakes:
            ev.append((self.start + t0, "thud", 1.0))
        for b in self.balon:
            ev.append((self.start + self.when(b), "pop", 0.5))
        for tk in self.teks:
            g = tk.get("gaya", "judul")
            ev.append((self.start + self.when(tk), "seru" if g == "seru" else "tik", 0.7))
        for p in self.props:
            if p["jenis"] in ("weker",) and p.get("alarm"):
                ev.append((self.start + self.when(p), "alarm", 1.0))
            else:
                ev.append((self.start + self.when(p), "pop", 0.6))
        for m, src in self.media:
            ev.append((self.start + self.when(m), "pop", 0.6))
        for e in self.efek:
            if e.get("jenis") == "flash":
                ev.append((self.start + self.when(e), "kilat", 0.8))
        if self.opts.get("alarm"):
            ev.append((self.start + 0.2, "alarm", 1.0))
        for x in self.s.get("sfx", []):
            ev.append((self.start + self.when(x), x["jenis"], float(x.get("gain", 1.0))))
        return ev


# =================================================================== util gambar
def np_mean(v):
    return sum(v) / len(v)


def motion_blur(img, r):
    """Blur gerak horizontal (kotak selebar 2r+1) lewat jumlah kumulatif: cepat dan mulus."""
    import numpy as np
    r = int(r)
    if r < 2:
        return img
    x = np.asarray(img, dtype=np.float32)
    pad = np.pad(x, ((0, 0), (r + 1, r), (0, 0)), mode="edge")
    cs = np.cumsum(pad, axis=1)
    out = (cs[:, 2 * r + 1:, :] - cs[:, :-(2 * r + 1), :]) / (2 * r + 1)
    return Image.fromarray(np.clip(out[:, :x.shape[1]], 0, 255).astype("uint8"))


_VIG = {}


def vignette(img, k):
    key = (img.size,)
    if key not in _VIG:
        w, h = img.size
        small = Image.new("L", (64, 36))
        px = small.load()
        for y in range(36):
            for x in range(64):
                dx, dy = (x - 31.5) / 31.5, (y - 17.5) / 17.5
                px[x, y] = int(255 * clamp((math.hypot(dx, dy) - 0.55) / 0.95) ** 1.6)
        _VIG[key] = small.resize((w, h), Image.BILINEAR)
    mask = _VIG[key].point(lambda v: int(v * clamp(k)))
    dark = Image.new("RGB", img.size, (14, 14, 28))
    return Image.composite(dark, img, mask)


def speed_lines(img, t, k):
    w, h = img.size
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cx, cy = w / 2, h / 2
    n = 46
    for i in range(n):
        a = (i / n) * 2 * math.pi + (math.floor(t * 18) * 0.37)
        r0 = (0.34 + 0.12 * ((i * 7) % 5) / 5) * h
        r1 = 1.4 * h
        wd = 0.012 + 0.01 * ((i * 3) % 4) / 4
        p0 = (cx + math.cos(a - wd) * r0, cy + math.sin(a - wd) * r0)
        p1 = (cx + math.cos(a + wd) * r0, cy + math.sin(a + wd) * r0)
        p2 = (cx + math.cos(a) * r1, cy + math.sin(a) * r1)
        d.polygon([p0, p1, p2], fill=(24, 24, 34, int(210 * k)))
    return Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")


def particles(img, kind, t, seed):
    w, h = img.size
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    n = {"hujan": 90, "salju": 70, "konfeti": 80}[kind]
    for i in range(n):
        r1 = ((i * 2654435761 + seed * 977) % 10007) / 10007
        r2 = ((i * 40503 + seed * 131) % 9973) / 9973
        sp = 0.5 + r2
        if kind == "hujan":
            x = (r1 * w * 1.2 + t * 120) % (w * 1.2) - w * 0.1
            y = ((r2 + t * (1.6 + sp)) % 1.0) * h
            d.line([(x, y), (x - 14, y + 44)], fill=(120, 170, 230, 200), width=3)
        elif kind == "salju":
            x = (r1 * w + math.sin(t * 1.3 + i) * 30) % w
            y = ((r2 + t * 0.12 * sp) % 1.0) * h
            rr = 4 + (i % 4) * 2
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(255, 255, 255, 235))
        else:
            x = (r1 * w + math.sin(t * 2 + i) * 40) % w
            y = ((r2 + t * 0.25 * sp) % 1.0) * h
            col = [PINK, KUNING, BIRU_MUDA, HIJAU_MUDA, ORANYE, UNGU][i % 6]
            d.rectangle([x - 8, y - 5, x + 8, y + 5], fill=col + (240,))
    return Image.alpha_composite(img.convert("RGBA"), lay).convert("RGB")
