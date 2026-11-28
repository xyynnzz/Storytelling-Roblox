# Showcase V12 Advanced Audio Director PRO

Preview sementara 100 detik dengan lima adegan dan tujuh karakter, menggunakan `voiceover_mode: preview`. Dialog memakai eSpeak NG Indonesia dengan profil sintetis sementara. Musik, ambience, foley dan SFX berasal dari kode pembangkit proyek. Audio demo tidak memakai rekaman orang atau layanan TTS berbayar.

| Waktu | Adegan |
|---|---|
| 00:00 | Saka mengaku pro player, Vanesa menyindir, Vi menimpali, Dreams menjelaskan portal. |
| 00:19 | Key dan Nuy bicara sambil berjalan. Mak datang dan mengomel soal keselamatan di tangga. |
| 00:41 | Key naik Mountain Obby. Kontak kaki, pendaratan dan ambience punya cue terpisah. |
| 00:59 | Key dan Mak berbisik saat memasuki hutan malam. |
| 01:17 | Ketujuh karakter membahas sumber suara dari hutan, dengan interupsi dan reaksi pendengar. |

- [Film 1080p30](delivery/showcase.mp4)
- [WAV master](delivery/master.wav) dan [AAC](delivery/master.m4a)
- [Stem per bus dan karakter](delivery/stems/)
- [SRT](delivery/subtitles.srt) dan [VTT](delivery/subtitles.vtt)
- [Audio Master Timeline](delivery/audio_master_timeline.json)
- Dialogue Production Sheet [CSV](dialogue_production_sheet.csv) dan [JSON](dialogue_production_sheet.json)
- [Contact sheet](delivery/contact-sheet.jpg) dan [sampel 9:16](delivery/portrait.mp4)
- [Laporan kualitas](delivery/audio_quality_report.json) dan [benchmark](delivery/benchmark.json)

## Produksi ulang

Dari root repo, gunakan eSpeak NG, Python 3.11+, Pillow, NumPy, dan FFmpeg yang mendukung libx264 dan loudnorm.

```sh
python scripts/audio.py templates/showcase-v12 --prepare --jobs 2
python scripts/render.py templates/showcase-v12 --stills auto --draft
python scripts/render.py templates/showcase-v12 --draft --jobs 3
python scripts/audio.py templates/showcase-v12
```

Reproduksi lokal menulis `out/preview.mp4`. [Panduan rekaman resmi](../../references/audio-v12.md#dialogue-production-sheet) menjelaskan cara menyiapkan take pengguna.

Alignment showcase memakai energi 20 ms dan waktu klip. SRT/VTT mengikuti pergantian klip, dengan overlap mengikuti dialog yang bersamaan. Batas waktu fonem dan kata dari rekaman belum tersedia untuk showcase ini. Satu overlap tambahan antara Nuy dan Mak dilaporkan oleh continuity checker. Lihat [panduan dan batas implementasi V12](../../references/audio-v12.md).
