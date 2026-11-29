# Pemeriksaan kualitas Phase 5

## Pemeriksaan visual

Contact sheet memakai frame hasil encode dari enam adegan before–after. Pemeriksaan mencakup garis dan debu di belakang pelari, simbol di luar wajah, jeda Vi setelah sindiran, perubahan tampilan saat kamera V11 berpindah shot, dan typography pendaratan. Sampel portrait memeriksa figur, simbol, dan keterbacaan subtitle pada layout 9:16. Desain avatar, rig, skala dan map berasal dari checkpoint Phase 3 R2.

## Pemeriksaan otomatis

- Katalog dirender pada dua fase animasi berbeda. Pengulangan frame pada waktu sama menghasilkan gambar identik.
- Kotak efek front layer yang lolos penempatan diperiksa terhadap batas kepala dan kotak subtitle V12. Pengukuran memakai sampel frame, dengan laporan terpisah untuk landscape dan portrait.
- Cue SFX dihubungkan ke ID efek. Galat dihitung dari timestamp cue pada clock 48 kHz. Beberapa efek fisik memakai foley V13 yang sudah ada. Opacity diramp, sehingga awal cue pada timeline mendahului puncak visual.
- Decode FFmpeg mencakup preview utama, perbandingan, dan sampel 9:16. Audio juga diperiksa lewat pengukuran loudness, true peak, dan clipping. Pemeriksaan dengar manual belum dilakukan.
- Frame dan event terpilih untuk mode perbandingan dan Living Obby cocok dengan `8a37e21`. Benchmark mencatat waktu dinding dari satu render dingin per versi dengan tiga worker. Angkanya merangkum pengukuran sesi ini.

[Contact sheet](contact-sheet.jpg) · [Layout](layout-qc.json) · [Audio](audio-sync.json) · [Benchmark](benchmark.json)
