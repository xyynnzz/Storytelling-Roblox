import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from audio_timeline import RATE
from director_v13 import action_graph, export_physics, jump_duration
from film import Film
from mix_v12 import cues_for
from physics_v13 import Body, HZ, World


class PhysicsTests(unittest.TestCase):
    def test_gravity_collision_bounce_roll_and_sleep(self):
        ball = Body("ball",0,-150,18,18,material="rubber",vx=180,roll=True)
        floor = Body("floor",0,40,8000,40,"static",material="rubber")
        world = World([ball,floor])
        rebound = False
        for _ in range(HZ * 9):
            world.step()
            rebound |= ball.vy < -20
        self.assertTrue(rebound)
        self.assertTrue(ball.sleeping)
        self.assertAlmostEqual(ball.y + ball.h, 0, delta=.002)
        self.assertGreater(abs(ball.angle), 1)
        self.assertTrue(any(e["type"] == "object_impact" for e in world.events))

    def test_swept_collision_resists_tunneling_and_mask_applies(self):
        bullet = Body("body",0,0,5,5,vx=14000,material="rubber")
        wall = Body("wall",60,0,3,60,"static",material="rubber")
        world = World([wall,bullet],0)
        world.step()
        self.assertLess(bullet.x, wall.x-7)
        self.assertLess(bullet.vx,0)
        bullet.x,bullet.vx,bullet.mask = 0,14000,0
        world.step()
        self.assertGreater(bullet.x,wall.x)

    def test_momentum_equal_masses(self):
        a = Body("a",-12,0,5,5,material="rubber",vx=500)
        b = Body("b",0,0,5,5,material="rubber")
        world = World([a,b],0)
        world.step()
        self.assertAlmostEqual(a.vx+b.vx,500)
        self.assertGreater(b.vx,a.vx)

    def test_trigger_and_snapshot_replay(self):
        a = Body("a",0,0,5,5,vx=120)
        z = Body("zone",12,0,3,18,"static",trigger=True)
        world = World([a,z],0)
        for _ in range(10):
            world.step()
        clone = World.restore(json.loads(json.dumps(world.snapshot())))
        for _ in range(30):
            world.step()
            clone.step()
        self.assertEqual(clone.snapshot(),world.snapshot())
        self.assertEqual(a.vx,120)
        self.assertEqual([e["type"] for e in world.events],["contact_begin","contact_end"])

    def test_moving_platform_and_slide(self):
        a = Body("box",0,-10,9,10,material="wood")
        b = Body("belt",0,10,400,10,"kinematic",material="wood",vx=50)
        world = World([a,b])
        for _ in range(HZ):
            world.step()
        self.assertAlmostEqual(a.vx,50,delta=1)
        self.assertAlmostEqual(a.y,-10,delta=.002)
        self.assertEqual(a.ground,"belt")

    def test_jump_range_and_action_cycle(self):
        self.assertGreater(jump_duration((0,0),(220,-70),1700,640,680),0)
        with self.assertRaises(ValueError):
            jump_duration((0,0),(1000,0),1700,640,680)
        with self.assertRaises(ValueError):
            jump_duration((0,0),(5,-500),1700,640,680)
        with self.assertRaisesRegex(ValueError,"Dependency"):
            action_graph({"actions":[dict(id="a",after=["b"]),dict(id="b",after=["a"])]})

    def test_replanner_waits_for_moving_footprint(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            project = dict(physics_mode="v13",tokoh={"saka":"saka","vi":"vi"},
                           adegan=[dict(latar="polos",durasi=6,
                               tokoh=[dict(id="saka",x=590,y=180),
                                      dict(id="vi",x=-200,y=0)],
                               sutradara={"jalur_y":[0,0]},
                               benda=[dict(id="cart",jenis="kardus",x=0,y=-115,halang=[42,20])],
                               actions=[dict(id="move_cart",actor="saka",action="push",target="cart",
                                             to=[0,155],duration=1.2),
                                        dict(id="cross",actor="vi",action="walk",start=.1,
                                             to=[210,0],duration=1,replan=True)])])
            (root/"proyek.json").write_text(json.dumps(project))
            scene = Film(root,ss=1).scenes[0]
            cross = next(row for row in scene.director.actions if row["id"]=="cross")
            self.assertGreater(cross["end_sample"],1.1*RATE)
            self.assertEqual(scene.by_id["vi"].pos(5)[:2],(210,0))

    def test_render_action_audio_and_world_continuation(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            ball = dict(id="ball",jenis="bola",x=0,y=-180,tetap=True,
                        physics=dict(material="rubber",roll=True))
            vi = {"id":"vi","x":-480,"y":115}
            project = dict(physics_mode="v13", animasi="v10", ukuran=[640,360],
                           kamera="v11", tokoh={"vi":"vi"}, adegan=[
                dict(latar="lobi",durasi=3,tokoh=[vi],benda=[ball],
                     actions=[dict(id="release",actor="vi",action="drop",target="ball",start=.2,velocity=[100,0]),
                              dict(id="walk",actor="vi",action="walk",to=[-180,115],duration=.7,after=["release"])]),
                dict(latar="lobi",durasi=2,tokoh=[vi],benda=[{**ball,"continue_physics":True}]),
            ])
            (root/"proyek.json").write_text(json.dumps(project))
            film = Film(root,ss=1)
            left,right = film.scenes
            self.assertEqual(left.physics.state_end["bodies"]["ball"]["x"],
                             right.physics.state_start["bodies"]["ball"]["x"])
            release,walk = left.director.actions
            self.assertGreaterEqual(walk["start_sample"],release["end_sample"])
            impacts = [e["sample"] for e in left.physics.events if e["type"] == "object_impact"]
            cues = cues_for(film,SimpleNamespace(musik=None,tanpa_sfx=False))
            self.assertEqual(impacts,[c["start"] for c in cues if c["scene"]==0 and c.get("physical_event")=="object_impact"])
            self.assertTrue(impacts)
            self.assertEqual(film.frame(25).size,(640,360))
            self.assertEqual(Film(root,ss=1,ukuran=(360,640)).frame(25).size,(360,640))
            export_physics(film,root)
            self.assertTrue((root/"world_state.json").is_file())
            replay = Film(root,ss=1)
            self.assertEqual(left.physics.events,replay.scenes[0].physics.events)
            self.assertEqual(left.physics.tracks,replay.scenes[0].physics.tracks)


if __name__ == "__main__":
    unittest.main()
