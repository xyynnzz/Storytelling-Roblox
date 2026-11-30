import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase

from character_registry import Registry, compile_episode, screenplay
from tokoh import Tokoh
from voiceover import production_rows

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT/"templates/preview-v13.1-phase5.1"


class RegistryTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.registry = Registry(self.root/"registry")

    def cli(self, source, label):
        subprocess.run([sys.executable,str(ROOT/"scripts/character_registry.py"),"--registry",
                        str(self.registry.root),"compile",str(source),str(self.root/label)],check=True)
        return tuple(json.loads((self.root/label/name).read_text()) for name in ("proyek.json","cast-report.json"))

    def test_roundtrip_from_separate_processes_and_outfit(self):
        a,report_a = self.cli(FIXTURE/"episode-a.story.json","a")
        b,report_b = self.cli(FIXTURE/"episode-b.story.json","b")
        uid = next(iter(report_b))
        self.assertEqual(uid,"CHR_KALONGAWI_PAK_DARMA_001")
        self.assertEqual(report_a[uid]["mode"],"generated")
        self.assertEqual(report_b[uid]["mode"],"reused")
        self.assertEqual(report_a[uid]["identity_hash"],report_b[uid]["identity_hash"])
        self.assertEqual(report_a[uid]["rig"],report_b[uid]["rig"])
        self.assertEqual(a["tokoh"][uid],b["tokoh"][uid])
        name = b["adegan"][1]["tokoh"][0]["id"]
        self.assertEqual(b["character_bindings"][name],uid)
        self.assertNotEqual(a["tokoh"][uid]["kemeja"],b["tokoh"][name]["kemeja"])
        for key in ("rambut","skala","kulit","kumis"):
            self.assertEqual(a["tokoh"][uid][key],b["tokoh"][name][key])
        self.assertEqual(len(report_a),4)
        with self.registry.edit():
            self.assertEqual(set(self.registry.load(uid)["history"]),{"episode-a","episode-b"})
        b["adegan"][1]["dialogue"] = [{"id":"salam","speaker":name,"character_id":uid,
                                     "voice":uid,"text":"Selamat pagi."}]
        self.assertEqual(list(production_rows(b))[0][-1]["character_id"],uid)

    def test_text_appearance_does_not_follow_mentions(self):
        self.cli(FIXTURE/"episode-a.story.json","a")
        project,_ = self.cli(FIXTURE/"episode-b.txt","b")
        self.assertEqual(len(project["character_bindings"]),1)
        path = self.root/"new.txt"
        path.write_text("SERIES: TEST\nEPISODE: A\nSCENE: foyer | lobi | 4\nTamu: 0 | Pak Camat ada?\n")
        project,report = compile_episode(screenplay(path),self.registry)
        self.assertEqual(len(report),1)
        self.assertEqual(project["adegan"][0]["dialogue"][0]["text"],"Pak Camat ada?")

    def test_ambiguity_and_npc_promotion_keep_identity(self):
        base = {"character_creator":{"series_id":"TEST","episode_id":"A","briefs":{
            "Ayu":{"aliases":["Ketua"]},"Dina":{"aliases":["Ketua"]}}},
            "adegan":[{"tokoh":[{"id":"Ayu"},{"id":"Dina"},{"id":"ekstra","character":{"npc_key":"pembeli"}}]}]}
        _,report = compile_episode(base,self.registry)
        npc = next(uid for uid in report if "PEMBELI" in uid)
        with self.registry.edit():
            self.registry.update(npc,"promote","Ibu Lia")
        source = {"character_creator":{"series_id":"TEST","episode_id":"B"},
                  "adegan":[{"tokoh":[{"id":"Ketua"}]}]}
        with self.assertRaisesRegex(ValueError,"ambigu"):
            compile_episode(source,self.registry)
        source["adegan"][0]["tokoh"][0]["id"] = "Ibu Lia"
        _,again = compile_episode(source,self.registry)
        self.assertEqual(again[npc]["identity_hash"],report[npc]["identity_hash"])
        self.assertEqual(Tokoh("dreams").p["nama"],"Dreams")

    def test_rejects_identity_mutation_in_outfit(self):
        self.cli(FIXTURE/"episode-a.story.json","a")
        with self.assertRaises(ValueError),self.registry.edit():
            self.registry.update("CHR_KALONGAWI_PAK_DARMA_001","outfit",("bad",{"rambut":"botak"}))

    def test_explicit_revision_retains_id_and_prior_manifest(self):
        _,report = self.cli(FIXTURE/"episode-a.story.json","a")
        uid = "CHR_KALONGAWI_PAK_DARMA_001"
        with self.registry.edit():
            original = self.registry.index["characters"][uid]["manifest"]
            self.registry.update(uid,"status","revision_requested")
            self.registry.update(uid,"revise",{"kemeja":[95,45,82]})
        with self.registry.edit():
            current = self.registry.load(uid)
            self.assertEqual(current["id"],uid)
            self.assertEqual(current["identity_hash"],report[uid]["identity_hash"])
            self.assertEqual(current["asset_version"],2)
            self.assertTrue((self.registry.root/uid/(original+".json")).is_file())
            self.registry.update(uid,"status","locked")
        with self.assertRaises(ValueError),self.registry.edit():
            self.registry.update(uid,"status","revision_requested")
