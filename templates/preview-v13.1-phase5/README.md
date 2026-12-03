# Phase 5 — Bel Microwave

Preview Animated Comic 28 detik untuk Saka, Mak, Nuy, Key, Vanesa, Vi, dan Dreams. Cerita dimulai dengan Saka salah mengira bunyi microwave sebagai tanda lomba. Preview menampilkan lari dan pengereman, omelan Mak, kebingungan, komentar Vanesa, jeda Vi, penjelasan Dreams, dan penutup popcorn.

- [MP4 1080p30](delivery/phase-5.mp4) · [Before–after](delivery/comparison.mp4) · [Sampel 9:16](delivery/portrait.mp4)
- [Contact sheet](delivery/contact-sheet.jpg) · [Subtitle SRT](delivery/subtitles.srt)
- [Katalog](delivery/comic-effect-catalog.json) · [Timeline efek](delivery/comic_effect_timeline.json) · [Skema konfigurasi](../../references/comic-effects.schema.json)
- [Sinkronisasi dan audio QC](delivery/audio-sync.json) · [Laporan QC](delivery/quality-report.md) · [Layout QC](delivery/layout-qc.json) · [Benchmark visual](delivery/benchmark.json)

Kedua panel perbandingan memakai naskah, kamera, aset, dan timing yang sama. Panel kiri mematikan efek. Kedua panel memakai mix Phase 5 yang sama agar perbandingan gambar konsisten. Dialog memakai eSpeak NG lokal dan diberi label demo sementara. Produksi resmi mengikuti alur VO V12.

Fase ini memakai checkpoint Phase 3 R2 `8a37e21`. Phase 4 dilewati dan Phase 5 Lighting, Shadow & Depth diganti dengan Comic Visual Effects & Scene Enhancement Director. Phase 6 menunggu persetujuan preview.

```sh
for variant in before after portrait; do
    dir="templates/preview-v13.1-phase5/$variant"
    python scripts/audio.py "$dir" --prepare
    PYTHONHASHSEED=0 python scripts/render.py "$dir" --draft --jobs 3
done
python scripts/audio.py templates/preview-v13.1-phase5/after
python scripts/audio.py templates/preview-v13.1-phase5/portrait
python templates/preview-v13.1-phase5/measure.py
```

[Workflow pengarahan efek](../../references/comic-effects.md)
