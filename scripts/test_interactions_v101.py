"""Integration and geometry regressions for the V10.1 director."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import ImageChops

from film import Film
from navigation import Navigation, Obstacle, path_lengths, path_position
from stik import Cam, Canvas

ROOT = Path(__file__).resolve().parents[1]


def project(folder, scenes, registered=True):
    data = {"ukuran": [640, 360], "fps": 30, "adegan": scenes}
    if registered:
        data["interaksi"] = "v10.1"
    Path(folder, "proyek.json").write_text(json.dumps(data), encoding="utf-8")
    return Film(folder, ss=1)


def cue(t, actor, action, **fields):
    return dict(t=t, tokoh=actor, aksi=action, **fields)


def stage(*actors, **fields):
    return dict(latar="polos", tokoh=actors, durasi=6, transisi="potong", **fields)


class NavigationTests(unittest.TestCase):
    def test_swept_collision_and_safe_route(self):
        bounds = Obstacle("peti", -48, -24, 48, 24)
        self.assertTrue(bounds.blocks((-200, 0), (200, 0)))
        self.assertFalse(bounds.blocks((-200, 30), (200, 30)))
        self.assertTrue(bounds.blocks((-48, -24), (-48, -24)))
        nav = Navigation("polos", False, [dict(jenis="kardus")], {})
        path = nav.path((-200, 0), (200, 0), 52)
        self.assertGreater(max(y for _, y in path), 50)
        self.assertTrue(all(not bounds.expand(52).blocks(a, b) for a, b in zip(path, path[1:])))
        length = path_lengths(path)
        for point, offset in zip(path, length):
            self.assertEqual(path_position(path, length, offset), point)
        narrow = Navigation("polos", False, [dict(jenis="kardus")], {"jalur_y": [0, 22]})
        with self.assertRaisesRegex(ValueError, "tertutup"):
            narrow.path((-200, 0), (200, 0), 52)

    def test_obby_surfaces_and_ascending_and_descending(self):
        nav = Navigation("obby", True, [], {})
        self.assertEqual([nav.surface(x) for x in (0, 400, 555, 865)], [0, -70, -140, -280])
        start, end = nav.point("awal"), nav.point("akhir")
        path = nav.path(start, end, 16)
        self.assertEqual(nav.path(end, start, 16), path[::-1])
        self.assertEqual([p[1] for p in path], sorted((p[1] for p in path), reverse=True))
        with self.assertRaisesRegex(ValueError, "terputus"):
            nav.path(start, nav.point(1650), 16)


class InteractionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.demo = Film(ROOT / "templates/showcase-v10.1", ss=1, ukuran=(640, 360))

    def test_showcase_frames_and_automatic_ground(self):
        film = self.demo
        self.assertEqual((len(film.scenes), film.fps, film.N), (7, 30, 1545))
        self.assertFalse(film.warnings)
        for scene in film.scenes:
            frame = film.frame(round(film.fps*(scene.start+3.15)))
            self.assertEqual(frame.size, (640, 360))
        sk = film.scenes[3]
        key = sk.by_id["key"]
        end = key.state(5.8)
        self.assertEqual((end["x"], end["y"]), (865, -280))
        for t in (1.4, 2.2, 3.5, 4.78, 5.7):
            state = key.state(t)
            view = key.view_state(state, "kanan")
            s = state["s"] * key.tk.p["skala"]
            for i, (x, y) in enumerate(view["feet"]):
                ground = sk.director.navigation.surface(state["x"] + (x+10)*s, state["y"])
                if ground is not None and abs(ground-state["y"]) <= 84:
                    self.assertAlmostEqual(state["y"] + (y-state["foot_lift"][i])*s, ground)

    def test_seat_alignment_and_walk_while_talking(self):
        vanesa = self.demo.scenes[2].by_id["vanesa"]
        seated, standing = vanesa.state(3), vanesa.state(6.7)
        self.assertEqual((seated["x"], seated["y"], seated["sit"], seated["hadap"]),
                         (-200, -19, 1, "depan"))
        self.assertEqual(standing["sit"], 0)
        nuy = self.demo.scenes[4].by_id["nuy"]
        self.assertGreater(nuy.state(3, .6)["x"], nuy.state(2)["x"])
        self.assertEqual(nuy.state(3, .6)["talk"], .6)
        self.assertIsNone(nuy.state(5.3, .6)["talk"])

    def test_pickup_handoff_and_cross_scene_ownership(self):
        store = self.demo.scenes[1].director
        drink = store.items["minum"]
        pickup, exchange = drink.times[1:]
        self.assertIsNone(drink.at(pickup - .001).owner)
        self.assertEqual(drink.at(pickup).owner, "dreams")
        self.assertEqual(drink.at(exchange - .001).owner, "dreams")
        self.assertEqual(drink.at(exchange).owner, "saka")
        self.assertEqual(drink.at(-1).point, (-130, -179.1))
        self.assertEqual(self.demo.scenes[4].director.items["minum"].at(0).owner, "saka")
        mak = self.demo.scenes[5].director.items
        self.assertEqual((mak["kado_mak"].at(7).hand, mak["buku_mak"].at(7).hand), ("kiri", "kanan"))
        # A render request out of order must leave ownership and frames unchanged.
        film = self.demo
        f = round((exchange+7.5)*30)
        first = film.frame(f)
        film.frame(5)
        self.assertIsNone(ImageChops.difference(first, film.frame(f)).getbbox())

    def test_direction_blend_continuous_at_turn(self):
        vi = self.demo.scenes[6].by_id["vi"]
        t = 4.25
        self.assertEqual(vi.views.sample(t).get("kanan"), 1)
        self.assertAlmostEqual(vi.views.sample(t+.17)["depan"], 1)
        self.assertGreater(vi.views.sample(t+.10)["depan"], 0)
        self.assertGreater(vi.views.sample(t+.25)["kiri"], 0)
        self.assertEqual(vi.views.sample(t+.4), {"kiri": 1})
        c = Canvas(320, 180, 1, Cam(430, -230, .4), 1)
        hands = vi.draw_rig(c, t+.17, vi.state(t+.17))
        self.assertEqual(set(hands), {"L", "R"})

    def test_manual_override_and_actor_continuity(self):
        with TemporaryDirectory() as folder:
            first = stage(dict(id="key", x=-100, y=13),
                          interaksi=[cue(.3, "key", "jalan", ke=[200, 30], jalur=[[-25, 65], [25, 65]],
                                         durasi=1.4, hadap_akhir="depan")])
            second = stage(dict(id="key", mulai_di="lanjut"))
            film = project(folder, [first, second])
            before, after = [s.by_id["key"] for s in film.scenes]
            self.assertEqual(before.moves[0]["route"][1:-1], [(-25, 65), (25, 65)])
            self.assertEqual(before.pos(4)[:2], after.pos(0)[:2])
            self.assertEqual(after.state(0)["hadap"], "depan")

    def test_rejects_collision_reuse_and_unreachable_contact(self):
        with TemporaryDirectory() as folder:
            collision = stage(dict(id="key", x=-150), dict(id="vi", x=150),
                              interaksi=[cue(.1, "key", "jalan", ke=[150, 0], jalur=[], durasi=1),
                                         cue(.1, "vi", "jalan", ke=[-150, 0], jalur=[], durasi=1)])
            with self.assertRaisesRegex(ValueError, "bertabrakan"):
                project(folder, [collision])
            object_prop = dict(id="kado", jenis="kado", x=-55, kelola=True)
            inaccessible = stage(dict(id="key"), benda=[dict(object_prop, y=-700)],
                                 interaksi=[cue(.25, "key", "ambil", benda="kado")])
            with self.assertRaisesRegex(ValueError, "tidak bisa menjangkau"):
                project(folder, [inaccessible])
            repeated = stage(dict(id="key"), benda=[object_prop],
                             interaksi=[cue(.1, "key", "ambil", benda="kado"),
                                        cue(3, "key", "ambil", benda="kado")])
            with self.assertRaisesRegex(ValueError, "tidak tersedia"):
                project(folder, [repeated])

    def test_put_down_then_pick_up_in_next_scene(self):
        with TemporaryDirectory() as folder:
            a = dict(id="saka", x=-100)
            item = dict(id="gelas", jenis="gelas", pemilik="saka", kelola=True)
            first = stage(a, benda=[item], interaksi=[cue(.25, "saka", "taruh", benda="gelas", ke="tengah")])
            second = stage(a, interaksi=[cue(.4, "saka", "ambil", benda="gelas")])
            scenes = project(folder, [first, second]).scenes
            self.assertIsNone(scenes[0].director.items["gelas"].at(4).owner)
            self.assertEqual(scenes[1].director.items["gelas"].at(0).point, (0, -34))
            self.assertEqual(scenes[1].director.items["gelas"].at(5).owner, "saka")

    def test_old_projects_and_explicit_scene_opt_out(self):
        with TemporaryDirectory() as folder:
            legacy = stage(dict(id="saka", x=50))
            film = project(folder, [legacy], registered=False)
            self.assertIsNone(film.scenes[0].director)
            self.assertEqual(film.scenes[0].by_id["saka"].pos(0)[:2], (50, 0))
            self.assertIsNone(project(folder, [dict(legacy, sutradara=False)]).scenes[0].director)


if __name__ == "__main__":
    unittest.main()
