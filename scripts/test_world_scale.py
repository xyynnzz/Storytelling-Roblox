import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from film import Film
from world_scale import H, HIP_Y, SIT_DROP, REFERENCE, scale_prop


class WorldScaleTests(unittest.TestCase):
    def test_vehicle_visual_navigation_and_physics_share_geometry(self):
        for kind in ("mobil","bus","truk","motor","sepeda"):
            prop = scale_prop({"jenis":kind,"skala":.9,"physics":{"kind":"kinematic"}})
            left,top,right,bottom = prop["camera_box"]
            w,h = prop["physics"]["half_size"]
            self.assertAlmostEqual(2*w,(right-left)*.9)
            self.assertAlmostEqual(2*h,(bottom-top)*.9)
            self.assertAlmostEqual(prop["halang"][0]*.9,w)
            self.assertAlmostEqual(prop["physics"]["center"][1]+h,0)
        car = scale_prop({"jenis":"mobil"})
        self.assertAlmostEqual(car["camera_box"][2]*2/H,2.8)
        self.assertAlmostEqual(-car["camera_box"][1]/H,.96)

    def test_chair_grip_transform_and_opt_out(self):
        chair = {"jenis":"kursi","skala":1,"offset_genggam":[30,-90]}
        scaled = scale_prop(chair)
        self.assertAlmostEqual(-scaled["offset_genggam"][1]/H,.57*90/205)
        self.assertAlmostEqual(scaled["offset_genggam"][0]/H,.34*30/100)
        self.assertEqual(chair["skala"],1)
        prop = {**chair,"world_scale":False}
        self.assertEqual(scale_prop(prop),prop)

    def test_r2_background_perspective_uses_adult_reference(self):
        from world_scale import ambient_scale
        for lane in (0,1):
            for variation in (.48,.72):
                self.assertTrue(.65*H <= 265*ambient_scale(variation,lane) <= .80*H)
        self.assertLess(ambient_scale(.6,0),ambient_scale(.6,1))

    def test_r2_geometry_board_stand_and_ground_contact(self):
        root = Path(__file__).resolve().parents[1] / "templates/preview-v13.1-r2/r2"
        project = json.loads((root/"proyek.json").read_text())
        project.pop("audio_mode")
        project["ukuran"] = [640,360]
        chair_scene = project["adegan"][2]
        chair_scene["durasi"] = 4
        chair_scene["actions"].append({"id":"stand","actor":"nuy","action":"stand",
                                       "start":2.6,"after":["sit"]})
        with TemporaryDirectory() as directory:
            p=Path(directory)
            (p/"proyek.json").write_text(json.dumps(project))
            film=Film(p,ss=1)
            city,house,cafe,_=film.scenes
            rider=city.by_id["saka"]
            self.assertEqual(len(city.director.cabin_moves["saka"]),2)
            self.assertGreater(rider.state(3)["sit"],.9)
            self.assertEqual(rider.pos(5.8)[:2], (680,535))
            self.assertTrue(all(city.physics.world.bodies[name].kind=="static"
                                for name in city.director.props if name.startswith("@scale")))
            bench=city.director.props["@scale-bench-2"]
            self.assertAlmostEqual(city.physics.world.bodies[bench["id"]].w,bench["halang"][0])
            self.assertAlmostEqual(city.director.navigation.obstacle(bench["id"],0).right-bench["x"],
                                   bench["halang"][0])
            self.assertEqual(len([p for p in house.props if p.get("environment_profile")=="fence"]),2)
            chair=cafe.director.props["kursi"]
            nuy=cafe.by_id["nuy"]
            state=nuy.state(2)
            self.assertGreater(state["sit"],.9)
            self.assertAlmostEqual(state["y"]+HIP_Y+SIT_DROP,chair["y"]+chair["seat_anchor"][1]+1)
            self.assertAlmostEqual(state["y"]+state["feet"][0][1],chair["y"])
            self.assertAlmostEqual(nuy.pos(3.5)[1],chair["y"])
            self.assertEqual(film.frame(90).size,(640,360))

    def test_scaled_seating_and_house_doorway(self):
        with TemporaryDirectory() as directory:
            p = Path(directory)
            project = {"world_scale":"v13.1","physics_mode":"v13",
                       "ukuran":[640,360],"tokoh":{"saka":"saka"},"adegan":[
                {"latar":"kota","durasi":4,"tokoh":[{"id":"saka","x":650,"y":410}],
                 "kamera":{"awal":{"x":0,"y":-20,"z":1},"hidup":False,"auto_follow":False},
                 "benda":[{"id":"car","jenis":"mobil","x":-200,"y":350,"tetap":True,
                           "physics":{"kind":"kinematic","material":"metal"}}],
                 "actions":[{"id":"board","actor":"saka","action":"board","target":"car",
                              "start":.1,"duration":.6,"seat":"driver"},
                             {"id":"unboard","actor":"saka","action":"exit","target":"car","start":2}]},
                {"latar":"rumah_depan","durasi":2,"tokoh":[{"id":"saka","x":0,"y":120}]}
            ]}
            (p/"proyek.json").write_text(json.dumps(project))
            film = Film(p,ss=1)
            scene = film.scenes[0]
            body = scene.physics.world.bodies["car"]
            car = scene.props[0]
            self.assertAlmostEqual(body.w,car["halang"][0])
            self.assertAlmostEqual(body.h,-car["camera_box"][1]/2)
            seated = scene.by_id["saka"].state(1.6)
            self.assertGreater(seated["sit"],.9)
            self.assertLess(seated["y"] + HIP_Y + SIT_DROP,car["y"])
            self.assertEqual(film.frame(48).size,(640,360))
            self.assertGreater(scene.by_id["saka"].pos(3)[1],car["y"])
            house = film.scenes[1].director.navigation
            self.assertAlmostEqual(house.obstacle("fasad-kanan",0).left,REFERENCE["door_width"]/2)


if __name__ == "__main__":
    unittest.main()
