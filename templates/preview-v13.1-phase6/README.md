# Phase 6 — Piala Warung

Saka berlari mencari piala. Pak Darma mengarahkannya ke meja, lalu Vanesa memeriksa “piala” itu. Vi punya tanggapan sendiri ketika Saka mengumumkan kemenangannya.

- [Preview 1080p30](delivery/piala-warung.mp4) · [Perbandingan V11 dan Comic](delivery/comparison.mp4) · [Contact sheet](delivery/contact-sheet.jpg)
- [Timeline Comic](delivery/camera-timeline.json) · [Timeline V11](delivery/camera-timeline-v11.json) · [QC](delivery/qc.json) · [Benchmark](delivery/benchmark.json)

Kedua panel memakai naskah, blocking, karakter, aset, efek, dan timing yang sama. Gambar kiri memakai kamera V11. Gambar kanan memakai planner komik dan override split, panel wipe, serta freeze singkat. Audio pada perbandingan memakai mix yang sama. Produksi ini menggunakan suara demo lokal. Pak Darma berasal dari spesifikasi registry Phase 5.1 yang disematkan ke proyek agar render dapat diulang.

```sh
for version in before after; do
    dir="templates/preview-v13.1-phase6/$version"
    python scripts/audio.py "$dir" --prepare
    PYTHONHASHSEED=0 python scripts/render.py "$dir" --draft --jobs 3
done
python scripts/audio.py templates/preview-v13.1-phase6/after
```

[Pengarahan kamera dan override](../../references/comic-camera.md)

## Hasil QC

- Preview 28,5 detik, 855 frame, 1920 × 1080 pada 30 fps. Audio AAC stereo 48 kHz. Preview dan perbandingan lulus decode video dan audio penuh.
- Saya meninjau 11 frame hasil encode, termasuk tracking, kontak gelas, reaksi Vi, split, freeze, transisi panel, dan simbol Pak Darma. Audit numerik memeriksa 161 frame single-view dalam tiap rasio dan melaporkan 0 dari 285 kotak target di luar gambar per rasio. Sebelas sampel split per rasio dicatat terpisah. Sampel portrait menguji proyeksi dan penempatan target, dengan pengujian render unit untuk split.
- Timeline kamera komik berurutan pada clock 48 kHz. Kedua versi memiliki jendela dialog dan production events yang identik. V11 memakai 11 shot dan mode Comic memakai 12. Audit menandai hold pembuka 1,22 detik sebelum tracking.
- 91 uji regresi lulus. Sampel panel V11 dan Living Obby cocok dengan checkpoint `20b4805`.
- Render visual draft dengan tiga worker memakan 44,46 detik pada V11 dan 55,79 detik pada Comic. Split menggambar dua pandangan selama intervalnya.
- Audio demo pada −15,10 LUFS dan true peak AAC −1,06 dBTP. Pemeriksaan audio mencakup decode dan metrik. Playback auditori manual belum dilakukan.
