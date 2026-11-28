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

from voice_v12 import CLOUD, PROVIDERS, VoiceRegistry, direction, object_hash, spoken_text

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


def convert(source, target):
    ffmpeg("-i", source, "-map", "0:a:0", "-ac", 1, "-ar", RATE, "-c:a", "pcm_s16le", target)


def wav_mono(path):
    with wave.open(str(path), "rb") as audio:
        if (audio.getframerate(), audio.getnchannels(), audio.getsampwidth()) != (RATE, 1, 2):
            raise ValueError(f"Aset cache bukan PCM mono 48 kHz: {path}")
        return np.frombuffer(audio.readframes(audio.getnframes()), "<i2").astype(np.float32) / 32768


def project_input(project):
    config = dict(project.get("audio_v12", {}))
    for key in ("mix", "subtitle", "quality"):
        config.pop(key, None)
    return {"config": config, "scenes": [{"dialogue": scene.get("dialogue", []),
                                          "genre": scene.get("genre", "daily life")}
                                         for scene in project["adegan"]]}


def source_info(line, config):
    item = line.get("recording") or config.get("recordings", {}).get(line.get("speaker"))
    if isinstance(item, str):
        item = config.get("recordings", {}).get(item)
        if not isinstance(item, dict):
            raise ValueError(f"Rekaman tidak terdaftar: {line['id']}")
    return item


def asset_for(root, cache, line, voice, directed, config, allow_cloud, locks):
    recording = source_info(line, config)
    provider = "recorded" if recording else line.get("provider", config.get("provider", "local"))
    if recording:
        source = root / recording["file"]
        if source.suffix.lower() not in FORMATS or not recording.get("license"):
            raise ValueError(f"Format atau lisensi rekaman invalid: {line['id']}")
        source_sha = checksum(source)
        key = object_hash(["pcm-v1", source_sha])
        source_label = recording.get("source", recording["file"])
        license_name = recording["license"]
        provenance = source_sha
        status = recording.get("identity_status", "unverified")
    else:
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
                    if provider in CLOUD and not allow_cloud:
                        raise RuntimeError(f"Izin layanan jaringan diperlukan untuk {provider}")
                    raw = tmp / "tts.wav"
                    adapter(text, voice, directed, settings, raw)
                normalized = tmp / "normalized.wav"
                convert(raw, normalized)
                normalized.replace(target)
    audio = wav_mono(target)
    if not len(audio):
        raise ValueError(f"Aset tanpa sampel: {line['id']}")
    asset = dict(id=key, file=str(target.relative_to(root)), duration=len(audio), sample_rate=RATE,
                 channels=1, license=license_name, source=source_label, category="voice",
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
    blocks = np.pad(segment, (0, -count % STEP)).reshape(-1, STEP)
    rms = np.sqrt(np.mean(blocks ** 2, axis=1))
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
    seen = set()
    last = 0
    for clip in data["clips"]:
        start, end, offset = (clip[key] for key in ("start", "end", "offset"))
        if any(type(value) is not int for value in (start, end, offset)):
            raise ValueError("Timeline V12 memakai integer sample")
        asset = data["assets"].get(clip["asset"])
        if (clip["id"] in seen or not last <= start < end <= data["duration"] or not asset
                or not 0 <= offset <= asset["duration"] - (end - start)):
            raise ValueError(f"Klip invalid: {clip['id']}")
        if clip["bus"] not in ("dialogue", "narration") or not 0 <= clip["gain"] <= 4:
            raise ValueError(f"Bus atau gain invalid: {clip['id']}")
        if scene_windows is not None:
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
        seen.add(clip["id"])
        last = start


def prepare(root, project, windows, total, allow_cloud=False, jobs=1):
    root = Path(root)
    config = project.get("audio_v12", {})
    registry = VoiceRegistry(config.get("voices"))
    out = root / "out"
    cache = out / "voice-cache"
    cache.mkdir(parents=True, exist_ok=True)
    tasks = []
    for idx, scene in enumerate(project["adegan"]):
        for line in scene.get("dialogue", []):
            if not line.get("text", "").strip() or not line.get("id") or not line.get("speaker"):
                raise ValueError("Dialog memerlukan id, teks dan speaker")
            voice = registry.resolve(line.get("voice", line["speaker"]))
            directed = direction(line, voice, scene.get("genre", "daily life"))
            tasks.append((idx, line, voice, directed))

    locks = [Lock() for _ in range(64)]

    def generate(task):
        _, line, voice, directed = task
        return asset_for(root, cache, line, voice, directed, config, allow_cloud, locks)

    clips, assets, warnings = [], {}, []
    identities = {}
    cursor = {}
    with ThreadPoolExecutor(max_workers=jobs) as executor:
        for task, result in zip(tasks, executor.map(generate, tasks)):
            idx, line, voice, directed = task
            audio, asset, provider, provenance, status = result
            a, b = map(samples, windows[idx])
            start = a + samples(line["start"]) if "start" in line else cursor.get(idx, a)
            offset = samples(line.get("trim_start", 0))
            trim_end = samples(line["trim_end"]) if "trim_end" in line else len(audio)
            if not 0 <= offset < trim_end <= len(audio):
                raise ValueError(f"Trim di luar sumber: {line['id']}")
            end = start + trim_end - offset
            if not a <= start < end <= b:
                raise ValueError(f"Dialog {line['id']} melewati batas adegan {(end-b)/RATE:+.2f} s")
            if start < cursor.get((idx, "end"), a) and not line.get("overlap"):
                warnings.append(f"dialogue_overlap:{line['id']}")
            cursor[(idx, "end")] = max(end, cursor.get((idx, "end"), a))
            cursor[idx] = cursor[(idx, "end")] + samples(directed["pause_after"])
            identity = (voice["voice_id"], provider)
            if identities.setdefault(line["speaker"], identity) != identity:
                warnings.append(f"voice_identity_changed:{line['id']}")
            if not np.any(np.abs(audio[offset:trim_end]) > .01):
                warnings.append(f"silent_dialogue:{line['id']}")
            assets.setdefault(asset["id"], {**asset, "usage": []})["usage"].append(line["id"])
            clips.append(dict(id=line["id"], scene=idx, start=start, end=end, offset=offset,
                              speaker=line["speaker"], voice_id=voice["voice_id"], provider=provider,
                              provenance=provenance, identity_status=status, asset=asset["id"], text=line["text"],
                              direction=directed, important=bool(line.get("important")), bus=line.get("bus", "dialogue"),
                              overlap=bool(line.get("overlap")), spatial=line.get("spatial", {}),
                              gain=float(line.get("gain", 1)),
                              alignment=alignment(line, audio[offset:trim_end])))
    data = dict(version=12, sample_rate=RATE, duration=samples(total), input_hash=object_hash(project_input(project)),
                clips=sorted(clips, key=lambda clip: clip["start"]), assets=assets, warnings=warnings)
    validate(data, windows)
    write_json(out / "audio_master_timeline.json", data)
    return data


def apply_voices(windows, scenes, camera, timeline):
    for idx, spec in enumerate(scenes):
        options = dict(spec.get("kamera", {}))
        if options.get("mode", camera) != "v11" or options.get("audio_dialogue") is False:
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
