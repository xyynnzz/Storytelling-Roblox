"""Exercise the arm hinge across the real animation and interaction entry points."""
import json
from math import cos, degrees, dist, radians, sin
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from arm_rig import MAX_FLEX, hinge_pose, solve_view
from film import Film
from interaction_polish import probe_rig
from tokoh import PRESET, Tokoh

ROOT = Path(__file__).resolve().parent.parent / "templates/preview-v13.1-phase3-r2"


def signed_bend(arm):
    a = [x-y for x,y in zip(arm.elbow,arm.shoulder)]
    b = [x-y for x,y in zip(arm.wrist,arm.elbow)]
    return (a[0]*b[1]-a[1]*b[0])*arm.pole


class ArmRigTests(TestCase):
    def test_hinge_direction_and_lengths_throughout_blend(self):
        for pole in (-1,1):
            for angle in range(-160,211,5):
                direction = radians(angle)
                target = (110*pole*sin(direction),110*cos(direction))
                for step in range(11):
                    arm = hinge_pose((0,0),(65,63),pole,radians(24),radians(-72),target,step/10)
                    self.assertLessEqual(signed_bend(arm),1e-8)
                    self.assertLessEqual(arm.flex,MAX_FLEX)
                    self.assertAlmostEqual(dist(arm.shoulder,arm.elbow),65,places=8)
                    self.assertAlmostEqual(dist(arm.elbow,arm.wrist),63,places=8)

    def test_profile_mirrors_exactly_and_hits_reachable_targets(self):
        for side in "LR":
            state = dict(x=0,y=105,sit=.65,lean=0,arms={side:(27,-66,"m")},
                         reach={side:(97,-128,1.)})
            right,arm = solve_view(state,1.,side,"kanan")
            self.assertLessEqual(signed_bend(arm),0)
            self.assertLess(dist(right[2],state["reach"][side][:2]),1e-8)
            state["reach"][side] = (-97,-128,1.)
            left,_ = solve_view(state,1.,side,"kiri")
            for a,b in zip(right,left):
                self.assertLess(dist((-a[0],a[1]),b),1e-8)

    def test_limits_cover_close_and_out_of_reach_targets(self):
        shoulder = (0,0)
        closed = hinge_pose(shoulder,(65,63),1,.2,.5,(12,0),1.)
        extended = hinge_pose(shoulder,(65,63),1,.2,.5,(200,0),1.)
        self.assertAlmostEqual(degrees(closed.flex),145.,places=8)
        self.assertAlmostEqual(degrees(extended.flex),.5,places=8)
        self.assertLess(dist(extended.wrist,shoulder),128)

    def test_rear_heading_cut_and_shoulder_crossing_are_continuous(self):
        for start,end in (((-90,-91),(-91,-90)),((-2,0),(2,0))):
            previous = None
            for i in range(1001):
                target = tuple(a+(b-a)*i/1000 for a,b in zip(start,end))
                arm = hinge_pose((0,0),(65,63),1,.5,.8,target,.5)
                if previous:
                    self.assertLess(dist(arm.wrist,previous.wrist),.2)
                previous = arm

    def test_all_presets_and_custom_using_all_views_and_hands(self):
        for name in (*PRESET, "custom"):
            character = Tokoh({"dasar":"dreams","skala_dasar":.87} if name=="custom" else name)
            for facing in ("depan","kanan","kiri"):
                for side in "LR":
                    sign = -1 if facing=="kiri" or (facing=="depan" and side=="L") else 1
                    scale = character.p["skala"]
                    target = (scale*sign*(169 if facing=="depan" else 77),105-227*scale)
                    state = dict(x=0,y=105,sit=0,lean=3,arms={side:(21,-36,"m")},
                                 reach={side:(*target,1.)})
                    geometry, arm = solve_view(state,character.p["skala"],side,facing)
                    self.assertLessEqual(signed_bend(arm),1e-8)
                    self.assertLess(dist(geometry[2],target),1e-8)

    def test_preview_subframes_have_no_projected_joint_jump(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp)
            project = json.loads((ROOT/"after"/"proyek.json").read_text())
            project.pop("audio_mode")
            (p/"proyek.json").write_text(json.dumps(project))
            film = Film(p,ss=1,ukuran=(480,270))
            # 120 Hz probes include changes that fall between 30 FPS video frames.
            for scene in film.scenes:
                for actor in scene.actors:
                    previous = None
                    for frame in range(round(scene.dur*120)):
                        t = frame/120
                        st, hands, _ = probe_rig(actor,t)
                        joints = []
                        for side, hand in hands.items():
                            self.assertGreaterEqual(hand["flex"],0)
                            self.assertLessEqual(hand["flex"],145.000001)
                            joints.extend(hand[k] for k in ("shoulder","elbow","pos"))
                            if not st.get("arm_views"):
                                _, arm = solve_view(st,actor.s*actor.tk.p["skala"],side,st["hadap"])
                                self.assertLessEqual(signed_bend(arm),1e-8)
                        if previous:
                            self.assertLess(max(dist(a,b) for a,b in zip(previous,joints)),45,
                                            (scene.s["id"],actor.id,t))
                        previous = joints

    def test_polished_walk_run_and_gestures_use_the_hinge(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp)
            project = {
                "arm_rig":"v13.1-r2", "animasi":"v13.1", "tokoh":{"dreams":"dreams"},
                "adegan":[{"latar":"cafe_game","durasi":5,"tokoh":[{
                    "id":"dreams","x":-450,"y":100,"hadap":"kanan","aksi":[
                        {"t":0,"ke_x":-200,"durasi":1.2,"gaya":"jalan"},
                        {"t":1.2,"ke_x":200,"durasi":1.2,"gaya":"lari"},
                        {"t":2.65,"pose":"lambai2","hadap":"depan"},
                        {"t":3.45,"pose":"tunjuk","hadap":"kiri"},
                        {"t":4.2,"pose":"bicara_aktif"}
                    ]}]}]
            }
            (p/"proyek.json").write_text(json.dumps(project))
            film = Film(p,ss=1,ukuran=(480,270))
            actor = film.scenes[0].actors[0]
            for frame in range(150):
                _,hands,_ = probe_rig(actor,frame/30)
                self.assertEqual(set(hands),{"L","R"})
                for hand in hands.values():
                    self.assertTrue(0 <= hand["flex"] <= 145.000001)

    def test_handshake_contacts_share_a_world_target(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp)
            project = {
                "physics_mode":"v13", "interaction_quality":"v13.1",
                "tokoh":{"saka":"saka","dreams":"dreams"},
                "adegan":[{"latar":"cafe_game","durasi":2,"tokoh":[
                    {"id":"saka","x":-100,"y":100,"hadap":"kanan"},
                    {"id":"dreams","x":100,"y":100,"hadap":"kiri"}],
                    "actions":[{"id":"salam","actor":"saka","target":"dreams",
                                "action":"handshake","start":.2}]}]
            }
            (p/"proyek.json").write_text(json.dumps(project))
            scene = Film(p,ss=1,ukuran=(480,270)).scenes[0]
            time = scene.director.contacts[0][0]
            first = probe_rig(scene.by_id["saka"],time)[1]["R"]
            second = probe_rig(scene.by_id["dreams"],time)[1]["R"]
            self.assertLess(dist(first["pos"],second["pos"]),1e-8)
