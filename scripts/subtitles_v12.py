"""Subtitle cues share the V12 sample clock."""

from PIL import ImageDraw, ImageFont, ImageColor
from audio_timeline import RATE, samples


def cues(timeline):
    for clip in timeline["clips"]:
        if clip["alignment"]["words"]:
            words = clip["alignment"]["words"]
            for i in range(0, len(words), 7):
                group = words[i:i + 7]
                yield dict(start=clip["start"] + group[0]["start"], end=clip["start"] + group[-1]["end"],
                           speaker=clip["speaker"], **({"speaker_label":clip["speaker_label"]} if "speaker_label" in clip else {}), text=" ".join(row["value"] for row in group))
        else:
            yield {key: clip[key] for key in ("start", "end", "speaker", "text", "speaker_label") if key in clip}


def stamp(sample, separator):
    ms = (sample * 1000 + RATE // 2) // RATE
    seconds, fraction = divmod(ms, 1000)
    minutes, second = divmod(seconds, 60)
    hour, minute = divmod(minutes, 60)
    return f"{hour:02d}:{minute:02d}:{second:02d}{separator}{fraction:03d}"


def export(timeline, directory):
    rows = sorted(cues(timeline), key=lambda row: (row["start"], row["end"]))
    for extension, separator in (("srt", ","), ("vtt", ".")):
        blocks = ["WEBVTT"] if extension == "vtt" else []
        for i, row in enumerate(rows, 1):
            text = f"{row.get('speaker_label',row['speaker'])}: {row['text']}"
            if extension == "vtt":
                from html import escape
                text = escape(text)
            blocks.append(f"{i}\n{stamp(row['start'], separator)} --> {stamp(row['end'], separator)}\n{text}")
        (directory / f"subtitles.{extension}").write_text("\n\n".join(blocks) + "\n", encoding="utf-8")


def wrap(text, font, width):
    rows = []
    line = ""
    for word in text.split():
        candidate = f"{line} {word}".strip()
        if line and font.getlength(candidate) > width:
            rows.append(line)
            line = word
        else:
            line = candidate
    return rows + [line]


def caption_layout(film, width, height, seconds):
    from stik import font
    options = film.proj.get("audio_v12", {}).get("subtitle", {})
    if not options.get("burn", True):
        return None
    at = samples(seconds)
    active = [row for row in cues(film.audio_v12) if row["start"] <= at < row["end"]]
    if not active:
        return None
    size = max(14, round(float(options.get("size", 42)) * min(width,height) / 1080))
    face_path = options.get("font")
    face = ImageFont.truetype(f"{film.dir}/{face_path}", size) if face_path else font("teks", size)
    color = ImageColor.getrgb(options.get("color", "#ffffff"))
    outline = ImageColor.getrgb(options.get("outline", "#181522"))
    max_width = width * .84
    lines = [line for row in active for line in wrap(f"{row.get('speaker_label',row['speaker'].title())}  {row['text']}", face, max_width)]
    spacing = round(size * 1.18)
    stack = len(lines) * spacing
    bottom = round(height * (.94 if width >= height else .84)) - stack
    top = round(height * (.08 if width >= height else .13))
    y = top if options.get("position") == "top" else max(top, bottom)
    scene_idx = film.scene_index(seconds)
    scene = film.scenes[scene_idx]
    camera = getattr(scene, "cinematic", None)
    if camera and options.get("position", "auto") == "auto":
        local = seconds - scene.start
        view = camera.sample(local)
        boxes = camera.subjects(view.shot, local, crop="head")
        from camera_geometry import project_box
        # The camera API projects world-space head boxes into output pixels.
        projected = [project_box(view.camera, film.W, film.H, scene.u, box) for box in boxes.values()]
        if any(box.top < y + stack and box.bottom > y for box in projected):
            y = top
    return lines, face, color, outline, size, spacing, y


def draw_caption(film, image, seconds):
    layout = caption_layout(film, *image.size, seconds)
    if layout is None:
        return image
    lines, face, color, outline, size, spacing, y = layout
    draw = ImageDraw.Draw(image)
    for line in lines:
        draw.text((image.width / 2, y), line, font=face, fill=color,
                  stroke_width=max(1, size // 14), stroke_fill=outline, anchor="mt")
        y += spacing
    return image
