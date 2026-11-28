import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from types import SimpleNamespace

import numpy as np

from audio_timeline import RATE, alignment, ffmpeg, mouth, prepare, samples, validate, wav_mono
from mix_v12 import ducking, generated_footstep, spatial
from subtitles_v12 import cues, export
from voice_v12 import VoiceRegistry, direction, spoken_text


class AdvancedAudioTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def recording(self, extension="wav"):
        path = self.root / f"voice.{extension}"
        ffmpeg("-f", "lavfi", "-i", "sine=frequency=440:duration=0.6", path)
        return dict(file=path.name, license="test fixture")

    def project(self, rec, extra=None):
        line = dict(id="test", speaker="vi", start=.1, text="Halo Key.", recording=rec)
        return dict(audio_mode="v12", adegan=[dict(dialogue=[line, *(extra or [])], durasi=2)])

    def test_voice_identity_and_pronunciation(self):
        registry = VoiceRegistry()
        self.assertIs(registry.resolve("Vi"), registry.resolve("Vivy"))
        self.assertIs(registry.resolve("Mak"), registry.resolve("Matcha"))
        self.assertLess(registry.resolve("Zen Dian")["pitch"], registry.resolve("saka")["pitch"])
        self.assertEqual(spoken_text("Key, keyboard dan key!", registry.resolve("nuy")), "Kéy, keyboard dan Kéy!")
        profile = registry.resolve("key")
        self.assertEqual(profile["address"]["self"], "Key")
        self.assertLess(direction(dict(id="x", emotion="whispering", intensity=1), profile, "horror")["projection"], 1)

    def test_audio_import_formats(self):
        for extension in ("wav", "mp3", "m4a", "ogg", "flac"):
            with self.subTest(extension=extension):
                rec = self.recording(extension)
                result = prepare(self.root, self.project(rec), [(0, 2)], 2)
                asset = next(iter(result["assets"].values()))
                self.assertEqual(asset["sample_rate"], 48000)
                self.assertGreater(len(wav_mono(self.root / asset["file"])), samples(.5))

    def test_timeline_cache_overlap_and_replacement(self):
        rec = self.recording()
        extra = dict(id="second", start=.25, speaker="nuy", text="Hai", recording=rec, trim_end=.4)
        project = self.project(rec, [extra])
        project["audio_v12"] = {"voiceover_mode":"preview"}
        result = prepare(self.root, project, [(0, 2)], 2, jobs=2)
        self.assertEqual(len(result["assets"]), 1)
        self.assertIn("dialogue_overlap:second", result["warnings"])
        extra["overlap"] = True
        self.assertFalse(prepare(self.root, project, [(0, 2)], 2)["warnings"])
        changed = json.loads(json.dumps(result))
        changed["clips"][0]["start"] = .1
        with self.assertRaises(ValueError):
            validate(changed)

    def test_production_sheet_and_missing_take_forbid_synthesis(self):
        from unittest.mock import patch
        from film import Film
        project = self.project(None)
        project["adegan"][0]["id"] = "intro"
        project["adegan"][0]["dialogue"][0]["emotion"] = "surprised"
        (self.root / "proyek.json").write_text(json.dumps(project))
        with patch("audio_timeline.PROVIDERS", {}):
            status = prepare(self.root, project, [(0, 2)], 2)
        self.assertEqual(status["status"], "awaiting_voiceover")
        self.assertEqual(status["missing"], ["input/voiceover/intro/vi/test.wav"])
        self.assertFalse((self.root / "out/voice-cache").exists())
        data = json.loads((self.root / "out/dialogue_production_sheet.json").read_text())
        self.assertEqual(data["dialogue"][0]["pronunciation_text"], "Halo Kéy.")
        self.assertEqual(data["dialogue"][0]["expression"], "kaget")
        with self.assertRaisesRegex(ValueError, "awaiting_voiceover"):
            Film(self.root, ss=1)

    def test_official_take_matching_retime_and_anchor(self):
        from film import Film
        from subtitles_v12 import cues
        project = self.project(None, [dict(id="reply", start=.65, speaker="vi", text="Ya.")])
        project.update(kamera="v11", animasi="v10", ukuran=[640, 360], tokoh={"vi":"vi"})
        scene = project["adegan"][0]
        scene.update(id="intro", latar="lobi", durasi=1, tokoh=[dict(id="vi", aksi=[
            dict(t={"voiceover":"test", "edge":"end"}, pose="sorak")])])
        scene["dialogue"][0]["emotion"] = "sad"
        project["adegan"].append(dict(id="outro", durasi=1, latar="lobi", tokoh=[dict(id="vi")]))
        (self.root / "proyek.json").write_text(json.dumps(project))
        directory = self.root / "input/voiceover/intro/vi"
        directory.mkdir(parents=True)
        first = directory / "test.WAV"
        reply = directory / "reply.m4a"

        def record(duration):
            ffmpeg("-f", "lavfi", "-i", f"sine=frequency=400:duration={duration}", "-ac", 2, first)

        record(1.2)
        ffmpeg("-f", "lavfi", "-i", "sine=frequency=440:duration=0.4", reply)
        timeline = prepare(self.root, project, [(0, 1), (1, 2)], 2)
        self.assertEqual(timeline["status"], "voiceover_ready")
        a, b = timeline["clips"]
        self.assertEqual(a["end"] - a["start"], samples(1.2))
        self.assertEqual(timeline["assets"][a["asset"]]["channels"], 2)
        self.assertGreaterEqual(b["start"], a["end"])
        film = Film(self.root, ss=1)
        self.assertGreater(film.scenes[1].start, 1)
        self.assertEqual(film.actor_expression(0, "vi", .2), "sedih")
        self.assertIsNone(film.actor_expression(0, "vi", 0))
        self.assertAlmostEqual(film.scenes[0].actors[0].keys[1]["t"], a["end"] / RATE)
        self.assertAlmostEqual(film.scenes[0].cinematic.dialogue[0][1], a["end"] / RATE)
        self.assertEqual(list(cues(timeline))[0]["end"], a["end"])
        self.assertEqual(film.frame(6).size, (640, 360))
        record(0.5)
        revised = prepare(self.root, project, [(0, 1), (1, 2)], 2)
        self.assertLess(revised["duration"], timeline["duration"])
        self.assertNotEqual(Film(self.root, ss=1).visual_signature(), film.visual_signature())
        (directory / "test.mp3").touch()
        with self.assertRaisesRegex(ValueError, "Lebih dari satu"):
            prepare(self.root, project, [(0, 1), (1, 2)], 2)

    def test_preview_provider_policy(self):
        project = self.project(None)
        project["audio_v12"] = {"voiceover_mode":"preview", "provider":"openai"}
        with self.assertRaisesRegex(ValueError, "TTS lokal"):
            prepare(self.root, project, [(0, 2)], 2)

    def test_lip_sync_priority_and_silence(self):
        sound = np.zeros(samples(.2))
        sound[samples(.05):samples(.15)] = .2
        timed = alignment(dict(id="one", phonemes=[dict(start=.05, end=.12, value="u")]), sound)
        clip = dict(start=0, end=len(sound), alignment=timed)
        self.assertEqual(mouth([clip], samples(.07))[0], "round")
        self.assertEqual(mouth([clip], samples(.18)), ("closed", 0))
        self.assertEqual(mouth([clip], samples(.2)), ("closed", 0))

    def test_word_subtitles(self):
        project = self.project(self.recording())
        project["adegan"][0]["dialogue"][0]["words"] = [
            dict(value="Halo", start=.05, end=.2), dict(value="Key.", start=.22, end=.35)]
        timeline = prepare(self.root, project, [(0, 2)], 2)
        row, = list(cues(timeline))
        self.assertEqual((row["start"], row["end"]), (samples(.15), samples(.45)))
        export(timeline, self.root)
        self.assertIn("00:00:00,150 --> 00:00:00,450", (self.root / "subtitles.srt").read_text())

    def test_spatial_and_footstep(self):
        wood = generated_footstep("wood", 5)
        self.assertEqual(len(wood), samples(.16))
        self.assertFalse(np.array_equal(wood, generated_footstep("wood", 6)))
        right = spatial(wood, .7, .25)
        self.assertGreater(np.linalg.norm(right[:, 1]), np.linalg.norm(right[:, 0]))
        near = spatial(wood, clarity=True)
        far = spatial(wood, 1, 100, clarity=True)
        self.assertGreater(np.linalg.norm(far), .75 * np.linalg.norm(near))

    def test_ducking_attack_and_release(self):
        voice = np.zeros((RATE * 2, 2))
        voice[samples(.3):samples(.9), 1] = .15
        gain = ducking(voice)
        self.assertEqual(gain[0], 1)
        self.assertLess(gain[samples(.6)], .3)
        self.assertGreater(gain[samples(1.8)], .95)

    def test_score_changes_with_story_and_keeps_repeatable_timing(self):
        from audio import mood_audio
        from mix_v12 import arrange_score, story_score_key

        project = {"judul":"Lift", "adegan":[{"latar":"lobi", "narasi":"Lift terbuka."}]}
        key = story_score_key(project)
        first = arrange_score("lucu", key, 0, "lobi")
        self.assertEqual(first, arrange_score("lucu", key, 0, "lobi"))
        project["adegan"][0]["durasi"] = 10
        self.assertEqual(story_score_key(project), key)
        project["adegan"][0]["narasi"] = "Sepeda kabur."
        other = arrange_score("lucu", story_score_key(project), 0, "lobi")
        self.assertFalse(np.array_equal(mood_audio("lucu", 2, arrangement=first),
                                        mood_audio("lucu", 2, arrangement=other)))

    def test_director_supplies_weather_accents_and_licensed_fallback(self):
        from film import Film
        from mix_v12 import cues_for, render_cue

        recording = self.recording()
        project = self.project(recording)
        scene = project["adegan"][0]
        scene.update(genre="comedy", latar="lobi", tokoh=[{"id":"vi"}],
                     efek=[dict(jenis="hujan", t=.8, sampai=1.6)],
                     audio_cues=[dict(bus="sfx", kind="custom", file="missing.wav",
                                      license="cleared", start=1.0, end=1.2),
                                 dict(bus="sfx", kind="licensed", file=recording["file"],
                                      license="cleared", start=1.2, end=1.4)])
        scene["dialogue"][0]["important"] = True
        project["tokoh"] = {"vi":"vi"}
        (self.root / "proyek.json").write_text(json.dumps(project))
        prepare(self.root, project, [(0, 2)], 2)
        film = Film(self.root, ss=1)
        plan = cues_for(film, SimpleNamespace(musik=None, tanpa_sfx=False))
        weather, = [cue for cue in plan if cue["kind"] == "rain"]
        self.assertEqual((weather["start"], weather["end"]), (samples(.8), samples(1.6)))
        accent, = [cue for cue in plan if cue["kind"] == "comedy"]
        self.assertEqual(accent["start"], film.audio_v12["clips"][0]["end"])
        fallback, = [cue for cue in plan if cue.get("fallback_reason")]
        self.assertEqual((fallback["source"], fallback["fallback_reason"]),
                         ("procedural", "file_missing"))
        licensed, = [cue for cue in plan if cue["source"] == "licensed_file"]
        self.assertEqual(licensed["license"], "cleared")
        music, = [cue for cue in plan if cue["bus"] == "music"]
        self.assertEqual(music["kind"], "lucu")
        self.assertTrue(all(music["start"] <= beat < music["end"] for beat in music["beat_markers"]))
        for cue in (weather, accent, fallback, licensed, music):
            self.assertGreater(np.max(np.abs(render_cue(cue, film, 7))), 0)

    def test_film_camera_and_foot_contacts(self):
        from film import Film
        from mix_v12 import cues_for
        project = self.project(self.recording())
        project.update(kamera="v11", animasi="v10", ukuran=[640, 360], tokoh={"vi": "vi"})
        scene = project["adegan"][0]
        scene.update(latar="lobi", tokoh=[dict(id="vi", x=-130, aksi=[
            dict(t=.2, ke_x=210, durasi=1.6, gaya="jalan")])])
        (self.root / "proyek.json").write_text(json.dumps(project))
        prepare(self.root, project, [(0, 2)], 2)
        film = Film(self.root, ss=1)
        start, end, speaker, _, _ = film.scenes[0].cinematic.dialogue[0]
        self.assertEqual((samples(start), samples(end), speaker), (4800, 33600, "vi"))
        events = cues_for(film, SimpleNamespace(musik=None, tanpa_sfx=False))
        steps = [event["start"] for event in events if event["kind"] == "langkah"]
        self.assertEqual(steps, [samples(t) for t, kind, _ in film.events() if kind == "langkah"])
        self.assertTrue(steps)
        for size in ((640, 360), (360, 640)):
            self.assertEqual(Film(self.root, ss=1, ukuran=size).frame(7).size, size)


if __name__ == "__main__":
    unittest.main()
