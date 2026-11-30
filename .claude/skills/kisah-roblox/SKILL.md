---
name: kisah-roblox
description: Bantu menulis, memproduksi, dan mengembangkan film Animated Comic di repositori Storytelling Roblox. Pakai untuk naskah, cast lintas episode, animasi, interaksi, efek komik, kamera, VO, render, QC, dan pengecekan GitHub proyek.
---

# Kisah Roblox

Gunakan skill ini untuk mengerjakan permintaan yang diberikan melalui `/kisah-roblox` atau pekerjaan terkait Storytelling Roblox.

## Buka proyek

1. Temukan root checkout dengan `git rev-parse --show-toplevel`. Cocokkan remote dengan `xyynnzz/Storytelling-Roblox` dan lihat status kerja dengan `git status -sb`.
2. Baca `CLAUDE.md`, `CONTEXT_ROUTER.md`, dan bagian terbaru `PROJECT_MEMORY.md`. Pakai baris router yang sesuai untuk membaca bagian `SKILL.md` utama serta file produksi yang relevan.
3. Untuk V13.1, branch kerja adalah `dev/v13.1-visual-overhaul`. Checkpoint film *Hadiah Menyusul* adalah `9ed66aed53955a227808e4b7ae0b21b622d514cb`. Untuk status GitHub terkini, pakai `gh pr view 6 --repo xyynnzz/Storytelling-Roblox`.
4. Jika checkout atau autentikasi belum tersedia, ikuti [panduan penyambungan GitHub](README.md). Gunakan `gh auth status` untuk memeriksa sesi. Login dilakukan pengguna di browser dari terminal mereka. Simpan autentikasi melalui GitHub CLI.

## Produksi cerita

- Susun adegan dari tujuan, aksi, reaksi, dan penutup cerita. Ikuti gaya Animated Comic Roblox Classic 2D serta desain dan map yang sudah disetujui.
- Gunakan Character Registry untuk alias, Character ID, dan outfit lintas episode. Daftarkan karakter baru yang benar-benar tampil. Pertahankan identitas karakter lama.
- Pakai rig dan mode adegan yang sesuai dengan baseline. Gunakan efek komik dan kamera untuk membantu penonton membaca cerita. Periksa pegangan, arah hadap, kesinambungan benda, framing, dan subtitle.
- VO resmi berasal dari pengguna. Buat Dialogue Production Sheet dengan V12. Engine mengurus soundtrack, ambience, foley, SFX, ducking, dan mastering. Tandai TTS lokal atau subtitle sebagai preview sementara bila VO resmi belum tersedia.
- Gunakan preview pendek dan targeted render untuk penyesuaian. Periksa frame hasil encode dan jalankan regresi yang relevan. Laporkan hasil render, tes, pemeriksaan visual, dan batas verifikasi audio.

## Perintah produksi dari root repo

```sh
project=templates/showcase-v13.1/after
python scripts/audio.py "$project" --production-sheet
python scripts/audio.py "$project" --prepare
python scripts/render.py "$project" --draft --jobs 3
python scripts/audio.py "$project"
```

Path di atas menunjuk ke showcase demo yang sudah dikonfigurasi. Untuk proyek resmi, gunakan direktori produksinya dan lanjutkan render setelah take VO siap. Jika hasil prepare adalah `awaiting_voiceover`, berikan lembar dialog dan laporkan statusnya.

## Kerja di GitHub

Gunakan `gh pr view` untuk membaca PR, `git diff` untuk meninjau perubahan, dan laporkan branch serta checkpoint yang benar-benar dipakai. Pertahankan perubahan lokal milik pengguna. Commit, push, pembukaan PR, dan merge mengikuti permintaan pengguna. Merge membutuhkan persetujuan eksplisit untuk PR yang dimaksud.
