# Showcase V13 Advanced Physics & Interaction Director PRO MAX

Preview 126 detik dengan tujuh karakter utama, 14 klip dialog demo eSpeak NG dan soundtrack prosedural. Suara sintetis berstatus sementara. Film 1920 × 1080 pada 30 FPS memakai AAC stereo 48 kHz.

| Mulai | Adegan | Aksi yang diuji |
|---|---|---|
| 00:00 | Lobi | Hindari peti, lane paralel dan NPC berjadwal |
| 00:18 | Kafe | Kursi digeser, gelas diambil dan diserahkan, duduk dan berdiri |
| 00:36 | Mountain Adventure | Tangga, lima lompatan, pijakan batu dan jembatan |
| 00:54 | Kota dan kendaraan | Naik, kursi penumpang, jalur kendaraan dan turun |
| 01:12 | Bola | Pelepasan, pantulan, putaran, gesekan dan tidur |
| 01:30 | Rumah | Pintu proyeksi 2D, buku di rak, duduk dan berdiri |
| 01:48 | Penutup | Posisi dan putaran bola diteruskan pada map yang sama |

- [Showcase preview MP4](delivery/showcase-preview.mp4) · [Contact sheet](delivery/contact-sheet.jpg) · [Sampel 9:16](delivery/portrait.mp4)
- [Master WAV](delivery/master.wav) · [Subtitle SRT](delivery/subtitles.srt) · [Timeline audio](delivery/audio_master_timeline.json)
- [Timeline fisika](delivery/physics_timeline.json) · [Rencana aksi](delivery/action_plan.json) · [Peristiwa fisik](delivery/physical_events.json) · [Snapshot dunia](delivery/world_state.json)
- [Perbandingan V12–V13](delivery/comparison.mp4) · [Benchmark](delivery/benchmark.json) · [Laporan QC](delivery/quality_report.json) · [Laporan audio](delivery/audio_quality_report.json)

## Produksi ulang

Jalankan dari root repositori dengan eSpeak NG, Python 3.11+, Pillow, NumPy, dan FFmpeg. Gunakan `PYTHONHASHSEED=0` untuk menyamakan variasi visual lama saat render ulang.

```sh
python scripts/audio.py templates/showcase-v13 --prepare --jobs 2
PYTHONHASHSEED=0 python scripts/render.py templates/showcase-v13 --stills auto --draft
PYTHONHASHSEED=0 python scripts/render.py templates/showcase-v13 --draft --jobs 3
PYTHONHASHSEED=0 python scripts/audio.py templates/showcase-v13
PYTHONHASHSEED=0 python scripts/quality_v13.py templates/showcase-v13 /tmp/v13-quality.json
```

Perbandingan menggunakan adegan lobi 12 detik dengan blocking, durasi, resolusi dan jumlah worker yang sama. Body bola memakai mode legacy statis pada V12 dan mode aktif pada V13. Ini satu pengamatan per versi. Benchmark showcase penuh mencatat render yang dilanjutkan dari cache dan perbaikan pada adegan kendaraan dan rumah.

Mutu tangan dan kaki dinilai dari koordinat rig atau posisi body yang dipilih, sehingga nilai tersebut terikat pada sampel dan staging showcase. Contact sheet dan frame 9:16 diperiksa secara visual. Audio ditinjau melalui laporan sinyal, event timeline, dan dekode. Pengukuran dengar dan ground truth alignment Bahasa Indonesia masih terbuka. [Batas implementasi V13](../../references/physics-v13.md#batas-cakupan-dan-qc)
