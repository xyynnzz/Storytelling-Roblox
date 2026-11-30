"""Phase 3 contact and legacy timing regressions on the Classic 2D rig."""
import json
from math import dist
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from film import Film
from stik import Cam, Canvas
from tokoh import PRESET
from audio_timeline import samples
from interaction_polish import align_seat, mouth_world, probe_rig, rotated

PREVIEW = Path(__file__).resolve().parent.parent / "templates/preview-v13.1-phase3"


def load(project, path):
    project = dict(project)
    project.pop("audio_mode", None)
    (path/"proyek.json").write_text(json.dumps(project))
    return Film(path,ss=1,ukuran=(480,270))


class InteractionPolishTests(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name)

    def preview(self, mode="after"):
        return load(json.loads((PREVIEW/mode/"proyek.json").read_text()),self.path)

    def test_cafe_plant_seat_contact_and_ownership(self):
        scene = self.preview().scenes[0]
        director = scene.director
        actor = scene.by_id["saka"]
        seat = director.seat_constraints["saka"][0]
        expected_feet = None
        for t in (seat.lower+.05,seat.settle,seat.settle+.4,seat.stand+.3):
            state, _, geo = probe_rig(actor,t)
            self.assertLess(max(abs(y-seat.floor) for y in geo["foot_y"]),.01)
            feet = state["seat_feet"]
            if expected_feet:
                self.assertLess(max(dist(a,b) for a,b in zip(feet,expected_feet)),.01)
            expected_feet = feet
        self.assertLess(abs(probe_rig(actor,seat.settle)[2]["hip_y"]-seat.point[1]),.01)
        cup = director.items["cup"]
        for t, owner in zip(cup.times[1:],("saka","vanesa",None)):
            self.assertNotEqual(cup.at(t-.001).owner,owner)
            self.assertEqual(cup.at(t).owner,owner)
        transfer = cup.times[2]
        source = probe_rig(actor,transfer)[1]["R"]
        target = probe_rig(scene.by_id["vanesa"],transfer)[1]["R"]
        self.assertLess(dist(source["pos"],target["pos"]),.05)
        self.assertLess(dist(director.held_pose(cup,source)[:2],director.held_pose(cup,target)[:2]),.05)
        kinds = ("object_pickup","object_transfer","object_place")
        event_samples = [event["sample"] for event in director.effects if event["type"] in kinds]
        self.assertEqual(event_samples,list(map(samples,cup.times[1:])))

    def test_sip_rim_reaches_profile_mouth_and_returns_upright(self):
        scene = self.preview().scenes[0]
        cup = scene.director.items["cup"]
        actor = scene.by_id["saka"]
        action = next(row for row in scene.director.actions if row["id"]=="drink")
        t = (action["start_sample"] + action["end_sample"])*.5/48000
        st, hands, _ = probe_rig(actor,t)
        x,y,angle = scene.director.held_pose(cup,hands["R"])
        scale = st["s"] * actor.tk.p["skala"]
        dx,dy = rotated((0,-34*cup.spec["skala"]),angle)
        target = mouth_world(align_seat(st,-150,scale),scale)
        self.assertLess(dist((x+dx,y+dy),target),2)
        self.assertLess(angle,-20)
        st,hands,_ = probe_rig(actor,action["end_sample"]/48000)
        self.assertEqual(scene.director.held_pose(cup,hands["R"])[2],0)

    def test_automatic_shared_grip_for_seated_and_standing_actors(self):
        project = json.loads((PREVIEW/"after"/"proyek.json").read_text())
        project["adegan"] = project["adegan"][:1]
        transfer = next(row for row in project["adegan"][0]["actions"] if row["action"]=="handoff")
        transfer.pop("override")
        scene = load(project,self.path).scenes[0]
        t = scene.director.items["cup"].times[2]
        left = probe_rig(scene.by_id["saka"],t)[1]["R"]["pos"]
        right = probe_rig(scene.by_id["vanesa"],t)[1]["R"]["pos"]
        self.assertLess(dist(left,right),.05)

    def test_door_and_cabin_render_at_contact_and_threshold(self):
        film = self.preview()
        for scene in film.scenes[1:]:
            for t,who,hand,point in scene.director.contacts:
                grip = probe_rig(scene.by_id[who],t)[1]["R" if hand=="kanan" else "L"]
                self.assertLess(dist(grip["pos"],point),5)
            film.frame(round((scene.start+scene.dur*.5)*film.fps))
        cabin = film.scenes[2]
        vehicle = cabin.director
        for (begin,end),spans in vehicle.cabin_doors.items():
            for start,open_at,close_at,closed in spans:
                self.assertAlmostEqual(vehicle.cabin_door_amount(start,begin,end),0)
                self.assertAlmostEqual(vehicle.cabin_door_amount(open_at,begin,end),1)
                self.assertAlmostEqual(vehicle.cabin_door_amount(closed,begin,end),0)
                self.assertLess(start,open_at)
                self.assertLessEqual(open_at,close_at)
        actor = cabin.by_id["dreams"]
        _,begin,end,_ = vehicle.cabin_moves["dreams"][0]
        threshold,_ = vehicle.cabin_crossings[(begin,end)]
        canvas = Canvas(20, 20, 1, Cam(0, 0, 1), 1)
        self.assertIsNone(cabin._cabin_aperture(canvas,actor,threshold-.05))
        self.assertIsNotNone(cabin._cabin_aperture(canvas,actor,threshold+.25))

    def test_generic_pickup_applies_to_all_presets_and_custom_cast(self):
        for name in (*PRESET, "custom"):
            with self.subTest(name=name):
                base = {"dasar":"dreams","skala_dasar":.86} if name=="custom" else name
                project = dict(tokoh={name:base},fps=30,physics_mode="v13",animasi="v13.1",interaction_quality="v13.1",
                               adegan=[dict(latar="cafe_game",durasi=2,tokoh=[dict(id=name,x=-400,y=105,hadap="kanan")],
                               benda=[dict(id="prop",jenis="gelas",kelola=True,x=-325,y=-120,skala=.6)],
                               actions=[dict(id="take",actor=name,start=.22,action="pickup",target="prop",
                                             override={"posisi":[-400,105]})])])
                film = load(project,self.path)
                director = film.scenes[0].director
                self.assertEqual(director.items["prop"].at(.66).owner,name)
                film.frame(21)

    def test_managed_prop_json_colors_render_before_and_after_pickup(self):
        for mode in ("v13.1", "legacy"):
            project = dict(physics_mode="v13", interaction_quality=mode,
                           tokoh={"saka":"saka"}, adegan=[{
                "latar":"cafe_game", "durasi":2,
                "tokoh":[{"id":"saka","x":-400,"y":105,"hadap":"kanan"}],
                "benda":[{"id":"gift","jenis":"kado","kelola":True,"x":-325,"y":-155,
                          "warna":[220,80,110],"pita":[245,197,104]}],
                "actions":[{"id":"take","actor":"saka","target":"gift","action":"pickup",
                            "start":.25,"override":{"posisi":[-400,105]}}],
            }])
            film = load(project,self.path)
            self.assertEqual(film.scenes[0].director.items["gift"].at(.8).owner,"saka")
            for frame in (3,24):
                self.assertEqual(film.frame(frame).size,(480,270))


if __name__ == "__main__":
    unittest.main()
