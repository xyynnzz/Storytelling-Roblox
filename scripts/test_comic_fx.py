from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase

from comic_fx import CATALOG, ComicDirector, collides, paint
from film import Film
from mix_v12 import cues_for
from stik import Cam, Canvas


class ComicTests(TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

    def film(self, config, width=640, height=360):
        root = Path(self.temp.name)
        project = {
            "ukuran":[width,height], "tokoh":{"saka":"saka","vi":"vi"},
            "adegan":[{"latar":"cafe_game","durasi":4,"genre":"comedy",
                       "comic_fx":config,"tokoh":[{"id":"saka","x":-180,"y":100,"hadap":"kanan",
                           "aksi":[{"t":.2,"ke_x":430,"durasi":1.45,"gaya":"lari"},
                                   {"t":2.05,"ekspresi":"bingung"}]},
                           {"id":"vi","x":-420,"y":100}],
                       "dialogue":[{"id":"joke","speaker":"saka","start":2.5,
                                    "text":"Bisa aja.","emotion":"sarcastic","duration":.45}],
                       "kamera":{"awal":{"x":0,"y":-170,"z":.86},"auto_follow":False,"hidup":False}}],
            "animasi":"v13.1","physics_mode":"v13"}
        (root/"proyek.json").write_text(json.dumps(project))
        return Film(root,ss=1)

    def test_each_catalog_entry_animates_deterministically(self):
        for kind,group in CATALOG.items():
            with self.subTest(kind=kind):
                kwargs = dict(id=kind,type=kind,group=group,curve="smooth",entrance="pop",
                              exit="fade",intensity=1,opacity=1,text="TAP!" if group in ("text","bubble") else "")
                frames = []
                for phase in (.24,.43,.24):
                    canvas = Canvas(384,240,1,Cam(0,0,1),1)
                    paint(canvas,kwargs,192,120,36,0,phase,384,240)
                    frames.append(sha256(canvas.im.tobytes()).hexdigest())
                self.assertEqual(frames[0],frames[2])
                self.assertNotEqual(frames[0],frames[1])

    def test_automatic_override_disable_and_mixer_clock(self):
        film = self.film(dict(style="subtle",effects=[dict(id="run-saka-0",color="#ffced0")],
                              disable=["trail-saka-0"]))
        comic = film.scenes[0].comic
        rows = comic.rows
        self.assertNotIn("trail-saka-0",rows)
        self.assertEqual(rows["run-saka-0"]["color"],"#ffced0")
        self.assertAlmostEqual(rows["run-saka-0"]["intensity"],1.15*.67)
        self.assertIn("stop-saka-0",rows)
        self.assertIn("reaction-0",rows)
        self.assertTrue(any(r["trigger"]=="expression:bingung" for r in rows.values() if r.get("trigger")))
        merged = cues_for(film,SimpleNamespace(tanpa_sfx=False,musik=None))
        linked = {r["comic_effect"]:r for r in merged if "comic_effect" in r}
        self.assertEqual(linked["run-saka-0"]["start"],rows["run-saka-0"]["start_sample"])
        self.assertFalse(any("comic_effect" in r for r in cues_for(film,SimpleNamespace(tanpa_sfx=True,musik=None))))

    def test_head_keepout_and_portrait_placement(self):
        for width,height in ((640,360),(360,640)):
            film = self.film({"automatic":False,"effects":[{"id":"note","type":"question","actor":"saka","start":.1}]},
                             width,height)
            scene = film.scenes[0]
            for t in (.32,.45,.66):
                camera = scene.cam_at(t)
                canvas = Canvas(width,height,1,camera,scene.u)
                visible = scene.comic.draw(canvas,t,"front")
                for _,box in visible:
                    self.assertGreaterEqual(box[0],0)
                    self.assertLessEqual(box[2],width)
                    self.assertLessEqual(box[3],height)
                self.assertTrue(visible)

    def test_afterimage_preview_and_legacy_opt_out(self):
        film = self.film({"automatic":False,"effects":[{"id":"ghost","type":"afterimage","actor":"saka","start":.3}]})
        animated = film.frame(18).tobytes()
        clean = self.film({"enabled":False})
        self.assertIsNone(clean.scenes[0].comic)
        self.assertNotEqual(animated,clean.frame(18).tobytes())

    def test_invalid_configuration(self):
        for row in ({"id":"n","type":"question","actor":"absent"},
                    {"id":"n","type":"question","screen":[1.3,.2]},
                    {"id":"n","type":"question","opacity":2}):
            with self.assertRaises(ValueError):
                self.film({"effects":[row]})
