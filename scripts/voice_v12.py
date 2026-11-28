"""Voice profiles, performance direction and pluggable synthesis for V12."""

import base64
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import urllib.parse
import urllib.request
from xml.sax.saxutils import escape

EMOTIONS = {
    "neutral": (1, 1, .12, "Bicara natural"),
    "happy": (1.06, 1.04, .1, "Senyum terdengar, beri aksen ringan"),
    "excited": (1.16, 1.12, .07, "Antusias, penekanan pada kata utama"),
    "angry": (1.07, 1.18, .13, "Serangan konsonan tegas, jeda pendek"),
    "annoyed": (1.03, 1.04, .16, "Tekankan kata yang diulang"),
    "sad": (.84, .86, .2, "Pelan, menahan napas di akhir frasa"),
    "afraid": (1.08, .83, .17, "Napas tertahan, tempo tidak rata"),
    "surprised": (1.07, 1.12, .18, "Awal tajam lalu beri jeda"),
    "confused": (.94, .97, .2, "Beri ruang untuk ragu"),
    "nervous": (1.13, .93, .18, "Jeda pendek tidak teratur"),
    "sarcastic": (.92, .95, .2, "Tahan kata yang disindir"),
    "whispering": (.91, .63, .15, "Bisik dengan artikulasi jelas"),
    "shouting": (1.08, 1.22, .15, "Proyeksi tegas, pertahankan register"),
    "exhausted": (.79, .77, .23, "Frasa pendek dan letih"),
}
PROVIDERS = {}
CLOUD = {"google", "openai", "elevenlabs", "azure", "edge"}


def object_hash(data):
    return hashlib.sha256(json.dumps(data, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


class VoiceRegistry:
    def __init__(self, overrides=None):
        path = Path(__file__).resolve().parent.parent / "assets/audio/voices.json"
        self.profiles = json.loads(path.read_text())
        for name, profile in (overrides or {}).items():
            self.profiles[name] = {**self.profiles.get(name, {}), **profile}
        self.aliases = {}
        voice_ids = set()
        for name, profile in self.profiles.items():
            required = ("voice_id", "language", "gender", "accent", "texture", "personality",
                        "style", "intonation", "address", "word_choice", "pronunciation",
                        "emotional_range", "provider", "identity_status")
            if any(key not in profile for key in required):
                raise ValueError(f"Profil suara tidak lengkap: {name}")
            if profile["voice_id"] in voice_ids or not profile["voice_id"]:
                raise ValueError(f"Voice ID harus unik: {name}")
            voice_ids.add(profile["voice_id"])
            if not 0 <= profile["pitch"] <= 99 or not 80 <= profile["tempo"] <= 350:
                raise ValueError(f"Pitch atau tempo di luar rentang: {name}")
            if set(profile["emotional_range"]) - EMOTIONS.keys():
                raise ValueError(f"Emosi profil tidak dikenal: {name}")
            for alias in [name, *profile.get("aliases", [])]:
                if alias.casefold() in self.aliases:
                    raise ValueError(f"Alias suara ganda: {alias}")
                self.aliases[alias.casefold()] = name

    def resolve(self, name):
        try:
            return self.profiles[self.aliases[name.casefold()]]
        except KeyError as exc:
            raise ValueError(f"Daftarkan profil suara untuk {name}") from exc


def direction(line, profile, genre):
    emotion = line.get("emotion", "neutral")
    intensity = float(line.get("intensity", .65 if emotion != "neutral" else 0))
    if emotion not in EMOTIONS or not 0 <= intensity <= 1:
        raise ValueError(f"Emosi atau intensitas invalid: {line['id']}")
    pace, projection, pause, instruction = EMOTIONS[emotion]
    return {
        "emotion": emotion, "intensity": intensity, "genre": genre,
        "tempo": round(profile["tempo"] * (1 + intensity * (pace - 1))),
        "projection": 1 + intensity * (projection - 1),
        "pause_after": line.get("pause_after", pause),
        "emphasis": line.get("emphasis", []),
        "intent": line.get("intent", ""),
        "relationship": line.get("relationship", ""),
        "delivery": f"{instruction}. {profile['style']}. {profile['intonation']}.",
    }


def spoken_text(text, profile):
    for word, pronunciation in sorted(profile["pronunciation"].items(), key=lambda item: -len(item[0])):
        text = re.sub(rf"(?<!\w){re.escape(word)}(?!\w)", lambda _: pronunciation, text, flags=re.I)
    return text


def register_provider(name, adapter):
    """An adapter accepts (text, profile, direction, configuration, output_path)."""
    PROVIDERS[name] = adapter


def local(text, profile, performance, config, output):
    executable = os.environ.get("STORYTELLING_ESPEAK") or shutil.which("espeak-ng") or shutil.which("espeak")
    if not executable:
        raise RuntimeError("Local TTS memerlukan espeak-ng atau STORYTELLING_ESPEAK")
    subprocess.run([executable, "-v", config["voice"], "-s", str(performance["tempo"]),
                    "-p", str(profile["pitch"]), "-a", str(round(80 * performance["projection"])),
                    "-w", str(output), "--stdin"], input=text.encode(), check=True)


def cloud_post(provider, url, key_env, headers, data):
    key = os.environ.get(key_env)
    if not key:
        raise RuntimeError(f"{provider} memerlukan environment variable {key_env}")
    body = json.dumps(data).encode() if isinstance(data, dict) else data
    request = urllib.request.Request(url, body, {k: v.replace("{key}", key) for k, v in headers.items()})
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            return response.read()
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"{provider} HTTP {exc.code}") from exc


def openai(text, profile, performance, config, output):
    data = dict(model=config.get("model", "gpt-4o-mini-tts"), voice=config["voice"],
                input=text, response_format="wav",
                instructions=f"{profile['language']}. {profile['accent']}. {profile['texture']}. "
                             f"{performance['delivery']} Intensitas {performance['intensity']:.2f}. "
                             f"Penekanan: {', '.join(performance['emphasis'])}.")
    output.write_bytes(cloud_post("openai", "https://api.openai.com/v1/audio/speech", "OPENAI_API_KEY",
                                  {"Authorization": "Bearer {key}", "Content-Type": "application/json"}, data))


def elevenlabs(text, profile, performance, config, output):
    voice = urllib.parse.quote(config["voice"], safe="")
    data = dict(text=text, model_id=config.get("model", "eleven_multilingual_v2"),
                voice_settings=config.get("voice_settings", {}))
    output.write_bytes(cloud_post("elevenlabs", f"https://api.elevenlabs.io/v1/text-to-speech/{voice}",
                                  "ELEVENLABS_API_KEY", {"xi-api-key": "{key}", "Content-Type": "application/json"}, data))


def google(text, profile, performance, config, output):
    model = urllib.parse.quote(config.get("model", "gemini-2.5-flash-preview-tts"), safe="")
    payload = {"contents": [{"parts": [{"text": f"{performance['delivery']} Baca persis: {text}"}]}],
               "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {
                   "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": config["voice"]}}}}}
    raw = cloud_post("google", f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                     "GOOGLE_API_KEY", {"x-goog-api-key": "{key}", "Content-Type": "application/json"}, payload)
    pcm = base64.b64decode(json.loads(raw)["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
    subprocess.run(["ffmpeg", "-v", "error", "-f", "s16le", "-ar", "24000", "-ac", "1",
                    "-i", "-", "-y", str(output)], input=pcm, check=True)


def azure(text, profile, performance, config, output):
    region = os.environ.get("AZURE_SPEECH_REGION", "")
    if not re.fullmatch(r"[a-z0-9]+", region):
        raise RuntimeError("Set AZURE_SPEECH_REGION")
    voice = escape(config["voice"], {'"': "&quot;"})
    language = escape(profile["language"], {'"': "&quot;"})
    rate = round((performance["tempo"] / profile["tempo"] - 1) * 100)
    content = f'<speak version="1.0" xml:lang="{language}"><voice name="{voice}">'
    content += f'<prosody rate="{rate:+d}%">{escape(text)}</prosody></voice></speak>'
    output.write_bytes(cloud_post("azure", f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1",
                                  "AZURE_SPEECH_KEY", {"Ocp-Apim-Subscription-Key": "{key}",
                                  "Content-Type": "application/ssml+xml",
                                  "X-Microsoft-OutputFormat": "riff-48khz-16bit-mono-pcm"}, content.encode()))


def edge(text, profile, performance, config, output):
    executable = shutil.which("edge-tts")
    if not executable:
        raise RuntimeError("Edge TTS memerlukan CLI edge-tts")
    rate = round((performance["tempo"] / 170 - 1) * 100)
    subprocess.run([executable, "--voice", config["voice"], "--text", text,
                    f"--rate={rate:+d}%", "--write-media", str(output)], check=True)


for name, adapter in (("local", local), ("openai", openai), ("google", google),
                      ("elevenlabs", elevenlabs), ("azure", azure), ("edge", edge)):
    register_provider(name, adapter)
