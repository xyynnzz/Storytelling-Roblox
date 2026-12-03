# Phase 2 — Character Animation Polish

Preview 18 detik untuk Dreams, Saka, Vanesa, Vi, Nuy, Mak, dan Key. Kedua panel memakai skala Phase 1 R2 dari `da0ef2f`, kamera terkunci pada tiap adegan, serta pementasan dan dialog yang sama. Panel kiri memakai animasi V10 dan panel kanan memakai animasi Phase 2.

- [Before–after berdampingan](delivery/comparison.mp4) · [Preview Phase 2 1080p30](delivery/phase-2-preview.mp4)
- [Contact sheet](delivery/contact-sheet.jpg) · [Urutan langkah](delivery/gait-sequence.jpg) · [Subtitle SRT](delivery/subtitles.srt)
- [Pengukuran kaki dan sinkronisasi foley](delivery/animation-measurements.json) · [Benchmark render](delivery/benchmark.json)

Detik 0–6 memperlihatkan Saka mulai berjalan, berlari, berhenti, dan menoleh bersama Dreams. Detik 6–12 memperlihatkan Vi, Vanesa, dan Nuy bicara dan menyimak. Detik 12–18 memperlihatkan Key melompat, mendarat, dan ditanggapi Mak.

Pemeriksaan visual pada frame hasil encode mencakup langkah, pengereman, putaran, pose dialog, dan pendaratan. Pengukuran antarframe kaki tumpu Saka selama 0,70–4,67 detik menghasilkan P95 7,56 unit dunia pada baseline dan 0,00 pada Phase 2. Angka tersebut mengukur titik kendali rig pada jalur ini. Seluruh 13 cue foley langkah Phase 2 cocok dengan kontak kaki hingga sampel audio 48 kHz. Benchmark render visual draft dengan tiga worker menghasilkan 21,06 detik dan 1068,14 MiB RSS puncak sebelum polish, serta 21,38 detik dan 1055,31 MiB sesudah polish.

Dialog menggunakan lima klip demo eSpeak NG dengan lip-sync berbasis energi. Workflow produksi resmi memakai VO pengguna.

Untuk merender kedua versi, sediakan FFmpeg dan eSpeak NG pada PATH atau atur `STORYTELLING_ESPEAK` ke executable lokal.

```sh
for version in before after; do
    dir="templates/preview-v13.1-phase2/$version"
    python scripts/audio.py "$dir" --prepare
    PYTHONHASHSEED=0 python scripts/render.py "$dir" --draft --jobs 3
    python scripts/audio.py "$dir"
done
```
