# Preview Phase 1 V13.1

Empat potongan masing-masing tiga detik. Kamera, blocking awal, resolusi dan durasi sama untuk kedua mode. Nuy memakai tinggi dudukan berdasarkan ukuran kursi pada masing-masing versi. Skor prosedural V12 digunakan sebagai audio perbandingan. Preview ini berfokus pada skala dan tidak memuat dialog.

- [Preview 1080p30](delivery/phase-1.mp4)
- [Perbandingan video](delivery/before-after.mp4)
- [Contact sheet sebelum–sesudah](delivery/contact-sheet.jpg)
- [Audit 14 frame V13](delivery/v13-audit-contact-sheet.jpg)
- [Pemeriksaan kursi pengemudi](delivery/vehicle-seat-check.jpg)
- [Benchmark](delivery/benchmark.json) · [Standar visual dan audit](../../references/visual-quality-v13.1.md)

## Render ulang

```sh
for v in before after; do
  python scripts/audio.py "templates/preview-v13.1/$v" --prepare
  PYTHONHASHSEED=0 python scripts/render.py "templates/preview-v13.1/$v" --draft --jobs 3
done
python scripts/audio.py templates/preview-v13.1/after
```

Kedua klip diperiksa lewat dekode penuh dan contact sheet. Frame kabin diperiksa secara terpisah. Draft quality memakai `--draft`; supersampling final memakai perintah yang sama tanpa opsi tersebut.
