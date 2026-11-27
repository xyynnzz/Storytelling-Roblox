# Shared Project Memory

## Baseline V9.8

Checkpoint `9299870b884709a0ebb6711b1eeabd8d3693a69a` adalah dasar `main` saat pekerjaan V10 dimulai. Seluruh 55 file arsip GitHub Ready cocok byte demi byte. Kompilasi Python dan tes animasi V9.8 lulus.

## V10 Animation

- Branch `dev/v10-animation`. Implementasi dan showcase tersimpan di commit `91e6dc51d8ca4818eff1ad45b046a58e5f306bd1`.
- Aktifkan animasi V10 di tingkat proyek atau aktor. Smart Context Router mengarahkan perubahan layer, rig, dan arahan animasi ke modulnya masing-masing.
- Kompilasi Python, 9 tes V10, 306 pasangan motion V8, dan 162 render side view lulus. Semua 16 preset juga dirender dengan V10 dari tiga arah. Sebanyak 36 frame jalur lama cocok piksel demi piksel dengan baseline, dan sampel V10 berhasil dirender di 9 map game.
- Showcase membandingkan naskah yang sama pada 7 adegan dan 6 map dengan Dreams, Saka, Vanesa, Vi, Nuy, Mak, dan Key. MP4 H.264 1920 × 1080, 30 FPS, 945 frame, 31,5 detik lolos pemeriksaan metadata dan dekode penuh.
- Pijakan memakai tinggi dan lereng linier yang ditulis dalam adegan. Perubahan orientasi tetap diskret. Penempatan furnitur, perpindahan kepemilikan benda, dan titik kontak perlu cue manual. Rambut dan aksesori memakai gerak prosedural. Lip sync berbasis energi VO, dan showcase menggunakan dialog visual bisu.
- PR #1 sudah di-merge ke `main` pada `5eb756937097b6bb3506041c5c462898b4a307b6`.

## V10.1 Interaction

- Branch `dev/v10.1-interaction`. Implementasi, skema, tes, dan showcase berada di commit `94697831648fe44b33e42ccfa065389f5f636831`.
- Interaction Director menerjemahkan cue tujuan menjadi jalur, alignment kursi, pose, titik genggam, dan kepemilikan antarpotongan. Pijakan otomatis mengikuti data Mountain Obby atau bidang map datar. Tokoh, aset, dan kode penggambar dunia dipertahankan.
- Kompilasi Python, 10 tes V10.1, 9 tes V10, 306 pasangan gerak, dan 162 render side view lulus. Sebanyak 64 frame dan daftar cue audio dari tiga proyek V9.8/V10 identik terhadap main awal.
- Showcase tujuh adegan berdurasi 51,5 detik pada 1920 × 1080, 30 FPS dan 1.545 frame. Dekode penuh H.264 dan AAC lulus. Frame kontak, pijakan, duduk, dan putaran diperiksa visual. Musik dan efek suara bawaan dipakai karena rekaman dialog tidak tersedia.
- Batasan mencakup geometri 2D, rintangan statis, tangga tersambung, dan pemeriksaan tabrakan antaraktor saat kompilasi. Kendaraan dan NPC latar bergerak tidak direncanakan ulang. Panel komik tidak mempromosikan perubahan ledger. Interaksi kompleks dan kontak kustom masih bisa memakai override.
- Tahap berikutnya adalah review showcase V10.1 dan persetujuan sebelum merge.

## Roadmap

V11 kamera, V12 audio, V13 interaksi, V14 cuaca, V15 map dinamis, V16 AI director, V17 kontinuitas dan QC, V18 pipeline produksi.
