# Phase 3 R2 — Diagnostik siku

Saka, Dreams, dan Vanesa memperagakan gerak tangan selama 14 detik pada dua bidang kamera tetap. Ketiga versi memakai cue, desain, skala, tata letak, dan kamera diagnostik yang sama.

- [Perbandingan Phase 3 dan Phase 3 R2](delivery/comparison.mp4)
- [Render bersih 1080p30](delivery/clean.mp4) · [Overlay skeleton 1080p30](delivery/skeleton.mp4)
- [Contact sheet sebelum, sesudah, dan skeleton](delivery/contact-sheet.jpg) · [Pengukuran rig](delivery/rig-measurements.json)

Detik 0–6,1 memuat gerakan lurus, tekuk, sentuh kepala, kedua tangan, serta putar depan–profil. Detik 6,1–14 memuat pengambilan gelas, minum menghadap kanan dan kiri, serta serah-terima balik. Overlay menunjukkan bahu, siku, dan pergelangan dari titik yang dipakai renderer. Biru menandai tangan kiri, oranye tangan kanan, tanda silang kuning target IK, dan angka menunjukkan derajat fleksi.

Pengukuran menelusuri 10.080 sampel lengan pada 120 Hz. Sebelum koreksi, seluruh 1.123 sampel kontak profil dengan bobot IK penuh memakai sisi tekukan yang terbalik. Sesudah koreksi jumlahnya 0. Pada sampel ini, galat panjang tulang dalam koordinat lokal dan galat kontak terjadwal tercatat 0 pada presisi laporan. Proyeksi selama putaran dapat tampak memendek seperti halnya lengan yang terlihat menyudut terhadap kamera. Pengukuran numerik memeriksa rig. Contact sheet menunjukkan pose dan sambungan pakaian yang terlihat dalam frame hasil encode.

Preview memakai mix musik, ambience, dan foley V12 yang sama untuk ketiga versi. Tidak ada dialog. Pemeriksaan audio memakai decode.

```sh
for variant in before after debug; do
    dir="templates/preview-v13.1-phase3-r2/$variant"
    python scripts/audio.py "$dir" --prepare
    PYTHONHASHSEED=0 python scripts/render.py "$dir" --draft --jobs 3 --ulang
done
python scripts/audio.py templates/preview-v13.1-phase3-r2/after
python templates/preview-v13.1-phase3-r2/measure.py
```

[Audit akar masalah dan aturan rig](../../references/visual-quality-v13.1.md#phase-3-r2)
