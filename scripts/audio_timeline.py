"""V12 dialogue assets and integer-sample synchronization."""

from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from threading import Lock
import wave

import numpy as np

from voice_v12 import PROVIDERS, object_hash, spoken_text
from voiceover import export_sheet, match_take, mode_for, production_rows, resolve_anchors

RATE = 48000
STEP = 960
FORMATS = {".wav", ".mp3", ".m4a", ".ogg", ".flac"}
VISEMES = {"a":"open", "e":"wide", "é":"wide", "i":"wide", "o":"round", "u":"round",
           "m":"closed", "p":"closed", "b":"closed", "sil":"closed"}
CAMERA_EMOTION = {"angry":"marah", "sad":"sedih", "afraid":"cemas",
                  "nervous":"cemas", "surprised":"kaget", "shouting":"marah"}


def samples(seconds):
    return round(float(seconds) * RATE)


def checksum(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def write_json(path, data):
    with TemporaryDirectory(dir=path.parent) as tmp:
        target = Path(tmp) / path.name
        target.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
        target.replace(path)


def ffmpeg(*args):
    return subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-v", "error", "-y",
                           *map(str, args)], check=True, capture_output=True).stdout


def convert(source, target, preserve_channels=False):
    channels = [] if preserve_channels else ["-ac", "1"]
    ffmpeg("-i", source, "-map", "0:a:0", *channels, "-ar", RATE, "-c:a", "pcm_s16le", target)


def wav_samples(path):
    with wave.open(str(path), "rb") as audio:
        channels = audio.getnchannels()
        if audio.getframerate() != RATE or audio.getsampwidth() != 2 or channels not in (1, 2):
            raise ValueError(f"Gunakan rekaman mono atau stereo: {path}")
        data = np.frombuffer(audio.readframes(audio.getnframes()), "<i2").astype(np.float32) / 32768
        return data.reshape(-1, channels)


def wav_mono(path):
    return wav_samples(path).mean(axis=1)


def project_input(project):
    config = dict(project.get("audio_v12", {}))
    for key in ("mix", "subtitle", "quality"):
        config.pop(key, None)
    return {"config": config, "scenes": project["adegan"]}


def source_info(line, config):
    item = line.get("recording") or config.get("recordings", {}).get(line.get("speaker"))
    if isinstance(item, str):
        item = config.get("recordings", {}).get(item)
        if not isinstance(item, dict):
            raise ValueError(f"Rekaman tidak terdaftar: {line['id']}")
    return item


def asset_for(root, cache, line, voice, directed, recording, official, locks):
    provider = "recorded" if recording else "local"
    if recording:
        source = root / recording["file"]
        if source.suffix.lower() not in FORMATS or not recording.get("license"):
            raise ValueError(f"Format atau lisensi rekaman invalid: {line['id']}")
        source_sha = checksum(source)
        key = object_hash(["pcm-v2" if official else "pcm-v1", source_sha])
        source_label = recording.get("source", recording["file"])
        license_name = recording["license"]
        provenance = source_sha
        status = "official" if official else recording.get("identity_status", "unverified")
    else:
        if official:
            raise ValueError(f"Rekaman resmi belum tersedia: {line['id']}")
        adapter = PROVIDERS.get(provider)
        settings = voice["provider"].get(provider)
        if adapter is None or settings is None:
            raise ValueError(f"Provider belum dikonfigurasi: {provider} / {line['speaker']}")
        text = spoken_text(line["text"], voice)
        key = object_hash(["tts-v1", provider, voice, directed, text])
        source_label = provider
        license_name = settings.get("output_license", "project-demo" if provider == "local" else "provider-terms")
        provenance = provider
        status = voice["identity_status"]
    target = cache / f"{key}.wav"
    with locks[int(key[:4], 16) % len(locks)]:
        if not target.exists():
            with TemporaryDirectory(dir=cache) as directory:
                tmp = Path(directory)
                if recording:
                    raw = source
                else:
                    raw = tmp / "tts.wav"
                    adapter(text, voice, directed, settings, raw)
                normalized = tmp / "normalized.wav"
                convert(raw, normalized, preserve_channels=official)
                normalized.replace(target)
    audio = wav_samples(target)
    if not len(audio):
        raise ValueError(f"Aset tanpa sampel: {line['id']}")
    asset = dict(id=key, file=str(target.relative_to(root)), duration=len(audio), sample_rate=RATE,
                 channels=audio.shape[1], license=license_name, source=source_label, category="voice",
                 tags=[provider], checksum=checksum(target))
    return audio, asset, provider, provenance, status


def alignment(line, segment):
    count = len(segment)
    timings = {}
    for name in ("words", "phonemes", "visemes"):
        rows = line.get(name, [])
        aligned = []
        last = 0
        for row in rows:
            start, end = samples(row["start"]), samples(row["end"])
            if not last <= start < end <= count:
                raise ValueError(f"Timing {name} di luar klip: {line['id']}")
            aligned.append(dict(value=row["value"], start=start, end=end))
            last = end
        timings[name] = aligned
    if not timings["visemes"] and timings["phonemes"]:
        timings["visemes"] = [{**row, "value": VISEMES.get(row["value"].casefold(), "open")}
                              for row in timings["phonemes"]]
    if any(row["value"] not in {"closed", "open", "wide", "round"} for row in timings["visemes"]):
        raise ValueError(f"Viseme tidak dikenal: {line['id']}")
    power = segment ** 2 if segment.ndim == 1 else np.mean(segment ** 2, axis=1)
    blocks = np.pad(power, (0, -count % STEP)).reshape(-1, STEP)
    rms = np.sqrt(np.mean(blocks, axis=1))
    normal = max(.025, float(np.percentile(rms, 90)))
    envelope = np.clip((rms - .009) / normal, 0, 1)
    if len(envelope) > 2:
        envelope = np.convolve(envelope, [.18, .64, .18], "same") * (rms > .008)
    timings["energy"] = np.round(envelope * 255).astype(int).tolist()
    timings["accuracy"] = ("manual" if line.get("visemes") else "phoneme" if timings["phonemes"]
                           else "word" if timings["words"] else "energy")
    return timings


def validate(data, scene_windows=None):
    if data["version"] != 12 or data["sample_rate"] != RATE or type(data["duration"]) is not int:
        raise ValueError("Versi atau sample clock timeline V12 invalid")
    if data["duration"] <= 0:
        raise ValueError("Timeline V12 harus berdurasi positif")
    if "scene_windows" in data:
        windows = data["scene_windows"]
        if (not windows or windows[-1][1] != data["duration"]
                or any(type(a) is not int or type(b) is not int or not 0 <= a < b for a,b in windows)
                or any(previous[1] != current[0] for previous,current in zip(windows, windows[1:]))):
            raise ValueError("Batas adegan V12 invalid")
    seen = set()
    last = 0
    for clip in data["clips"]:
        start, end, offset = (clip[key] for key in ("start", "end", "offset"))
        if any(type(value) is not int for value in (start, end, offset)):
            raise ValueError("Timeline V12 memakai integer sample")
        asset = data["assets"].get(clip["asset"])
        identity = (clip["scene"], clip["speaker"], clip["id"])
        if (identity in seen or not last <= start < end <= data["duration"] or not asset
                or not 0 <= offset <= asset["duration"] - (end - start)):
            raise ValueError(f"Klip invalid: {clip['id']}")
        if clip["bus"] not in ("dialogue", "narration") or not 0 <= clip["gain"] <= 4:
            raise ValueError(f"Bus atau gain invalid: {clip['id']}")
        if scene_windows is not None:
            if not 0 <= clip["scene"] < len(scene_windows):
                raise ValueError(f"Scene index invalid: {clip['id']}")
            a, b = scene_windows[clip["scene"]]
            if not samples(a) <= start < end <= samples(b):
                raise ValueError(f"Klip melewati batas adegan: {clip['id']}")
        for name in ("words", "phonemes", "visemes"):
            previous = 0
            for row in clip["alignment"][name]:
                if not previous <= row["start"] < row["end"] <= end - start:
                    raise ValueError(f"Alignment {name} invalid: {clip['id']}")
                previous = row["end"]
        if len(clip["alignment"]["energy"]) != (end - start + STEP - 1) // STEP:
            raise ValueError(f"Jumlah sampel energi invalid: {clip['id']}")
        seen.add(identity)
        last = start


def prepare(root, project, windows, total, jobs=1):
    root = Path(root)
    config = project.get("audio_v12", {})
    mode = mode_for(project)
    official = mode == "official"
    if not official and config.get("provider", "local") != "local":
        raise ValueError("Preview sementara hanya memakai TTS lokal")
    out = root / "out"
    tasks, sheet, missing = [], [], []
    out.mkdir(parents=True, exist_ok=True)
    status_path = out / "voiceover_status.json"
    initial_status = "awaiting_voiceover" if official else "preview_pending"
    write_json(status_path, {"mode":mode, "status":initial_status})
    for idx, line, voice, directed, row in production_rows(project):
        declared = source_info(line, config)
        recording = match_take(root, row, declared)
        if not official and declared and not recording:
            raise ValueError(f"Rekaman preview hilang: {declared['file']}")
        if not official and not recording and line.get("provider", "local") != "local":
            raise ValueError("Preview sementara hanya memakai TTS lokal")
        if official and not recording:
            missing.append(row["target_take"])
        if line.get("expression") is not None:
            import tokoh
            if line["expression"] not in tokoh.EKSPRESI:
                raise ValueError(f"Ekspresi tidak dikenal: {line['expression']}")
            directed["expression"] = line["expression"]
        row["matched_take"] = recording["file"] if recording else ""
        sheet.append(row)
        tasks.append((idx, line, voice, directed, recording, row["scene_id"]))

    export_sheet(out, sheet)
    status = dict(mode=mode, status=initial_status, missing=missing, dialogue_count=len(tasks))
    write_json(status_path, status)
    if official and (missing or not tasks):
        return status

    cache = out / "voice-cache"
    cache.mkdir(exist_ok=True)
    locks = [Lock() for _ in range(64)]

    def generate(task):
        _, line, voice, directed, recording, _ = task
        return asset_for(root, cache, line, voice, directed, recording, official, locks)

    clips, assets, warnings = [], {}, []
    cursors, shifts, identities, lengths = {}, {}, {}, {}
    authored = [(samples(a), samples(b)) for a,b in windows]
    with ThreadPoolExecutor(max_workers=jobs) as executor:
        for task, result in zip(tasks, executor.map(generate, tasks)):
            idx, line, voice, directed, recording, scene_id = task
            audio, asset, provider, provenance, identity_status = result
            planned_duration = authored[idx][1] - authored[idx][0]
            previous_end, pause = cursors.get(idx, (0, 0))
            overlap = bool(line.get("overlap"))
            start = samples(line["start"]) if "start" in line else previous_end + pause
            if official and "start" in line:
                shift = shifts.get(idx, 0)
                start += shift
                if idx in cursors and not overlap and start < previous_end + pause:
                    shifts[idx] = shift + previous_end + pause - start
                    start = previous_end + pause
            offset = samples(line.get("trim_start", 0))
            trim_end = samples(line["trim_end"]) if "trim_end" in line else len(audio)
            if official and not source_info(line, config) and (offset or trim_end != len(audio)):
                raise ValueError(f"Take otomatis harus dipakai utuh: {line['id']}")
            if not 0 <= offset < trim_end <= len(audio):
                raise ValueError(f"Trim di luar sumber: {line['id']}")
            end = start + trim_end - offset
            if start < 0 or (not official and end > planned_duration):
                raise ValueError(f"Dialog melewati batas adegan: {line['id']}")
            if start < previous_end and not overlap:
                warnings.append(f"dialogue_overlap:{line['id']}")
            cursors[idx] = (max(end, previous_end), samples(directed["pause_after"]))
            lengths[idx] = max(lengths.get(idx, 0), end)
            identity = (voice["voice_id"], provider)
            if identities.setdefault(line["speaker"], identity) != identity:
                warnings.append(f"voice_identity_changed:{line['id']}")
            if not np.any(np.abs(audio[offset:trim_end]) > .01):
                warnings.append(f"silent_dialogue:{line['id']}")
            assets.setdefault(asset["id"], {**asset, "usage": []})["usage"].append(line["id"])
            clips.append(dict(id=line["id"], scene=idx, scene_id=scene_id, start=start, end=end, offset=offset,
                              speaker=line["speaker"], voice_id=voice["voice_id"], provider=provider,
                              **({"speaker_label":line["speaker_label"]} if "speaker_label" in line else {}),
                              provenance=provenance, identity_status=identity_status, asset=asset["id"], text=line["text"],
                              direction=directed, important=bool(line.get("important")), bus=line.get("bus", "dialogue"),
                              overlap=overlap, spatial=line.get("spatial", {}),
                              gain=float(line.get("gain", 1)), alignment=alignment(line, audio[offset:trim_end]),
                              **({"source_file":recording["file"]} if recording else {})))

    shift, scene_windows = 0, []
    for idx, (a,b) in enumerate(authored):
        length = b - a
        if official and idx in lengths:
            scene_clips = [clip for clip in clips if clip["scene"] == idx]
            anchored = resolve_scene(project["adegan"][idx], scene_clips, 0)
            length = max(length, lengths[idx] + samples(config.get("voiceover_tail", .25)),
                         samples(anchor_extent(project["adegan"][idx], anchored)))
        scene_windows.append([a + shift, a + shift + length])
        shift += length - (b - a)
    for clip in clips:
        origin = scene_windows[clip["scene"]][0]
        clip["start"] += origin
        clip["end"] += origin
    status["status"] = "voiceover_ready" if official else "preview"
    data = dict(version=12, sample_rate=RATE, duration=samples(total) + shift,
                input_hash=object_hash(project_input(project)), voiceover_mode=mode,
                status=status["status"], scene_windows=scene_windows,
                clips=sorted(clips, key=lambda clip: clip["start"]), assets=assets, warnings=warnings)
    validate(data, [(a / RATE,b / RATE) for a,b in scene_windows])
    write_json(out / "audio_master_timeline.json", data)
    write_json(status_path, status)
    return data


def resolve_scene(scene, clips, origin):
    return {key:resolve_anchors(value, clips, origin, RATE) if key != "dialogue" else value
            for key, value in scene.items()}


def anchor_extent(source, resolved):
    if isinstance(source, list):
        return max((anchor_extent(a,b) for a,b in zip(source,resolved)), default=0)
    if not isinstance(source, dict):
        return 0
    if "voiceover" in source:
        if isinstance(resolved, dict):
            return resolved["t"] + float(resolved.get("durasi", resolved.get("dur", 0)))
        return resolved
    extent = max((anchor_extent(value, resolved[key]) for key,value in source.items()
                  if key in resolved and key != "dialogue"), default=0)
    if isinstance(source.get("t"), dict) and "voiceover" in source["t"]:
        extent = max(extent, resolved["t"] + float(resolved.get("durasi", resolved.get("dur", 0))))
    return extent


def apply_voices(windows, scenes, camera, timeline):
    for idx, spec in enumerate(scenes):
        options = dict(spec.get("kamera", {}))
        if options.get("mode", camera) not in ("v11","comic") or options.get("audio_dialogue") is False:
            continue
        story_genre = spec.get("genre", "daily_life")
        options.setdefault("genre", {"daily life":"daily_life", "horror":"horror",
                                     "suspense":"horror", "emotional":"drama", "drama":"drama",
                                     "action":"adventure", "adventure":"adventure",
                                     "comedy":"comedy"}.get(story_genre, "daily_life"))
        origin = samples(windows[idx][0])
        options["dialogue"] = [
            dict(start=(c["start"] - origin) / RATE, end=(c["end"] - origin) / RATE,
                 speaker=c["speaker"], important=c["important"],
                 emotion=CAMERA_EMOTION.get(c["direction"]["emotion"], c["direction"]["emotion"]))
            for c in timeline["clips"] if c["scene"] == idx and c["bus"] == "dialogue"]
        options["audio_dialogue_authoritative"] = True
        spec["kamera"] = options


def mouth(clips, at):
    for clip in clips:
        if clip["start"] <= at < clip["end"]:
            now = at - clip["start"]
            aln = clip["alignment"]
            energy = aln["energy"]
            block, within = divmod(now, STEP)
            level = (energy[block] + (energy[min(block + 1, len(energy) - 1)] - energy[block]) * within / STEP) / 255
            for row in aln["visemes"]:
                if row["start"] <= now < row["end"]:
                    kind = row["value"]
                    edge = min(1., (now - row["start"]) / STEP, (row["end"] - now) / STEP)
                    return kind, 0.0 if kind == "closed" else max(level, .18) * (.35 + .65 * edge)
            return ("open", level) if level > .035 else ("closed", 0.0)
    return "closed", 0.0
