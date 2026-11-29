# Phase 3 — Interaction Quality Correction

Preview 19,5 detik memakai tiga kamera tetap. Kedua panel memakai desain karakter, skala R2, renderer, kamera dan mode animasi Phase 2 yang sama. Panel Phase 2 mengubah urutan beberapa cue cafe agar sesuai dengan batasan baseline `5ac881b`. Saka mengambil gelas sebelum duduk dan memberikannya setelah berdiri. Panel Phase 3 menampilkan kedua interaksi itu sambil duduk.

- [Before–after berdampingan](delivery/comparison.mp4) · [Preview Phase 3 1080p30](delivery/phase-3-preview.mp4)
- [Contact sheet](delivery/contact-sheet.jpg) · [Metrik kontak dan sinkronisasi](delivery/interaction-measurements.json) · [Benchmark](delivery/benchmark.json)
- [Panduan pementasan dan anchor](../../references/visual-quality-v13.1.md#phase-3)

| Waktu | Adegan |
| --- | --- |
| 00:00–00:10,50 | Saka mendekati meja, menarik kursi, duduk, mengambil gelas, minum, menyerahkan gelas dan berdiri. Vanesa menerima dan meletakkan gelas. |
| 00:10,50–00:13,50 | Nuy menyentuh gagang, membuka pintu dan melewati jalur pintu. |
| 00:13,50–00:19,50 | Dreams mendekati mobil, membuka pintu, masuk, duduk, lalu membuka pintu dan turun. |

Preview tanpa dialog. Musik, ambience dan foley berasal dari Audio Director V12. Kedua panel video perbandingan memakai satu mix Phase 3.

Metrik memakai titik rig dalam unit dunia, dengan presisi enam desimal. Pengukuran lantai mencakup fase menurunkan dan menaikkan tubuh, dan pengukuran pinggul mencakup duduk setelah tubuh mencapai dudukan. Attachment diukur dari argumen transform gambar prop selama prop dipegang. Perubahan posisi dari pickup, handoff, dan place diukur pada sampel perpindahan ledger. Pengukuran terbatas pada pementasan ini. Pemeriksaan visual memakai frame hasil encode. Kedua file video diuji dengan decode penuh.

```sh
for version in before after; do
    dir="templates/preview-v13.1-phase3/$version"
    python scripts/audio.py "$dir" --prepare
    PYTHONHASHSEED=0 python scripts/render.py "$dir" --draft --jobs 3
    python scripts/audio.py "$dir"
done
python templates/preview-v13.1-phase3/measure.py
```
