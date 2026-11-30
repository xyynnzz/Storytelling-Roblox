# Phase 5.1 — Undangan Desa

Showcase 23,9 detik menampilkan Pak Darma, Mbah Sari, Rian, dan Bu Rina bersama Saka, Nuy, Dreams, dan Vanesa. Suara bersifat demo sementara. [MP4](delivery/undangan-desa.mp4) · [Contact sheet](delivery/showcase-sheet.jpg) · [Subtitle](delivery/subtitles.srt)

- [Pak Darma](delivery/CHR_KALONGAWI_PAK_DARMA_001.jpg) · [Mbah Sari](delivery/CHR_KALONGAWI_MBAH_SARI_001.jpg) · [Rian](delivery/CHR_KALONGAWI_RIAN_001.jpg) · [Bu Rina](delivery/CHR_KALONGAWI_BU_RINA_001.jpg)
- [Animasi Pak Darma](delivery/CHR_KALONGAWI_PAK_DARMA_001-motion.mp4) · [Animasi Mbah Sari](delivery/CHR_KALONGAWI_MBAH_SARI_001-motion.mp4) · [Animasi Rian](delivery/CHR_KALONGAWI_RIAN_001-motion.mp4) · [Animasi Bu Rina](delivery/CHR_KALONGAWI_BU_RINA_001-motion.mp4)
- [Dialogue Production Sheet](delivery/dialogue-production-sheet.csv) · [Outfit Episode B](delivery/episode-b-outfits.jpg)
- [Registry dan manifest](characters/) · [Episode A](episode-a/) · [Episode B](episode-b/) · [Bukti kontinuitas](delivery/episode-continuity.json) · [Laporan QC](delivery/qc.md) · [Benchmark](delivery/benchmark.json)

Episode A membuat empat karakter. Episode B mengompilasi naskah lain dalam proses Python terpisah dengan alias Pak Kades dan Kepala Desa. Hasilnya memakai Character ID yang sama. Outfit formal memiliki slot gambar sendiri di proyek namun tetap memakai identitas visual, rig, Character ID dan profil suara yang sama. Pak Camat hanya disebut sehingga tidak mendapat aset.

Untuk mengulang tes, buat registry baru dan kompilasi kedua `*.story.json` dalam urutan A lalu B. Gunakan `audio.py --prepare`, `render.py --draft`, lalu `audio.py` untuk membuat film. [Panduan Character Creator](../../references/character-creator.md)
