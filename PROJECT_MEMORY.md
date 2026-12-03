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
- PR #2 sudah di-merge ke `main` pada `79d941fa9d1e1712ff82b6aaace1ba7f87726e2e`.

## V11 Cinematic Camera Director PRO

- Branch `dev/v11-cinematic-camera`, commit implementasi `e980b971ee5a17c3fbac2a5bf10fff4f7eba857a`. Checkpoint sebelum perubahan `checkpoint/v10.1-before-v11` menunjuk merge `79d941f`.
- Aktifkan `kamera: v11` untuk 18 tipe shot, gerakan sinematik, framing adaptif, liputan dialog, strata depth, transisi, koreksi edit, dan ekspor timeline. Mode legacy tetap tersedia. Desain 16 karakter dan aset dunia dipertahankan.
- Kompilasi Python, 13 tes V11, 10 tes V10.1, 9 tes V10, 306 pasangan gerak, dan 162 render tampak samping lulus. Dua rasio merender 26 map. Sampel 1080 × 1920 pada 30 FPS lolos dekode. Sebanyak 92 frame dan empat daftar cue audio proyek lama identik dengan checkpoint.
- Showcase 70 detik, 23 shot, 2.100 frame 1080p30, H.264 dan AAC lolos dekode penuh. Contact sheet dan frame edit diperiksa visual. Musik dan efek suara bawaan dipakai bersama balon dialog.
- Benchmark draf tiga pekerja mengukur V10.1 101.17 detik dan 1218.3 MiB, lalu V11 166.50 detik dan 1230.9 MiB. RSS adalah agregat puncak sampel proses renderer, pekerja, dan encoder.
- Batasan meliputi estimasi siluet, depth dan sudut perspektif simulasi 2D, serta deteksi pembicara dari cue. Rencana V12 adalah menyatukan timestamp dialog dan narasi dengan track pembicara serta mixer audio per adegan.
- PR #3 merged into main at `abf5139d2be8ed8c6ce317eddda2e1a2a137d2a9`. The `checkpoint/v11-before-v12` branch points to this commit.

## V12 Advanced Audio Director PRO

- Work on `dev/v12-audio-director`. V12 uses `audio_mode: v12`, project audio settings, and a 48 kHz integer sample clock. Read the relevant Smart Context Router rows before working on V12.
- The seven main characters have provisional local TTS identities. Zen Dian is audio-only. The V12 showcase demonstrates voiced dialogues, energy fallback and V11 camera integration.
- External alignment can drive phonemes, manual visemes and word subtitles. Paid provider endpoints were not exercised. Report visual inspection and listening checks separately.

### Kebijakan VO resmi

- Seluruh rekaman karakter resmi diproduksi pengguna. V12 memakai `official` secara bawaan, mengekspor Dialogue Production Sheet CSV/JSON, dan melaporkan `awaiting_voiceover` sampai take lengkap.
- Pencocokan memakai Scene ID, Character ID, dan Dialogue ID. Durasi aktual memperbarui jadwal dialog, lip-sync, subtitle, ekspresi, kamera dan cue animasi terjangkar. Pertahankan durasi rekaman, pitch, tempo, dan karakteristik sumber. Pemrosesan tambahan memerlukan persetujuan pengguna.
- TTS eSpeak lokal hanya untuk `voiceover_mode: preview`. Showcase 100 detik yang ada merupakan preview sementara. Draft PR #4 menunggu persetujuan pengguna sebelum merge.

### Kebijakan permanen audio pendukung

- Satu-satunya audio yang diminta kepada pengguna adalah take VO dialog karakter. Serahkan Dialogue Production Sheet sebagai handoff rekaman. Director menyiapkan soundtrack, SFX sinematik dan komedi, foley dan langkah, ambience, efek cuaca, audio spasial, transisi, ducking, mixing, dan mastering.
- Buat atau pilih aset sesuai naskah, genre, lokasi, emosi, dan kejadian. Catat sumber dan lisensi aset eksternal. Jika aset belum tersedia, gunakan audio prosedural atau generator yang tersedia dan diizinkan. Susun soundtrack per film dengan variasi yang sesuai cerita.
- Mixer V12 memakai variasi aransemen deterministik dari cerita, mengikuti cuaca pada adegan, dan mencatat fallback prosedural untuk berkas cue yang hilang atau tanpa lisensi. Jalur VO resmi, preview, dan legacy tetap tersedia.

## V13 Advanced Physics & Interaction Director PRO MAX

- PR #4 V12 merged ke main pada `4b1d43dc41e3aee15a640c0e81cb45f05b5e1776`. Branch `checkpoint/v12-before-v13` menunjuk commit tersebut.
- Mode V13 opt-in memakai 120 Hz untuk body benda, perencana aksi berdependensi, serta event pada jam audio 48 kHz. Aset dan renderer lama dipakai kembali.
- Showcase V13 memakai audio demo lokal yang berstatus preview dan fallback energi. VO resmi tetap disediakan pengguna.

## V13.1 Visual & Animation Quality Overhaul

- Phase 1 dari `a8d12338`, checkpoint `checkpoint/v13-before-v13.1`. Draft PR #5 V13 masih terbuka.
- Preview 12 detik memakai skala opt-in `world_scale: v13.1`, kamera tetap dan pementasan yang sama untuk setiap perbandingan. Standar dimensi, audit 14 frame dan pemeriksaan kabin tersimpan pada dokumentasi V13.1.
- Phase 1 R2 berangkat dari `4dfed52`. Mode `world_scale: v13.1-r2` memakai dua jalur perspektif NPC, profil pagar/bangku/pohon, serta anchor lantai dan kabin. Perbandingan V13, R1 dan R2 tersedia di `templates/preview-v13.1-r2/`.
- Phase 1 R2 disetujui pada checkpoint `da0ef2f`. Phase 2 menambahkan mode opt-in `animasi: v13.1` dengan tapak kaki terkunci selama fase tumpu, transisi gait, serta ekspresi pembicara dan pendengar. Preview dan hasil pengukuran ada di `templates/preview-v13.1-phase2/`.
- Phase 2 disetujui pada checkpoint `5ac881b`. Lima klip demo Phase 2 memakai eSpeak NG dan alignment energi.
- Phase 3 memakai `interaction_quality: v13.1` untuk pose kontak, duduk, interaksi gelas, penarikan furnitur, engsel dan akses kabin. Preview cafe, pintu dan mobil serta metrik rig ada di `templates/preview-v13.1-phase3/`. Kebijakan VO V12 tetap berlaku. Phase 4 dilewati atas keputusan pengguna.

## Roadmap

V11 kamera, V12 audio, V13 interaksi, V14 cuaca, V15 map dinamis, V16 AI director, V17 kontinuitas dan QC, V18 pipeline produksi.

- Phase 3 R2 berangkat dari `c60227a`. Perbaikan siku memakai engsel lokal dengan pole sesuai tampak dan batas fleksi 145°. Diagnosis dan preview bersih, skeleton, serta before–after ada di `templates/preview-v13.1-phase3-r2/`.

- Phase 5 dari `8a37e21` mengganti Lighting, Shadow & Depth dengan Comic Visual Effects & Scene Enhancement. Mode `comic_fx` memakai cue visual dan audio pada clock master 48 kHz. Preview, katalog, timeline, skema, dan QC ada di `templates/preview-v13.1-phase5/`. Kebijakan VO resmi V12 berlaku.

- Phase 5 disetujui pada `4af53ff`. Phase 5.1 memakai identitas karakter lintas episode, manifest berversi, outfit, dan integrasi VO V12. [Showcase dan registry](templates/preview-v13.1-phase5.1/README.md).

- Phase 5.1 disetujui pada `20b4805`. Phase 6 memperluas kamera V11 dengan mode `comic`, pemilihan shot berdasarkan dialog, efek dan kontak, serta freeze, split dan panel wipe. Preview `Piala Warung` ada di `templates/preview-v13.1-phase6/`. Phase 6 disetujui pada `b62d3d9`.

- Phase 7 menyatukan skala R2, animasi, interaksi, efek komik, kamera, dan Audio Director dalam `Hadiah Menyusul`. Perbandingan memakai V13 `a8d12338`. Artifact dan QC ada di `templates/showcase-v13.1/`. Suara demo bersifat sementara. Showcase menunggu persetujuan sebelum merge.
