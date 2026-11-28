"""Camera V11 tests through Film, including traditional renderer compatibility."""
import json
from math import hypot
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image, ImageChops

from camera_geometry import project_box
from camera_transitions import KINDS, transition
from cinematic import MOVES, SHOTS
from dunia import SET
from film import Film
from tokoh import PRESET

ROOT = Path(__file__).resolve().parents[1]
CAST = [n for n in PRESET if n not in ("vi","matcha")]


def actor(id="dreams", x=0, **options):
    return dict(id=id,x=x,hadap="depan",**options)


def shot(type="medium", start=0, end=4, **options):
    return dict(type=type,start=start,end=end,**options)


def scene(cast=None, duration=4, camera=None, **options):
    return dict(tokoh=[actor()] if cast is None else cast,durasi=duration,
                kamera={} if camera is None else camera,**options)


def film_at(folder, scenes, size=(640,360), mode="v11"):
    project = dict(ukuran=size,fps=30,kamera=mode,subtitle=False,fade_masuk=0,
                   fade_keluar=0,adegan=scenes)
    Path(folder,"proyek.json").write_text(json.dumps(project),encoding="utf-8")
    return Film(folder,ss=1)


class CameraTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.demo = Film(ROOT/"templates/showcase-v11",ss=1,ukuran=(640,360))

    def test_showcase_has_five_distinct_approaches_and_export(self):
        f = self.demo
        plan = f.camera_timeline()
        self.assertEqual((len(plan["scenes"]),f.N), (5,2100))
        self.assertEqual(plan["schema"],"storytelling-roblox/camera-v11")
        self.assertIn("type",plan["scenes"][1]["scene_transition"])
        signatures = []
        for s in plan["scenes"]:
            signatures.append(tuple(r["type"] for r in s["shots"]))
            self.assertTrue(all({"id","start","end","type","targets","position","zoom","movement",
                                 "easing","focus","transition","reason","samples"} <= r.keys() for r in s["shots"]))
            self.assertEqual(s["warnings"],[])
        self.assertEqual(len(set(signatures)),5)
        self.assertIn("over_the_shoulder",signatures[0])
        self.assertIn("reaction",signatures[4])

    def test_manual_library_types_use_2d_frame_composition(self):
        with TemporaryDirectory() as folder:
            entries = []
            for n,kind in enumerate(SHOTS):
                ids = (["gelas"] if kind in ("insert","detail") else
                       ["dreams","saka"] if kind in ("two_shot","group_shot") else ["dreams"])
                entries.append(shot(kind,n*2,(n+1)*2,targets=ids,
                                    **({"foreground":"saka"} if kind in ("point_of_view","over_the_shoulder") else {})))
            f = film_at(folder,[scene([actor(x=-185),actor("saka",180)],len(entries)*2,
                                      dict(shots=entries),latar="polos",benda=[
                                          dict(id="gelas",jenis="gelas",x=60,y=-130,tetap=True)])])
            d = f.scenes[0].cinematic
            self.assertEqual(set(SHOTS),{entry.type for entry in d.shots})
            poses = {entry.type:d.sample(entry.start+.2).camera for entry in d.shots}
            self.assertGreater(poses["close_up"].z,poses["full_body"].z)
            self.assertGreater(poses["detail"].z,poses["insert"].z)
            self.assertGreater(poses["low_angle"].y,poses["high_angle"].y)
            self.assertNotEqual(poses["dutch_angle"].r,0)
            for entry in d.shots:
                self.assertEqual(f.frame(round((entry.start+.6)*30)).size,(640,360))

    def test_motion_library_easing_focus_and_keyframes(self):
        with TemporaryDirectory() as folder:
            def make(movement, **kw):
                spec = shot(targets=["dreams"],movement=movement,locked=True,**kw)
                cast = [actor(x=-265,aksi=[dict(t=.2,ke_x=290,ke_y=-150,durasi=3.6,gaya="jalan")]),
                        actor("saka",370)]
                return film_at(folder,[scene(cast,camera={"shots":[spec]},benda=[
                    dict(id="benda",jenis="buku",x=-120,y=-160,tetap=True)])]).scenes[0].cinematic
            for movement in MOVES:
                d = make(dict(type=movement,duration=3,speed=1,intensity=1))
                a,b = d.sample(0).camera,d.sample(2.7).camera
                if movement in ("pan","tracking","follow","group_tracking","dynamic_reframing","character_focus","object_focus"):
                    self.assertGreater(abs(a.x-b.x),25,movement)
                if movement == "tilt":
                    self.assertGreater(abs(a.y-b.y),25)
                if movement in ("dolly_in","push_in","zoom","punchline_zoom"):
                    self.assertGreater(b.z,a.z)
                if movement in ("dolly_out","pull_back"):
                    self.assertLess(b.z,a.z)
                if movement == "shake":
                    self.assertEqual((a.shk_x,a.shk_y),(0,0))
                    self.assertGreater(abs(d.sample(1).camera.shk_x),0)
                if movement == "roll":
                    self.assertGreater(abs(b.r),4)
            focus = make(dict(type="object_focus",duration=2,**{"from":["dreams"],"target":["benda"]}),
                         focus=dict(blur_from=1,blur=6))
            a,b,c = [focus.sample(t) for t in (0,1,2)]
            self.assertEqual((a.focus["dreams"],b.focus["benda"],c.focus["benda"]),(1,.5,1))
            self.assertEqual((a.camera.blur,c.camera.blur),(1,6))
            key = make("hold",position=[0,-260],zoom=1.1,keyframes=[
                dict(time=0,x=-25),dict(time=1,x=125,roll=8)],easing="linear")
            self.assertAlmostEqual(key.sample(.5).camera.x,50)
            self.assertAlmostEqual(key.sample(.5).camera.r,4)

    def test_protected_multi_character_framing_in_both_aspect_ratios(self):
        cast = [actor("dreams",-290,skala=1.12),
                actor("nuy",50,pose="duduk_santai"),
                actor("key",380,skala=.78,aksi=[dict(t=.6,ke_x=470,ke_y=-55,durasi=1.15,gaya="lompat")])]
        with TemporaryDirectory() as folder:
            for size in ((640,360),(360,640)):
                s = scene(cast,camera={"shots":[shot("group_shot",targets=["dreams","nuy","key"],
                                                    movement="group_tracking")]})
                f = film_at(folder,[s],size)
                d = f.scenes[0].cinematic
                for t in (0,.9,1.4,2.1,3.85):
                    view = d.sample(t)
                    for who,box in d.subjects(view.shot,t).items():
                        projected = project_box(view.camera,*size,f.scenes[0].u,box)
                        self.assertGreater(projected.top,size[1]*.045,who)
                        self.assertLess(projected.bottom,size[1]*.92,who)
                        self.assertGreater(projected.left,size[0]*.045,who)
                        self.assertLess(projected.right,size[0]*.955,who)
                    self.assertEqual(f.frame(round(t*30)).size,size)

    def test_map_bounds_clamp_and_foreground_relocation(self):
        with TemporaryDirectory() as folder:
            p = dict(id="layar",jenis="custom_layar",x=0,y=-370,tetap=True,aset=[
                dict(shape="box",coords=[0,0,450,385],color=[90,120,45])])
            setup = dict(foreground=["layar"],shots=[shot("close_up",targets=["dreams"])])
            f = film_at(folder,[scene(camera=setup,benda=[p],latar="lobi")])
            d = f.scenes[0].cinematic
            self.assertEqual(d.split_foreground(1,d.sample(1).camera), (["layar"],[]))
            self.assertTrue(any("foreground" in w for w in d.flags))
            spec = shot("extreme_wide",position=[-12500,-12500],zoom=.2,locked=True)
            f = film_at(folder,[scene(camera={"shots":[spec]},latar="obby")],size=(360,640))
            d = f.scenes[0].cinematic
            view = d.sample(1)
            c = view.camera
            u = f.scenes[0].u
            l,r,t,b = d.bounds
            self.assertGreaterEqual(c.x-360/(2*u*c.z),l-.0001)
            self.assertLessEqual(c.x+360/(2*u*c.z),r+.0001)
            self.assertGreaterEqual(c.y-640/(2*u*c.z),t-.0001)
            self.assertLessEqual(c.y+640/(2*u*c.z),b+.0001)
            self.assertTrue(any("dibatasi" in w for w in d.flags))

    def test_dialogue_detection_holds_short_turns_and_importance(self):
        with TemporaryDirectory() as folder:
            cast = [actor(x=-200),actor("saka",200)]
            timing = [dict(start=1.7,end=3.6,speaker="dreams"),
                      dict(start=3.65,end=4.25,speaker="saka"),
                      dict(start=4.7,end=7.5,speaker="saka",important=True,emotion="cemas")]
            d = film_at(folder,[scene(cast,9,dict(genre="drama",dialogue=timing))]).scenes[0].cinematic
            self.assertEqual(len(d.dialogue),3)
            self.assertNotIn(3.65,[s.start for s in d.shots])
            self.assertEqual((d.shot_at(5).type,d.shot_at(5).targets),("close_up",("saka",)))
            self.assertEqual(d.shots[0].type,"two_shot")

    def test_continuity_warning_and_match_anchor(self):
        with TemporaryDirectory() as folder:
            entries = [shot("medium",0,1.1,targets=["dreams"],position=[-100,-230],zoom=1.35,locked=True),
                       shot("medium",1.1,2.5,targets=["dreams"],position=[100,-230],zoom=1.35,locked=True),
                       shot("close_up",2.5,4,targets=["dreams"],transition=dict(type="match_cut",anchor=[.4,.4]))]
            sc = film_at(folder,[scene(camera={"shots":entries})]).scenes[0]
            d = sc.cinematic
            self.assertTrue(any("hold singkat" in w for w in d.flags))
            self.assertTrue(any("jump cut" in w for w in d.flags))
            view = d.sample(2.5)
            b = d.subjects(view.shot,2.5)["dreams"]
            x,y = project_box(view.camera,sc.W,sc.H,sc.u,b).center
            self.assertAlmostEqual(x/sc.W,.4,places=3)
            self.assertAlmostEqual(y/sc.H,.4,places=3)

    def test_same_map_edit_checks_screen_order_and_position(self):
        with TemporaryDirectory() as folder:
            first = scene([actor("dreams",-230),actor("saka",230)],latar="polos")
            second = scene([actor("dreams",260),actor("saka",-260)],latar="polos")
            f = film_at(folder,[first,second])
            self.assertTrue(any("posisi dreams melompat" in w for w in f.warnings))
            self.assertTrue(any("urutan tokoh" in w for w in f.camera_timeline()["scenes"][1]["warnings"]))
            second["kamera"]["continuity_reset"] = True
            self.assertFalse(film_at(folder,[first,second]).warnings)

    def test_transitions_through_film_and_pixel_endpoints(self):
        A = Image.new("RGB",(88,48),(200,80,50))
        B = Image.new("RGB",(88,48),(20,80,200))
        for name in KINDS:
            kind = {"type":name}
            self.assertEqual(transition(A,B,0,kind).tobytes(),A.tobytes())
            self.assertEqual(transition(A,B,1,kind).tobytes(),B.tobytes())
            middle = transition(A,B,.5,kind)
            self.assertEqual(middle.size,A.size)
            if name not in ("hard_cut","match_cut"):
                self.assertNotEqual(middle.tobytes(),A.tobytes(),name)
                self.assertNotEqual(middle.tobytes(),B.tobytes(),name)
        self.assertEqual(transition(A,B,.5,{"type":"dip_to_black"}).getpixel((0,0)),(0,0,0))
        with TemporaryDirectory() as folder:
            transition_data = dict(type="cross_dissolve",duration=.6)
            first = scene(camera=dict(shots=[shot("full_body",targets=["dreams"],transition="fade_in")],fade_out=.2),
                          latar="polos",warna=[200,55,55])
            second = scene(camera=dict(scene_transition=transition_data),latar="polos",warna=[55,55,200])
            f = film_at(folder,[first,second])
            self.assertEqual(f.frame(0).getpixel((10,10)),(0,0,0))
            expected = Image.blend(f.scenes[0].render(4),f.scenes[1].render(0),.5)
            self.assertIsNone(ImageChops.difference(expected,f.frame(120)).getbbox())
            self.assertNotEqual(f.frame(114).getpixel((10,10)),f.frame(126).getpixel((10,10)))

    def test_invalid_schema_rejected_and_legacy_mode_available(self):
        with TemporaryDirectory() as folder:
            with self.assertRaisesRegex(ValueError,"tanpa celah"):
                film_at(folder,[scene(camera=dict(shots=[shot(start=.2)]))])
            with self.assertRaisesRegex(ValueError,"target kamera"):
                film_at(folder,[scene(camera=dict(shots=[shot(targets=["missing"])]))])
            with self.assertRaisesRegex(ValueError,"easing"):
                film_at(folder,[scene(camera=dict(shots=[shot(easing="broken")]))])
            f = film_at(folder,[scene(camera=dict(mode="legacy",awal=dict(x=11,y=-190,z=1.2),
                                                hidup=False,dorong_pelan=0,auto_follow=False))])
            self.assertIsNone(f.scenes[0].cinematic)
            self.assertEqual(f.scenes[0].cam_at(0).x,11)

    def test_every_map_both_formats_and_all_sixteen_presets(self):
        with TemporaryDirectory() as folder:
            for size in ((320,180),(180,320)):
                f = film_at(folder,[scene([actor(CAST[i%len(CAST)],100)],1.5,latar=world)
                                    for i,world in enumerate(SET)],size)
                self.assertGreaterEqual(len(SET),25)
                for s in f.scenes:
                    a=f.frame(round((s.start+.7)*f.fps))
                    b=f.frame(round((s.start+.95)*f.fps))
                    self.assertEqual(a.size,size,s.world_name)
                    self.assertIsNotNone(ImageChops.difference(a,b).getbbox(),s.world_name)
                self.assertEqual(len(CAST),16)

    def test_depth_effects_can_be_disabled_for_draft(self):
        with TemporaryDirectory() as folder:
            config = dict(depth=False,atmosphere=.18,
                          shots=[shot("close_up",targets=["dreams"],focus=dict(blur=5))])
            f = film_at(folder,[scene(camera=config)])
            d = f.scenes[0].cinematic
            self.assertEqual(d.sample(1).camera.blur,0)
            self.assertEqual(d.atmosphere,0)
            self.assertEqual(f.frame(30).size,(640,360))

    def test_managed_prop_bbox_tracks_held_object_without_changing_identity(self):
        shot_scene = self.demo.scenes[2]
        d = shot_scene.cinematic
        item = shot_scene.director.items["minum_v11"]
        pickup = item.times[1]
        before = d.object_box("minum_v11",pickup-.04)
        after = d.object_box("minum_v11",pickup+.65)
        self.assertGreater(after.height,0)
        self.assertLess(hypot(*(a-b for a,b in zip(before.center,after.center))),170)
        self.assertEqual(item.at(pickup+.65).owner,"vanesa")


if __name__ == "__main__":
    unittest.main()
