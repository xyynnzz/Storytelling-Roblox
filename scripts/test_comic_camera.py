import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from PIL import Image

from camera_geometry import project_box
from camera_transitions import transition
from film import Film


class ComicCameraTests(TestCase):
    def film(self, config, effects=(), width=640, height=360):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        spec = {"ukuran":[width,height],"fps":30,"animasi":"v13.1",
                "tokoh":{"saka":"saka","vi":"vi"},
                "adegan":[{"id":"beat","latar":"cafe_game","durasi":8,"genre":"comedy",
                           "tokoh":[{"id":"saka","x":-380,"y":105,"hadap":"kanan"},
                                    {"id":"vi","x":380,"y":105,"hadap":"kiri"}],
                           "kamera":config,"comic_fx":{"automatic":False,"effects":list(effects)}}]}
        (root/"proyek.json").write_text(json.dumps(spec))
        return Film(root,ss=1)

    def test_neutral_turns_keep_the_two_shot(self):
        timeline = [dict(start=a,end=a+.85,speaker=who) for a,who in
                    ((.2,"saka"),(1.3,"vi"),(2.4,"saka"),(3.5,"vi"))]
        camera = self.film({"mode":"comic","dialogue":timeline}).scenes[0].cinematic
        self.assertEqual(len(camera.dialogue),4)
        self.assertEqual([shot.type for shot in camera.shots],["two_shot"])

    def test_listener_effect_has_headroom_and_respects_sample_clock(self):
        for width,height in ((640,360),(360,640)):
            effect = dict(id="deadpan",type="ellipsis",actor="vi",start=3,duration=1,scale=1.3)
            film = self.film({"mode":"comic"},[effect],width,height)
            scene = film.scenes[0]
            camera = scene.cinematic
            shot = camera.shot_at(3.3)
            self.assertEqual(shot.type,"reaction")
            self.assertEqual(shot.targets,("vi",))
            view = camera.sample(3.3)
            box = project_box(view.camera,width,height,scene.u,camera.subjects(shot,3.3)["vi"])
            self.assertGreater(box.top,0)
            self.assertLess(box.bottom,height)
            timeline = camera.timeline()["shots"]
            self.assertEqual(timeline[0]["end_sample"],timeline[1]["start_sample"])
            self.assertEqual(timeline[1]["trigger"],"comic:deadpan")

    def test_explicit_freeze_and_split_render_without_changing_the_source_clock(self):
        rows = [
            dict(type="medium",targets=["saka"],start=0,end=4,
                 presentation={"type":"freeze","at":1,"hold":.3}),
            dict(type="reaction",targets=["saka","vi"],start=4,end=8,
                 presentation="split",transition={"type":"comic_panel","duration":.3}),
        ]
        film = self.film({"mode":"comic","shots":rows})
        camera = film.scenes[0].cinematic
        self.assertEqual(film.frame(31).tobytes(),film.frame(37).tobytes())
        self.assertEqual(film.scenes[0].dur,8)
        frame = film.frame(165)
        x,y = frame.width//2,frame.height//2
        self.assertEqual(frame.getpixel((x,y)),(37,35,60))
        self.assertEqual(camera.timeline()["shots"][1]["presentation"]["actors"],("saka","vi"))

    def test_quick_reaction_and_legacy_mode_opt_in(self):
        effect = dict(id="shock",type="exclamation",actor="vi",start=3,duration=1)
        comic = self.film({"mode":"comic"},[effect]).scenes[0].cinematic
        legacy = self.film({"mode":"v11"},[effect]).scenes[0].cinematic
        self.assertEqual(comic.shot_at(3.3).movement["type"],"punchline_zoom")
        self.assertNotIn("director",legacy.timeline())

    def test_panel_transition_endpoints_both_directions(self):
        a,b = (Image.new("RGB",(120,80),color) for color in ("red","blue"))
        for direction in ("left","right"):
            spec = {"type":"comic_panel","direction":direction}
            self.assertIs(transition(a,b,0,spec),a)
            self.assertIs(transition(a,b,1,spec),b)
            middle = transition(a,b,.5,spec)
            self.assertNotEqual(middle.getpixel((0,0)),middle.getpixel((119,0)))
