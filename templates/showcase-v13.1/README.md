# Hadiah Menyusul

Film komedi 53,9 detik. Saka buru-buru mengklaim kotak undian. Dreams, Mak, Nuy, Key, Vanesa, dan Vi ikut mencari tahu siapa pemiliknya.

- [Film V13.1 1080p30](delivery/hadiah-menyusul.mp4) · [V13 dan V13.1 berdampingan](delivery/comparison.mp4) · [Contact sheet](delivery/contact-sheet.jpg)
- [QC integrasi](delivery/qc.json) · [Benchmark](delivery/benchmark.json) · [Audio QC](delivery/audio-qc.json) · [Sampel frame portrait](delivery/portrait-samples.jpg)
- [Timeline kamera](delivery/camera-timeline.json) · [Timeline efek](delivery/comic-timeline.json) · [Snapshot dunia](delivery/world-state.json)
- [Subtitle SRT](delivery/subtitles.srt) · [Dialogue Production Sheet](delivery/dialogue-production-sheet.csv)

V13 diambil dari checkpoint `a8d12338`. Kedua versi memakai blocking, naskah, durasi, 16 aset dialog demo yang sama, resolusi, dan jumlah worker yang sama. V13 memakai kamera V11. V13.1 memakai planner Comic dan transisi panel, sehingga sudut kamera bisa berbeda. Perbandingan memakai satu mix audio V13.1. Meja memakai ukuran yang sama pada kedua versi untuk menjaga posisi awal kotak.

Para tokoh memakai desain asli. Kotak berpindah dari Saka ke Nuy, ikut ke adegan berikutnya, lalu berpindah ke Vi. Lembar rekaman mencantumkan VO resmi yang perlu disediakan pengguna. Film tinjauan memakai eSpeak NG lokal dan lip-sync berbasis energi. Musik, foley, ambience, dan SFX disiapkan Audio Director.

## Ulangi render

Sediakan Python, Pillow, NumPy, FFmpeg, dan eSpeak NG dari lingkungan produksi. Untuk V13.1

```sh
project=templates/showcase-v13.1/after
python scripts/audio.py "$project" --prepare
PYTHONHASHSEED=0 python scripts/render.py "$project" --jobs 3
python scripts/audio.py "$project"
```

Untuk V13, jalankan skrip `audio.py --prepare` dan `render.py --jobs 3` dari checkout `a8d12338` terhadap direktori absolut `before`. Jalankan `python templates/showcase-v13.1/measure.py` setelah output kedua proyek tersedia.

[Standar visual dan riwayat fase](../../references/visual-quality-v13.1.md)

## Cakupan QC

- Kompilasi Python dan 92 regresi mencakup animator, rig siku, interaksi, kamera, audio, efek, dan Character Registry. Pemeriksaan tambahan mencakup 306 pasang gerak, 162 render rig, satu frame dari 26 map yang terdaftar, serta frame dan event terpilih pada dua proyek lama.
- Audit memakai rentang shot dan event pada clock master 48 kHz, snapshot kepemilikan di batas adegan, dan sampel kotak subjek dalam frame. Pemeriksaan visual meninjau pose, tapak, genggaman, reaksi, serta simbol dan subtitle pada contact sheet hasil encode. Sampel portrait memeriksa tiga frame.
- Benchmark utama mengukur waktu dinding render video bisu dengan 1.617 frame, tiga worker, dan supersampling 2×. Angka RSS berasal dari run terpisah yang mengompilasi film dan merender enam frame 1080p dalam satu proses Python. Hasil itu menunjukkan penggunaan per proses untuk sampel tersebut.
- Audio diperiksa melalui decode, timeline, loudness dan true peak. Pendengaran manual sepanjang film belum dilakukan.
