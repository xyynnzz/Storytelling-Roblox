"""Targeted phase-2 behavior and compatibility checks."""
import json
from math import dist
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from animation import contact_times
from animation_polish import Footwork, blinking, progress
from film import Film
from tokoh import PRESET


def segment(a,b,t0,t1,style,entry=0.,exit=0.):
    return dict(x0=a,x1=b,y0=130,y1=130,t0=t0,t1=t1,gaya=style,_polish=(entry,exit))


class AnimationPolishTests(unittest.TestCase):
    def test_blinks_close_and_reopen_within_each_cycle(self):
        for seed in (1,23,450):
            samples = [blinking(i/240,seed) for i in range(240*7)]
            peak = max(range(len(samples)),key=samples.__getitem__)
            self.assertGreater(samples[peak],.94)
            self.assertEqual(samples[peak+30],0)
            self.assertLess(sum(v>.5 for v in samples)/len(samples),.08)

    def test_plant_lock_and_exact_contact_clock(self):
        move = segment(-350,250,0,2,"jalan")
        motion = Footwork([move],1)
        old = None
        held = 0
        for i in range(241):
            points, _, locked, _ = motion.sample(0,i/240,0)
            if old:
                for a,b,before,still in zip(old[0],points,old[1],locked):
                    if before and still:
                        self.assertEqual(a,b)
                        held += 1
            old=points,locked
        self.assertGreater(held,80)
        move["_contacts"] = motion.contacts[0]
        self.assertEqual(list(contact_times(move,1)), motion.contacts[0])
        self.assertLess(abs(motion.contacts[0][-1]-2),.001)
        self.assertEqual(old[0],[(226,130),(274,130)])

    def test_velocity_and_foot_position_at_walk_run_join(self):
        # Equal root velocity at the join with different segment averages.
        a = segment(0,200,0,2,"jalan",0,4/3)
        b = segment(200,400,2,3,"lari",2/3,0)
        dt=.0001
        va=(200-200*progress(a,1-dt/2))/dt
        vb=200*progress(b,dt)/dt
        self.assertAlmostEqual(va,vb,delta=.08)
        motion=Footwork([a,b],1)
        self.assertEqual(motion.sample(0,1,.5),motion.sample(1,0,.5))

    def test_all_presets_render_opt_in_and_gait_events_are_reused(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"proyek.json"
            presets=list({id(p):name for name,p in reversed(list(PRESET.items()))}.values())
            self.assertEqual(len(presets),16)
            for name in presets:
                project=dict(ukuran=[480,270],world_scale="v13.1-r2",physics_mode="v13",
                             animasi="v13.1",tokoh={name:name},
                             adegan=[dict(latar="lobi",durasi=2,opsi={"crowd":False},tokoh=[
                                dict(id=name,x=-500,y=175,hadap="kanan",aksi=[
                                    dict(t=.12,ke_x=-140,gaya="jalan",durasi=1.3)])])])
                path.write_text(json.dumps(project))
                film=Film(tmp,ss=1)
                scene=film.scenes[0]
                a=scene.by_id[name]
                self.assertTrue(a.state(.7)["polished"])
                self.assertEqual(film.frame(21).size,(480,270))
                events=[e["sample"] for e in scene.physics.events if e["type"]=="footstep"]
                self.assertEqual(events,[round(t*48000) for t in a.moves[0]["_contacts"]])

    def test_dialogue_and_listener_layers_follow_clip_without_changing_voice(self):
        root=Path(__file__).resolve().parents[1]/"templates/preview-v13.1-phase2/after"
        project=json.loads((root/"proyek.json").read_text())
        project.pop("audio_mode")
        with TemporaryDirectory() as tmp:
            (Path(tmp)/"proyek.json").write_text(json.dumps(project))
            scene=Film(tmp,ss=1).scenes[1]
            speaker=scene.by_id["vi"]
            listener=scene.by_id["nuy"]
            reference=speaker.state(1.1)
            gaze=listener.state(1.1)
            scene.performance_clips=[{"start":round(6.75*48000),"end":round(7.9*48000),
                                      "speaker":"vi","direction":{"emotion":"happy","intensity":.8}}]
            speaking=speaker.state(1.1)
            listening=listener.state(1.1)
            self.assertEqual(speaking["expr"],"senang")
            self.assertGreater(dist(reference["arms"]["R"][:2],speaking["arms"]["R"][:2]),3)
            self.assertLess(listening["look"][0],gaze["look"][0])
            self.assertIsNone(speaking["talk"])


if __name__=="__main__":
    unittest.main()
