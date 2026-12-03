"""V12 sound cues, stereo buses and measured delivery masters."""

import json
from pathlib import Path
from voice_v12 import object_hash
import re
import subprocess

import numpy as np

import audio as legacy
from audio_timeline import RATE, checksum, ffmpeg, prepare, samples, wav_samples, write_json

BUSES = ("dialogue", "narration", "foley", "sfx", "ambience", "music")
MOOD = dict(comedy="lucu", adventure="semangat", horror="misteri", drama="hangat",
            emotional="sedih", suspense="tegang", action="semangat", relaxing="santai")
DEFAULTS = dict(dialogue=1, narration=1, foley=.48, sfx=.36, ambience=.42, music=.22)
SURFACES = {"grass":(.10, 950), "dirt":(.13, 560), "wood":(.16, 890), "stone":(.11, 2150),
            "concrete":(.085, 2900), "snow":(.19, 1600), "sand":(.16, 1320), "water":(.22, 2400)}
ENVIRONMENTS = {
    "city": (60, 490), "forest": (460, 3400), "mountains": (90, 840),
    "cafe": (160, 700), "school": (200, 1100), "home": (90, 460),
    "lobby": (130, 810), "crowd": (140, 1200), "wind": (90, 840),
    "rain": (800, 4400), "snow": (220, 1150), "storm": (36, 260), "river": (300, 2400), "waterfall": (320, 5400),
    "birds": (1400, 3600), "traffic": (45, 550), "night": (1600, 4200),
}
MAP_ENV = {"lobi":"lobby", "obby":"mountains", "hutan":"forest", "cafe_game":"cafe",
           "kota":"city", "sekolah":"school", "jalan":"traffic"}
WEATHER = {"rain":"rain", "hujan":"rain", "wind":"wind", "angin":"wind",
           "snow":"snow", "salju":"snow", "storm":"storm", "badai":"storm"}
MOOD_BY_EMOTION = {"happy":"ceria", "excited":"semangat", "sad":"sedih", "afraid":"tegang",
                   "nervous":"misteri", "whispering":"misteri", "exhausted":"santai"}
MOOD_BY_ENVIRONMENT = {"mountains":"semangat", "forest":"santai", "lobby":"ceria", "night":"malam"}
FOLEY = dict(jump="boing", landing="thud", sit="thud", stand="langkah", door_open="step_a",
             door_close="thud", pickup="pop", putdown="step_a", handoff="pop",
             furniture="step_a", vehicle="whoosh_lembut", cloth="whoosh_lembut",
             comedy="boing", transition="whoosh")


def resample(sound):
    return np.interp(np.arange(round(len(sound) * RATE / legacy.SR)) * legacy.SR / RATE,
                     np.arange(len(sound)), sound).astype(np.float32)


def generated_footstep(surface, seed):
    duration, cutoff = SURFACES[surface]
    n = samples(duration)
    time = np.arange(n) / RATE
    rng = np.random.default_rng(seed)
    noise = resample(legacy.noise_band(round(duration * legacy.SR), 100, cutoff, seed))[:n]
    noise = np.pad(noise, (0, n - len(noise)))
    hit = np.sin(2 * np.pi * rng.uniform(56, 108) * time) * .26
    return (noise * .23 + hit) * np.minimum(time / .004, 1) * np.exp(-time / (duration / 4))


def ambience(name, count, seed):
    low, high = ENVIRONMENTS[name]
    dry = legacy.noise_band(round(count * legacy.SR / RATE) + 4, low, high, seed)
    sound = resample(dry)[:count]
    if name == "storm":
        time = np.arange(count) / RATE
        sound = (sound * (.25 + .75 * np.maximum(np.sin(time * 1.7), 0) ** 2)
                 + ambience("rain", count, seed + 1))
    return sound * .16


def spatial(sound, pan=0, distance=0, occlusion=0, indoor=False, clarity=False):
    pan = np.clip(pan, -.65 if clarity else -1., .65 if clarity else 1.)
    distance = np.maximum(distance, 0)
    attenuation = np.maximum(.78 if clarity else .11, 1 / (1 + distance))
    occlusion = min(float(occlusion), .22 if clarity else .85)
    mono = sound * (1 - occlusion)
    if occlusion and len(mono) > 6:
        mono = np.convolve(mono, [occlusion / 2, 1 - occlusion, occlusion / 2], "same")
    stereo = np.column_stack((mono * attenuation * np.sqrt(1 - pan),
                              mono * attenuation * np.sqrt(1 + pan))).astype(np.float32)
    lag = samples(.038)
    if indoor and len(stereo) > lag:
        stereo[lag:] += stereo[:-lag, ::-1] * (.06 if clarity else .16)
    return stereo


def source_position(film, scene, actor, start, length, listener=None):
    if actor not in getattr(scene, "by_id", {}):
        return 0, 0
    at = np.linspace(0, length - 1, min(32, length))
    delta = []
    for sample in at:
        t = (start + sample) / RATE - scene.start
        x, y, *_ = scene.by_id[actor].pos(t)
        if listener in scene.by_id:
            cx, cy, *_ = scene.by_id[listener].pos(t)
        else:
            camera = scene.cam_at(t)
            cx, cy = camera.x, camera.y
        delta.append(((x - cx) / 1000, ((x - cx)**2 + (y - cy)**2)**.5 / 1600))
    return tuple(np.interp(np.arange(length), at, v) for v in zip(*delta))


def add(track, start, sound, fade_in=0, fade_out=0):
    sound = sound[:max(0, len(track) - start)]
    if not len(sound) or start < 0:
        return
    for fade, sign in ((fade_in, 1), (fade_out, -1)):
        n = min(len(sound), fade)
        if n:
            sound[::sign][:n] *= np.linspace(0, 1, n)[:, None]
    track[start:start + len(sound)] += sound


def ducking(voice):
    step = samples(.02)
    count = len(voice)
    energy = np.mean(voice ** 2, axis=1)
    rms = np.sqrt(np.mean(np.pad(energy, (0, -count % step)).reshape(-1, step), axis=1))
    envelope = np.ones(len(rms), dtype=np.float32)
    current = 1.
    for i, level in enumerate(rms):
        target = 1 - .75 * min(1., level / .065)
        current += (.65 if target < current else .075) * (target - current)
        envelope[i] = current
    return np.interp(np.arange(count), np.arange(len(envelope)) * step, envelope)


def write_wave(path, sound, codec="pcm_s24le", effects=None):
    command = ["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(RATE),
               "-ac", "2", "-i", "-", "-c:a", codec]
    if effects:
        command += ["-af", effects]
    subprocess.run([*command, str(path)], input=np.asarray(sound, dtype="<f4").tobytes(), check=True)


def measure(path, target=-14, peak=-1):
    filters = f"loudnorm=I={target}:TP={peak}:LRA=11:print_format=json"
    result = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", str(path), "-af", filters,
                             "-f", "null", "-"], capture_output=True, text=True, check=True)
    data = json.loads(re.findall(r"\{[^{}]+\}", result.stderr)[-1])
    return {"integrated_lufs": float(data["input_i"]), "true_peak_dbtp": float(data["input_tp"]),
            "lra_lu": float(data["input_lra"]), "clipping_detected": float(data["input_tp"]) >= 0}


def story_score_key(project):
    scenes = []
    for scene in project.get("adegan", []):
        dialogue = [{key: line.get(key) for key in ("speaker", "text", "emotion")}
                    for line in scene.get("dialogue", [])]
        scenes.append([scene.get("latar"), scene.get("genre"), scene.get("waktu"),
                       scene.get("narasi"), dialogue])
    return object_hash([project.get("judul"), scenes])


def music_mood(spec, environment):
    genre = spec.get("genre")
    if genre in MOOD:
        return MOOD[genre]
    emotions = [line.get("emotion", "neutral") for line in spec.get("dialogue", [])]
    recognizable = [emotion for emotion in emotions if emotion in MOOD_BY_EMOTION]
    if recognizable:
        dominant = max(recognizable, key=recognizable.count)
        return MOOD_BY_EMOTION[dominant]
    return MOOD_BY_ENVIRONMENT.get("night" if spec.get("waktu") == "malam" else environment, "santai")


def arrange_score(mood, story_key, scene_idx, variation_key):
    """Build a repeatable palette with a tonal center shared by the film."""
    preset = legacy.MOODS[mood]
    story_rng = np.random.default_rng(int(story_key[:16], 16))
    rng = np.random.default_rng(int(object_hash([story_key, scene_idx, variation_key])[:16], 16))
    key_shift = int(story_rng.integers(-5, 7))
    rotation = int(rng.integers(len(preset["ch"])))
    chords = preset["ch"][rotation:] + preset["ch"][:rotation]
    lead = str(rng.choice([preset["lead"], "musicbox" if preset.get("drone") else "epiano"]))
    return {**preset, "ch":[[note + key_shift for note in chord] for chord in chords],
            "bpm":preset["bpm"] + int(rng.integers(-7, 8)), "lead":lead}


def weather_cues(scene, base, effects):
    weather = WEATHER.get(base)
    if weather:
        yield dict(bus="ambience", kind=weather, start=0, end=scene.dur, gain=.6)
    for effect in effects:
        kind = WEATHER.get(effect.get("jenis"))
        if not kind or kind == weather:
            continue
        start = max(0., scene.when(effect))
        end = min(scene.dur, scene.when_end(effect, "sampai", start + float(effect.get("dur", .5))))
        if samples(end) > samples(start):
            yield dict(bus="ambience", kind=kind, start=start, end=end, gain=.6, fade_in=.10, fade_out=.16)


def cue_source(row, root, mood, environment):
    if "file" not in row:
        return {**row, "source":"procedural"}
    permission = row.get("license")
    if permission and (root / row["file"]).is_file():
        return {**row, "source":"licensed_file"}
    fallback = {"music":mood, "ambience":environment, "foley":"langkah"}.get(row["bus"], "whoosh_lembut")
    safe = {key:value for key,value in row.items() if key not in {"file", "license", "offset", "loop"}}
    return {**safe, "kind":fallback, "source":"procedural",
            "fallback_reason":"file_missing" if permission else "license_missing"}


def cues_for(film, args):
    cues = []
    story_key = story_score_key(film.proj)
    root = Path(film.dir)
    for i, scene in enumerate(film.scenes):
        spec = scene.s
        env = spec.get("environment_audio", {})
        world = getattr(scene, "world_name", spec.get("latar", "home"))
        environment = env.get("preset", MAP_ENV.get(world, "home"))
        mood = music_mood(spec, environment)
        scope = [dict(bus="ambience", kind=environment, start=0, end=scene.dur, gain=.7)]
        if spec.get("waktu") == "malam":
            scope.append(dict(bus="ambience", kind="night", start=0, end=scene.dur, gain=.32))
        scope.extend(weather_cues(scene, env.get("weather"), getattr(scene, "efek", ())))
        music = args.musik or spec.get("musik") or film.proj.get("musik", "auto")
        if music != "none":
            selected = mood if music == "auto" else music
            if selected not in legacy.MOODS:
                raise ValueError(f"Genre musik invalid: {selected}")
            scope.append(dict(bus="music", kind=selected, start=0, end=scene.dur, gain=1))
        if spec.get("genre") in ("comedy", "horror", "suspense") and film.proj.get("sfx", True):
            for clip in (film.audio_v12 or {}).get("clips", []):
                if clip["scene"] == i and clip["important"] and clip["bus"] == "dialogue":
                    start = (clip["end"] - samples(scene.start)) / RATE
                    end = min(scene.dur, start + .46)
                    if samples(end) > samples(start):
                        scope.append(dict(bus="sfx", kind="comedy" if spec["genre"] == "comedy" else "thud",
                                          start=start, end=end, gain=.22, speaker=clip["speaker"]))
        scope += spec.get("audio_cues", [])
        for spec_row in scope:
            row = cue_source(spec_row, root, mood, environment)
            start = samples(scene.start) + samples(row["start"])
            end = samples(scene.start) + samples(row.get("end", row["start"] + .45))
            if not samples(scene.start) <= start < end <= samples(film.total):
                raise ValueError(f"Cue audio di luar timeline: {row}")
            if args.tanpa_sfx and row["bus"] in ("sfx", "foley"):
                continue
            if row["bus"] == "music" and row["source"] == "procedural":
                kind = row["kind"]
                arrangement = arrange_score(kind, story_key, i, [world, spec.get("waktu"), kind, start - samples(scene.start)])
                sec_per_beat = 60 / arrangement["bpm"]
                row["arrangement"] = arrangement
                row["beat_markers"] = [start + offset for beat in range(int(np.ceil((end-start) / RATE / sec_per_beat)))
                                       if (offset := samples(beat * sec_per_beat)) < end-start]
            cues.append({**row, "scene":i, "start":start, "end":end})
    if not args.tanpa_sfx and film.proj.get("sfx", True):
        from collections import defaultdict, deque
        contacts = defaultdict(deque)
        for i, scene in enumerate(film.scenes):
            for moment, actor in getattr(scene, "foot_contacts", lambda: ())():
                contacts[samples(moment)].append(actor)
            director = getattr(scene, "director", None)
            physics = getattr(scene, "physics", None)
            if physics:
                from director_v13 import FOOT_MATERIAL
                kinds = {"footstep":"langkah", "landing":"landing", "jump":"jump",
                         "object_pickup":"pickup", "object_place":"putdown", "object_transfer":"handoff",
                         "object_impact":"impact", "object_move":"furniture", "hand_contact":"pop",
                         "door_open":"door_open", "door_close":"door_close", "chair_movement":"furniture",
                         "vehicle_start":"vehicle_engine", "vehicle_stop":"thud", "sit":"sit", "stand":"stand"}
                for event in physics.events:
                    kind = kinds.get(event["type"])
                    at = samples(scene.start) + event["sample"]
                    end = min(samples(film.total), samples(scene.start) + event.get("until_sample",event["sample"]+samples(.6)))
                    if kind and 0 <= at < end:
                        cues.append(dict(scene=i,start=at,end=end,bus="foley",kind=kind,source="procedural",
                                         speaker=event["actor"],gain=event["intensity"],
                                         surface=FOOT_MATERIAL.get(event["material"],"concrete"),
                                         material=event["material"], physical_event=event["type"],
                                         position=event["position"]))
            if director:
                physical_foley = {(event["sample"], event["actor"]) for event in physics.events
                                  if event["type"] in ("object_pickup","object_place","object_transfer","sit","stand")} if physics else set()
                for moment, kind, actor in director.foley:
                    if (samples(moment), actor) in physical_foley:
                        continue
                    start = samples(scene.start) + samples(moment)
                    if start < samples(film.total):
                        cues.append(dict(scene=i, start=start, end=min(samples(film.total), start + samples(.45)),
                                         bus="foley", kind=kind, speaker=actor, gain=.55, source="procedural"))
        for time, kind, gain in film.events():
            start = samples(time)
            if 0 <= start < samples(film.total):
                i = film.scene_index(time)
                cues.append(dict(scene=i, start=start, end=min(samples(film.total), start + samples(.6)),
                                 bus="foley" if kind in ("langkah", "thud", "boing") else "sfx",
                                 kind=kind, gain=gain, source="procedural",
                                 speaker=contacts[start].popleft() if kind == "langkah" and contacts[start] else None))
    if not args.tanpa_sfx and film.proj.get("sfx", True):
        for scene in film.scenes:
            director = getattr(scene,"comic",None)
            if director:
                cues.extend(director.audio())
    return sorted(cues, key=lambda row: row["start"])


def render_cue(cue, film, seed):
    scene = film.scenes[cue["scene"]]
    count = cue["end"] - cue["start"]
    bus, kind = cue["bus"], cue["kind"]
    if "file" in cue:
        if not cue.get("license"):
            raise ValueError(f"Cue eksternal perlu lisensi: {cue['file']}")
        offset = samples(cue.get("offset", 0))
        command = ["-ss", offset / RATE, "-i", Path(film.dir) / cue["file"],
                   "-ac", 1, "-ar", RATE]
        if cue.get("loop"):
            command[:0] = ["-stream_loop", -1]
        mono = np.frombuffer(ffmpeg(*command, "-t", count / RATE, "-f", "f32le", "-"), "<f4")
    elif bus == "music":
        mono = resample(legacy.mood_audio(kind, count / RATE, seed, cue.get("arrangement")))[:count]
    elif bus == "ambience":
        mono = ambience(kind, count, seed)
    elif kind == "vehicle_engine":
        time = np.arange(count) / RATE
        envelope = np.maximum(0.,np.sin(np.pi * time / max(time[-1],1 / RATE)))**.65
        phase = 2 * np.pi * np.cumsum(44 + 41 * envelope) / RATE
        mono = (.105*np.sin(phase) + .039*np.sin(2*phase) + .022*np.sin(3*phase)) * envelope
    elif kind == "impact":
        durations = {"metal":(.29,2200), "glass":(.22,2900), "wood":(.14,760),
                     "stone":(.19,560), "rubber":(.20,180), "cloth":(.12,350), "plastic":(.18,1200)}
        duration, pitch = durations.get(cue.get("material"), (.17,700))
        n = min(count,samples(duration))
        time = np.arange(n)/RATE
        hit = np.sin(2*np.pi*pitch*time) * np.exp(-time/(duration*.17))
        thump = np.sin(2*np.pi*92*time) * np.exp(-time/(duration*.34))
        mono = (.23*thump+.14*hit)*np.minimum(time/.003,1)
    elif kind == "langkah":
        surface = cue.get("surface", scene.s.get("environment_audio", {}).get("surface",
                          "stone" if getattr(scene, "world_name", None) == "obby" else "wood" if getattr(scene, "world_name", None) == "cafe_game" else "concrete"))
        mono = generated_footstep(surface, seed)[:count]
    else:
        mono = resample(legacy.sfx(FOLEY.get(kind, kind)))[:count]
    pan, distance = source_position(film, scene, cue.get("speaker"), cue["start"], len(mono), cue.get("listener"))
    if not len(mono):
        raise ValueError(f"Cue audio kosong: {kind}")
    if cue.get("position") and cue.get("speaker") not in getattr(scene,"by_id",{}):
        camera = scene.cam_at(cue["start"] / RATE - scene.start)
        pan = (cue["position"][0] - camera.x) / 1000
        distance = ((cue["position"][0]-camera.x)**2 + (cue["position"][1]-camera.y)**2)**.5 / 1600
    return spatial(mono, cue.get("pan", pan), cue.get("distance", distance), cue.get("occlusion", 0),
                   cue.get("reverb") == "indoor") * float(cue.get("gain", 1))


def scene_metadata(film):
    result = []
    for i, scene in enumerate(film.scenes):
        start = samples(scene.start)
        camera = getattr(scene, "cinematic", None)
        intervals = []
        if camera:
            for shot in camera.shots:
                intervals.append(dict(id=shot.id, start=start + samples(shot.start),
                                      end=start + samples(shot.end), type=shot.type, targets=list(shot.targets)))
        motion = []
        for actor in getattr(scene, "actors", []):
            for move in actor.moves:
                motion.append(dict(speaker=actor.id, kind=move["gaya"],
                                   start=start + samples(move["t0"]), end=start + samples(move["t1"])))
            for key in actor.keys:
                if "ekspresi" in key:
                    motion.append(dict(speaker=actor.id, kind="expression", value=key["ekspresi"],
                                       start=start + samples(key["t"])))
        result.append(dict(index=i, start=start, end=samples(scene.end), map=scene.s.get("latar"),
                           shots=intervals, motion=sorted(motion, key=lambda cue: cue["start"])))
    return result


def run(root, project, args):
    import timing
    root = Path(root)
    out = root / "out"
    if args.production_sheet:
        from voiceover import export_sheet, production_rows
        export_sheet(out, [row for *_, row in production_rows(project)])
        print(out / "dialogue_production_sheet.csv")
        return
    vo = root / project["vo"] if project.get("vo") else None
    if vo:
        raise ValueError("Untuk V12, impor VO sebagai dialogue dengan bus narration")
    windows, total = timing.jadwal(project["adegan"])
    if args.prepare:
        timeline = prepare(root, project, windows, total, max(1, args.jobs))
        if timeline["status"] == "awaiting_voiceover":
            print(f"awaiting_voiceover ({len(timeline['missing'])} take belum tersedia)")
            return
        from subtitles_v12 import export
        export(timeline, out)
        print(f"V12 siap: {len(timeline['clips'])} klip, {len(timeline['assets'])} aset ucapan")
        return
    from film import Film
    film = Film(root)
    timeline = film.audio_v12
    official = timeline["voiceover_mode"] == "official"
    video = out / "video_bisu.mp4"
    if official and video.exists():
        source = out / "video_bisu.source.json"
        metadata = json.loads(source.read_text()) if source.is_file() else {}
        if metadata.get("signature") != film.visual_signature(ss=metadata.get("ss")):
            raise ValueError("Video bisu belum mengikuti take terbaru. Jalankan render.py lagi.")
    tracks = {name: np.zeros((timeline["duration"], 2), dtype=np.float32) for name in BUSES}
    mix = project.get("audio_v12", {}).get("mix", {})
    preserve = official and not mix.get("approved_voice_processing", False)
    if official:
        sources = {clip["source_file"]:clip["provenance"] for clip in timeline["clips"]}
        for name, expected in sources.items():
            path = root / name
            if not path.is_file() or checksum(path) != expected:
                raise ValueError(f"Take berubah atau hilang: {name}. Jalankan audio.py --prepare.")
    stems = out / "stems"
    stems.mkdir(exist_ok=True)
    speakers = {}
    speech_rms = {}
    verified = set()
    for clip in timeline["clips"]:
        path = root / timeline["assets"][clip["asset"]]["file"]
        if path not in verified:
            if checksum(path) != timeline["assets"][clip["asset"]]["checksum"]:
                raise ValueError(f"Aset audio berubah: {path}. Jalankan --prepare dengan cache yang valid.")
            verified.add(path)
        length = clip["end"] - clip["start"]
        take = wav_samples(path)[clip["offset"]:clip["offset"] + length]
        rms = np.sqrt(np.mean(take ** 2))
        speaker = clip["speaker"]
        speech_rms.setdefault(speaker, []).append(float(rms))
        if preserve:
            stereo = (take if take.shape[1] == 2 else np.repeat(take, 2, axis=1)) * clip["gain"]
            add(tracks[clip["bus"]], clip["start"], stereo)
        else:
            correction = min(2, max(.4, .115 / max(.015, rms)))
            scene = film.scenes[clip["scene"]]
            placement = clip.get("spatial", {})
            pan, distance = source_position(film, scene, speaker, clip["start"], length, placement.get("listener"))
            stereo = spatial(take.mean(axis=1) * clip["gain"] * correction,
                             placement.get("pan", pan), placement.get("distance", distance),
                             placement.get("occlusion", 0), placement.get("reverb") == "indoor", clarity=True)
            add(tracks[clip["bus"]], clip["start"], stereo, samples(.008), samples(.018))
        if speaker not in speakers:
            speakers[speaker] = np.zeros_like(tracks["dialogue"])
        add(speakers[speaker], clip["start"], stereo)
    for speaker, track in speakers.items():
        if not re.fullmatch(r"[\w-]+", speaker):
            raise ValueError(f"ID speaker untuk ekspor stem invalid: {speaker}")
        write_wave(stems / f"voice-{speaker}.flac", track, "flac")
    speakers.clear()
    events = cues_for(film, args)
    for i, cue in enumerate(events):
        sound = render_cue(cue, film, i + 11)
        default_fade = .45 if cue["bus"] in ("music", "ambience") else .015
        add(tracks[cue["bus"]], cue["start"], sound, samples(cue.get("fade_in", default_fade)),
            samples(cue.get("fade_out", default_fade)))
    for at, path, trim, length, gain in film.klip_audio():
        raw = ffmpeg("-ss", trim, "-i", path, "-t", length, "-ac", 2, "-ar", RATE, "-f", "f32le", "-")
        stereo = np.frombuffer(raw, "<f4").reshape(-1, 2).copy()
        add(tracks["sfx"], samples(at), stereo * gain, samples(.012), samples(.012))
    dialogue = tracks["dialogue"] + tracks["narration"]
    if mix.get("ducking", True):
        tracks["music"] *= ducking(dialogue)[:, None]
    del dialogue
    combined = np.zeros_like(tracks["dialogue"])
    stem_peak_corrections = {}
    for bus, track in tracks.items():
        gain = args.vol_musik if bus == "music" and args.vol_musik is not None else mix.get(bus, DEFAULTS[bus])
        track *= gain
        automation = mix.get("automation", {}).get(bus, [])
        if automation:
            points = sorted((samples(point["at"]), float(point["gain"])) for point in automation)
            track *= np.interp(np.arange(len(track)), *zip(*points))[:, None]
        combined += track
        bus_peak = float(np.abs(track).max())
        if bus_peak > .98:
            stem_peak_corrections[bus] = .98 / bus_peak
            track *= stem_peak_corrections[bus]
        write_wave(stems / f"{bus}.flac", track, "flac")
    raw_peak = float(np.abs(combined).max())
    target, peak = float(mix.get("target_lufs", -14)), float(mix.get("true_peak", -1))
    master = out / "master.wav"
    if preserve:
        # Meter a headroom-safe signal, then apply one constant gain to the full mix.
        import tempfile
        safe = min(1., .9 / max(raw_peak, .001))
        with tempfile.TemporaryDirectory(dir=out) as directory:
            meter = Path(directory) / "meter.wav"
            write_wave(meter, combined * safe)
            levels = measure(meter, target, peak)
        gain_db = min(target - levels["integrated_lufs"], peak - .3 - levels["true_peak_dbtp"], 24)
        write_wave(master, combined * (safe * 10**(gain_db / 20)))
    else:
        eq = "highpass=f=45,lowpass=f=17000,acompressor=threshold=0.26:ratio=2:attack=12:release=140"
        if mix.get("noise_reduction"):
            eq = f"afftdn=nr={float(mix['noise_reduction'])},{eq}"
        filters = f"{eq},loudnorm=I={target}:TP={peak-.3}:LRA=11,aresample={RATE}"
        write_wave(master, combined, effects=filters)
    aac = out / "master.m4a"
    ffmpeg("-i", master, "-c:a", "aac", "-b:a", "256k", aac)
    report = {"voiceover_mode":timeline["voiceover_mode"], "voiceover_status":timeline["status"],
              "stem_peak_corrections":stem_peak_corrections, "sample_rate":RATE, "channels":2, "target_lufs":target, "target_true_peak_dbtp":peak,
              "raw_sample_peak":raw_peak, "master_wav":measure(master, target, peak),
              "aac":measure(aac, target, peak), "speech_source_rms":speech_rms,
              "warnings":[*timeline["warnings"], *film.warnings]}
    if report["aac"]["true_peak_dbtp"] > peak:
        excess = report["aac"]["true_peak_dbtp"] - peak + .12
        ffmpeg("-i", master, "-af", f"volume=-{excess:.4f}dB", "-c:a", "aac", "-b:a", "256k", aac)
        report["aac"] = measure(aac, target, peak)
    if report["aac"]["true_peak_dbtp"] > peak or report["master_wav"]["true_peak_dbtp"] > peak:
        report["warnings"].append("true_peak_above_target")
    if video.exists():
        video_probe = legacy.probe(video)
        video_track = next(stream for stream in video_probe["streams"] if stream["codec_type"] == "video")
        if (int(video_track["width"]), int(video_track["height"]), int(video_track["nb_frames"])) != (film.W, film.H, film.N):
            raise ValueError("Video bisu memiliki dimensi atau jumlah frame yang berbeda")
        ffmpeg("-i", video, "-i", aac, "-map", "0:v:0", "-map", "1:a:0",
               "-c", "copy", "-movflags", "+faststart", out / ("film.mp4" if official else "preview.mp4"))
    from subtitles_v12 import cues as subtitle_cues
    enriched = {**timeline, "sound_cues":events, "camera":film.camera_timeline(),
                "subtitles":list(subtitle_cues(timeline)),
                "scenes":scene_metadata(film)}
    if any(getattr(scene,"physics",None) for scene in film.scenes):
        from director_v13 import absolute_events
        enriched["physical_events"] = [
            event for scene in film.scenes if getattr(scene,"physics",None) for event in absolute_events(scene)]
    write_json(out / "audio_master_timeline.json", enriched)
    write_json(out / "audio_quality_report.json", report)
    print(json.dumps(report, ensure_ascii=False))
