"""Production policy, recording handoff, and cues anchored to confirmed takes."""

import csv
import json
from pathlib import Path
import re

from voice_v12 import VoiceRegistry, direction, spoken_text

TAKE_FORMATS = (".wav", ".mp3", ".m4a")
EXPRESSION = {
    "happy":"senang", "excited":"semangat", "angry":"marah", "annoyed":"cemberut",
    "sad":"sedih", "afraid":"panik", "surprised":"kaget", "confused":"mikir",
    "nervous":"cemas", "sarcastic":"bangga", "whispering":"tenang",
    "shouting":"marah", "exhausted":"ngantuk",
}


def mode_for(project):
    mode = project.get("audio_v12", {}).get("voiceover_mode", "official")
    if mode not in ("official", "preview"):
        raise ValueError("voiceover_mode harus official atau preview")
    return mode


def production_rows(project):
    registry = VoiceRegistry(project.get("audio_v12", {}).get("voices"))
    scene_ids, keys = set(), set()
    for idx, scene in enumerate(project["adegan"]):
        scene_id = scene.get("id", f"scene-{idx + 1:02d}")
        if not valid_id(scene_id) or scene_id in scene_ids:
            raise ValueError(f"Scene ID invalid atau duplikat: {scene_id}")
        scene_ids.add(scene_id)
        for line in scene.get("dialogue", []):
            speaker = line.get("speaker")
            dialogue_id = line.get("id")
            if not valid_id(speaker) or not valid_id(dialogue_id) or not line.get("text", "").strip():
                raise ValueError("Dialog memerlukan ID, speaker dan teks")
            character = line.get("character_id",speaker)
            if not valid_id(character):
                raise ValueError("Character ID rekaman invalid")
            key = (scene_id, character, dialogue_id)
            if key in keys:
                raise ValueError(f"ID rekaman duplikat: {'/'.join(key)}")
            keys.add(key)
            voice = registry.resolve(line.get("voice", speaker))
            directed = direction(line, voice, scene.get("genre", "daily life"))
            stem = '/'.join(('input', 'voiceover', *key))
            yield idx, line, voice, directed, {
                "scene_id":scene_id, "character_id":character, "dialogue_id":dialogue_id,
                "voice_id":voice["voice_id"], "text":line["text"],
                "pronunciation_text":spoken_text(line["text"], voice),
                "language":voice["language"], "accent":voice["accent"],
                "intonation":voice["intonation"], "emotion":directed["emotion"],
                "intensity":directed["intensity"], "delivery":directed["delivery"],
                "expression":line.get("expression") or expression({"direction":directed}),
                "emphasis":", ".join(directed["emphasis"]), "intent":directed["intent"],
                "relationship":directed["relationship"], "tempo_hint_wpm":directed["tempo"],
                "pause_after":directed["pause_after"], "planned_start":line.get("start"),
                "overlap":bool(line.get("overlap")), "bus":line.get("bus", "dialogue"),
                "target_take":f"{stem}.wav",
            }


def valid_id(value):
    return isinstance(value, str) and bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", value))


def match_take(root, row, declared):
    if declared is not None:
        return declared if (root / declared["file"]).is_file() else None
    target = Path(row["target_take"])
    directory = root / target.parent
    matches = [file for file in directory.iterdir()
               if file.stem == target.stem and file.suffix.lower() in TAKE_FORMATS and file.is_file()
               ] if directory.is_dir() else []
    if len(matches) > 1:
        raise ValueError(f"Lebih dari satu take cocok: {target.with_suffix('')}")
    if matches:
        return {"file":str(matches[0].relative_to(root)), "license":"user-provided",
                "identity_status":"official"}
    return None


def export_sheet(out, rows):
    out.mkdir(parents=True, exist_ok=True)
    (out / "dialogue_production_sheet.json").write_text(
        json.dumps({"formats":TAKE_FORMATS, "dialogue":rows}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    with (out / "dialogue_production_sheet.csv").open("w", encoding="utf-8-sig", newline="") as file:
        if rows:
            writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            for row in rows:
                writer.writerow({k: "'" + v if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@"))
                                  else v for k, v in row.items()})


def resolve_anchors(value, clips, origin, rate):
    """Resolve authored cue dictionaries into the same relative seconds used by the rig."""
    if isinstance(value, list):
        return [resolve_anchors(item, clips, origin, rate) for item in value]
    if not isinstance(value, dict):
        return value
    result = {k:resolve_anchors(v, clips, origin, rate) for k, v in value.items()}
    if "voiceover" not in result:
        return result
    matches = [clip for clip in clips if clip["id"] == result["voiceover"]
               and ("character" not in result or clip["speaker"] == result["character"])]
    if len(matches) != 1:
        raise ValueError(f"Anchor VO tidak unik atau tidak ditemukan: {result['voiceover']}")
    edge = result.get("edge", "start")
    if edge not in ("start", "end"):
        raise ValueError(f"Edge anchor VO invalid: {edge}")
    moment = max(0., (matches[0][edge] - origin) / rate + float(result.get("offset", 0)))
    if result.keys() <= {"voiceover", "edge", "offset", "character"}:
        return moment
    return {**{k:v for k,v in result.items() if k not in {"voiceover", "edge", "offset", "character"}}, "t":moment}


def expression(clip):
    directed = clip["direction"]
    return directed.get("expression") or (EXPRESSION.get(directed["emotion"]) if directed["intensity"] > 0 else None)
