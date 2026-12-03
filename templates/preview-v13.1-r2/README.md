# Phase 1 R2 — Preview skala dunia

Perbandingan 14 detik memakai kamera, posisi awal, urutan aksi, dan durasi yang sama untuk mode V13, R1, dan R2. Gerak masuk, duduk, dan turun mengikuti implementasi masing-masing mode. R2 memakai soundtrack prosedural bersama tanpa dialog.

- [Perbandingan tiga versi](delivery/comparison.mp4) · [Preview R2 1080p30](delivery/phase-1-r2.mp4)
- [Contact sheet tiga versi](delivery/contact-sheet.jpg) · [Urutan masuk, duduk dan turun](delivery/vehicle-sequence.jpg)
- [Benchmark](delivery/benchmark.json) · [Standar visual](../../references/visual-quality-v13.1.md#phase-1-r2)

Pada 0–6 detik Saka mendekati mobil, masuk, duduk di kursi pengemudi, dan turun. Setelah itu, Vanesa berada di depan rumah dan pagar, Nuy duduk di dekat meja, lalu Key dan Bayu terlihat bersama NPC ambien.

```sh
for v in v13 r1 r2; do
    dir="templates/preview-v13.1-r2/$v"
    python scripts/audio.py "$dir" --prepare
    PYTHONHASHSEED=0 python scripts/render.py "$dir" --draft --jobs 3
done
python scripts/audio.py templates/preview-v13.1-r2/r2
```

`4dfed52` adalah checkpoint Phase 1 R1. Ketiga render memakai kode yang sama dan pemilihan mode yang berbeda. Mode legacy dan R1 dipakai untuk membandingkan skala tanpa mengganti kamera. Preview R2 tetap menunggu persetujuan sebelum fase animasi dimulai.
