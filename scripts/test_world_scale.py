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
