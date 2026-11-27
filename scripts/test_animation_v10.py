"""V10 motion, renderer, asset and regression checks. Run with unittest."""
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from PIL import ImageChops

from adegan import Aktor
from animation import blink, contact_times, foot_step, gait_stride, travel
from film import Film
from stik import Cam, Canvas
from tokoh import PRESET, Tokoh

ROOT = Path(__file__).resolve().parents[1]
CAST = [name for name in PRESET if name not in ("vi", "matcha")]


def actor(**spec):
    scene = SimpleNamespace(when=lambda k: k.get("t", 0) if isinstance(k, dict) else k,
                            film=SimpleNamespace(proj={"animasi": "v10"}))
    return Aktor(scene, dict(id="dreams", **spec), {})


def canvas():
    return Canvas(640, 480, 1, Cam(3, -230, .88), 1)


class AnimationTests(unittest.TestCase):
    def test_blend_survives_interruption(self):
        a = actor(aksi=[
            dict(t=1, pose="duduk", kepala=[12, 18], baur=.6),
            dict(t=1.2, pose="diam", kepala=[-8, -14], baur=.45),
        ])
        old, new = a.state(1.2 - 1e-6), a.state(1.2)
        for key in ("sit", "tilt", "head_shift"):
            self.assertAlmostEqual(old[key], new[key], places=4)
        self.assertGreater(new["sit"], 0)
        self.assertEqual(a.state(1.8)["sit"], 0)
        self.assertEqual(a.state(1.8)["tilt"], -14)

    def test_locomotion_and_independent_layers(self):
        common = dict(hadap="kanan", aksi=[dict(t=0, ke_x=390, durasi=3, gaya="jalan")])
        plain = actor(**common)
        layered = actor(hadap="kanan", bicara=[[.5, 2]], aksi=common["aksi"] + [
            dict(t=.6, tangan={"kanan": "lambai"}, kepala=[8, -12], ekspresi="mikir"),
        ])
        a, b = plain.state(1.2, .76), layered.state(1.2, .76)
        self.assertEqual(a["feet"], b["feet"])
        self.assertEqual(a["arms"]["L"], b["arms"]["L"])
        self.assertNotEqual(a["arms"]["R"], b["arms"]["R"])
        self.assertEqual((b["head_shift"], b["tilt"], b["expr"], b["talk"]), (8, -12, "mikir", .76))
        self.assertIsNone(layered.state(2.5, .76)["talk"])
        self.assertEqual(layered.state(3)["feet"], [(0, 0), (0, 0)])
        for pose in (layered.state(3 - 1e-6), layered.state(3)):
            self.assertAlmostEqual(pose["x"], 390, places=5)
            self.assertAlmostEqual(pose["lean"], 0, places=5)

    def test_foot_plant_and_step_cues(self):
        for style in ("jalan", "lari"):
            stride = gait_stride(style)
            for side, origin in enumerate((.0, .5)):
                a, b = (foot_step((origin + p) * stride, stride, side, 30) for p in (.08, .37))
                self.assertTrue(a[2] and b[2])
                self.assertEqual(a[1], 0)
                self.assertAlmostEqual(a[0] - b[0], stride * .29)
                self.assertLess(foot_step((origin + .75) * stride, stride, side, 30)[1], 0)
            move = dict(gaya=style, t0=1, t1=4, x0=250, x1=-430)
            contact = list(contact_times(move, 1.15))
            self.assertGreater(len(contact), 3)
            for i, tick in enumerate(contact, 1):
                distance = travel((tick - 1) / 3) * 680 / 1.15
                self.assertAlmostEqual(distance, i * stride / 2, places=3)

    def test_jump_landing_and_blink(self):
        a = actor(aksi=[dict(t=1, ke_x=150, ke_y=-70, durasi=.8, gaya="lompat")])
        mid, before, contact, impact, rest = [a.state(t) for t in (1.4, 1.799999, 1.8, 1.94, 2.1)]
        self.assertLess(mid["hop"], -90)
        self.assertEqual(contact["y"], -70)
        self.assertAlmostEqual(before["hop"], contact["hop"])
        self.assertGreater(impact["body_drop"], rest["body_drop"] + 20)
        self.assertEqual(impact["feet"], [(0, 0), (0, 0)])
        values = [blink(frame / 120, 12) for frame in range(1200)]
        self.assertGreater(max(values), .95)
        self.assertEqual(min(values), 0)
        self.assertEqual(values, [blink(frame / 120, 12) for frame in range(1200)])

    def test_reach_and_prop_in_both_rigs(self):
        for facing, target in (("kanan", [105, -220]), ("kiri", [-105, -220]), ("depan", [150, -215])):
            a = actor(hadap=facing, aksi=[dict(t=.5, jangkau={"kanan": target}),
                                         dict(t=1.05, bawa="kado")])
            st = a.state(1.05)
            grip = a.tk.draw(canvas(), st)["R"]["pos"]
            self.assertLess(math.dist(grip, target), .01, (facing, grip, target))
            empty, held = canvas(), canvas()
            a.tk.draw(empty, st)
            a.draw(held, 1.05, None)
            self.assertIsNotNone(ImageChops.difference(empty.finish().convert("RGB"),
                                                      held.finish().convert("RGB")).getbbox())

    def test_all_presets_render_with_v10(self):
        self.assertEqual(len(CAST), 16)
        for name in CAST:
            for facing in ("depan", "kiri", "kanan"):
                a = actor(hadap=facing, aksi=[dict(t=0, ke_x=345, gaya="lari", durasi=1,
                                                   hadap=facing, tangan={"kanan": "lambai"}),
                                              dict(t=1, pose="duduk", ekspresi="mikir")])
                a.tk = Tokoh(name)
                run, sit = canvas(), canvas()
                a.draw(run, .51, .4)
                a.draw(sit, 1.5, .4)
                self.assertIsNotNone(ImageChops.difference(run.finish().convert("RGB"),
                                                          sit.finish().convert("RGB")).getbbox())

    def test_showcase_and_legacy_opt_out(self):
        demo = ROOT / "templates/showcase-v10"
        film = Film(demo, ss=1)
        self.assertEqual((len(film.scenes), film.fps, film.N), (7, 30, 945))
        self.assertFalse(film.warnings)
        for scene in film.scenes:
            frame = film.frame(round(film.fps * (scene.start + 2.4)))
            self.assertEqual(frame.size, (960, 900))
        cs = film.scenes[5]
        before, after = ([a.state(t) for a in cs.actors] for t in (2.49, 2.5))
        self.assertEqual([bool(s["bawa"]) for s in before], [True, False])
        self.assertEqual([bool(s["bawa"]) for s in after], [False, True])
        with TemporaryDirectory() as folder:
            project = json.loads((demo / "proyek.json").read_text())
            del project["animasi"]
            (Path(folder) / "proyek.json").write_text(json.dumps(project))
            self.assertFalse(Film(folder, ss=1).scenes[0].actors[0].state(1).get("v10"))

    def test_profile_entrance_and_negative_cues(self):
        a = actor(hadap="kanan", masuk={"t": .5, "dari": "pop"},
                  aksi=[dict(t=-.2, kepala=[7, 8]), dict(t=.4, jangkau={"kanan": [35, -220]})])
        self.assertGreater(a.state(0)["head_shift"], 0)
        a.draw(canvas(), .5, None)
        a.draw(canvas(), .8, None)

    def test_overlapping_moves_rejected(self):
        with self.assertRaisesRegex(ValueError, "tidak bertumpuk"):
            actor(aksi=[dict(t=0, durasi=2, ke_x=100), dict(t=1, ke_x=200)])


if __name__ == "__main__":
    unittest.main()
