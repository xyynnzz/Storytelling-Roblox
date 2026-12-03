# Storytelling Roblox
V9.8 baseline: Python/Pillow/FFmpeg 2D block-style storytelling engine. See SKILL.md for production workflow and scripts/check_env.sh for environment checks. See PROJECT_MEMORY.md for roadmap and CONTEXT_ROUTER.md for module routing.

## V10 Animation

Aktifkan `"animasi": "v10"` di `proyek.json` untuk memakai layer gerak, gesture independen, pijakan, dan target tangan. Proyek lama mengikuti konfigurasi V9.8. Ikuti [Animation Director](SKILL.md#v10--animation-director) dan [format adegan](references/format-adegan.md#layer-animasi-v10).

[Showcase V9.8 dan V10](templates/showcase-v10/README.md) memakai naskah yang sama untuk kedua renderer. Perintah pengujian tersedia di bawah ini.

```sh
bash scripts/check_env.sh
python -m compileall -q scripts
python scripts/test_animation_v10.py
python scripts/test_motion_v8.py
python scripts/test_sideview_all.py
```

## V10.1 Interaction

Aktifkan `"interaksi": "v10.1"` untuk memakai tujuan adegan, pijakan otomatis, navigasi, duduk, dan kepemilikan benda antarpotongan. Baca [panduan Interaction Director](references/interaksi-v101.md) atau lihat [showcase V10.1](templates/showcase-v10.1/README.md).

```sh
python scripts/test_interactions_v101.py
```

## V11 Cinematic Camera Director PRO

Aktifkan `"kamera": "v11"` untuk menghasilkan timeline shot dari beat, genre, dialog, posisi, dan aktivitas. Proyek lama bisa tetap memakai kamera legacy. Baca [panduan V11](references/kamera-v11.md) dan lihat [showcase perbandingan](templates/showcase-v11/README.md).

```sh
python scripts/test_cinematic_v11.py
python scripts/render.py <proyek> --camera-timeline
```

### Advanced Audio Director PRO V12

Mode opsional `audio_mode: v12` menyiapkan dialog bersuara dan menghubungkan timeline 48 kHz dengan mulut, kamera V11, subtitle, foley dan mixing multibus. Produksi resmi memakai take pengguna dan Dialogue Production Sheet. eSpeak NG tersedia pada mode preview sementara. Lihat [panduan V12](references/audio-v12.md) dan [showcase V12](templates/showcase-v12/README.md).

### Advanced Physics & Interaction Director PRO MAX V13

Mode opt-in `physics_mode: v13` menambahkan simulasi body 2D, rencana aksi berdependensi, traversal Mountain Adventure, kursi dan kendaraan, audio material dan snapshot world state pada renderer Classic 2D. [Panduan V13](references/physics-v13.md) · [Showcase V13](templates/showcase-v13/README.md)

### V13.1 Visual & Animation Quality Overhaul

Phase 5 menambahkan `comic_fx` untuk efek komik berwaktu, attachment karakter, dan aksen audio. [Preview Bel Microwave](templates/preview-v13.1-phase5/README.md) · [Panduan efek](references/comic-effects.md)

Phase 1 menyediakan standar skala dunia opt-in melalui `world_scale: v13.1`. [Preview 12 detik](templates/preview-v13.1/README.md) · [Standar visual dan audit](references/visual-quality-v13.1.md)

Phase 2 menyediakan mode animasi opt-in `animasi: v13.1` untuk gait, kontak kaki, dan ekspresi. [Preview before–after 18 detik](templates/preview-v13.1-phase2/README.md)

Phase 3 menyediakan mode `interaction_quality: v13.1` untuk grip, dudukan, serah-terima benda, pintu, dan akses kabin. [Preview before–after 19,5 detik](templates/preview-v13.1-phase3/README.md)

Phase 5.1 menyediakan Character Creator dan registry lintas episode. [Undangan Desa](templates/preview-v13.1-phase5.1/README.md) · [Panduan](references/character-creator.md)

V13.1 Phase 7 menyatukan perbaikan visual dalam film pendek *Hadiah Menyusul*. [Film, perbandingan V13, dan QC](templates/showcase-v13.1/README.md)
