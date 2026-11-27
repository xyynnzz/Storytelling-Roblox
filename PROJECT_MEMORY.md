# Shared Project Memory

## Baseline V9.8

Checkpoint `9299870b884709a0ebb6711b1eeabd8d3693a69a` adalah dasar `main` saat pekerjaan V10 dimulai. Seluruh 55 file arsip GitHub Ready cocok byte demi byte. Kompilasi Python dan tes animasi V9.8 lulus.

## V10 Animation

- Branch `dev/v10-animation`. Implementasi dan showcase tersimpan di commit `91e6dc51d8ca4818eff1ad45b046a58e5f306bd1`.
- Aktifkan animasi V10 di tingkat proyek atau aktor. Smart Context Router mengarahkan perubahan layer, rig, dan arahan animasi ke modulnya masing-masing.
- Kompilasi Python, 9 tes V10, 306 pasangan motion V8, dan 162 render side view lulus. Semua 16 preset juga dirender dengan V10 dari tiga arah. Sebanyak 36 frame jalur lama cocok piksel demi piksel dengan baseline, dan sampel V10 berhasil dirender di 9 map game.
- Showcase membandingkan naskah yang sama pada 7 adegan dan 6 map dengan Dreams, Saka, Vanesa, Vi, Nuy, Mak, dan Key. MP4 H.264 1920 × 1080, 30 FPS, 945 frame, 31,5 detik lolos pemeriksaan metadata dan dekode penuh.
- Pijakan memakai tinggi dan lereng linier yang ditulis dalam adegan. Perubahan orientasi tetap diskret. Penempatan furnitur, perpindahan kepemilikan benda, dan titik kontak perlu cue manual. Rambut dan aksesori memakai gerak prosedural. Lip sync berbasis energi VO, dan showcase menggunakan dialog visual bisu.
- Tahap berikutnya adalah peninjauan showcase dan persetujuan pengguna sebelum merge.

## Roadmap

V11 kamera, V12 audio, V13 interaksi, V14 cuaca, V15 map dinamis, V16 AI director, V17 kontinuitas dan QC, V18 pipeline produksi.
