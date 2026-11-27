# Gaya "Living Screencast" (mode opsional)

Dipakai **hanya bila user meminta** video demo/penjelasan sebuah produk, aplikasi, atau situs (bukan cerita avatar). Gaya ini terpisah dari dunia blok: jangan dicampur dengan tokoh, latar, atau musik cerita kecuali user minta.

## Prinsip
- **Antarmuka dibangun ulang di HTML + CSS** dengan teks asli, font asli, dan warna asli produk. **Claude tidak memakai screenshot** sebagai pengganti UI. Pengecualian: screenshot/video yang user sendiri lampirkan untuk disisipkan lewat `media[]` (lihat `format-adegan.md`).
- **Jangan menampilkan fitur yang tidak dimiliki produk.** Semua tombol, menu, angka, dan teks harus berasal dari bahan yang diberikan user atau dari sumber resmi produk. Bila tidak yakin, tanya satu kali atau lewati.
- Jangan menggambar logo/merek resmi bila bukan milik user; pakai wordmark teks polos atau tanya dulu.

## Kursor dan aksi
| hal | aturan |
|---|---|
| gerak kursor | kurva easing halus, **20–30 frame** per perpindahan (30 fps ≈ 0,7–1 dtk) |
| jeda | **diam 8 frame** sebelum klik |
| klik | riak kecil (ripple) di titik klik, singkat, tanpa glow berlebihan |
| ritme | **satu aksi tiap 3–4 detik** (klik, ketik, pilih, scroll); jangan menumpuk dua aksi |

## Kamera
- Zoom **1,6×** ke detail yang penting (tombol yang diklik, kolom yang diisi, angka hasil), lalu **tarik kembali** ke bidikan penuh sebelum aksi berikutnya.
- Zoom mengikuti kursor/elemen aktif, easing sama dengan kursor, tidak patah.
- Satu zoom per aksi; jangan zoom ke hal yang tidak dibicarakan.

## Cara membuat (ringkas)
1. Tulis satu halaman HTML/CSS per layar produk (font dimuat lokal; bila font asli tidak tersedia, pakai yang paling mirip dan beri tahu user).
2. Atur linimasa aksi (daftar: waktu, elemen sasaran, jenis aksi, zoom ya/tidak) lalu hitung posisi kursor dari `getBoundingClientRect` elemen sasaran.
3. Render frame per frame dengan browser headless (Playwright/Chromium) pada 30 fps, terapkan zoom lewat CSS `transform` pada pembungkus, lalu gabung dengan ffmpeg (H.264 + AAC, 16:9 atau 9:16).
4. QC: lihat frame awal, saat klik, saat zoom penuh, dan setelah tarik kembali; cek tiap teks/tombol ada di produk asli.

## Catatan
Ini panduan gaya. Mesin render bawaan skill (`scripts/`) belum punya modul screencast, jadi pembuatannya memakai skrip terpisah di folder proyek, bukan mengubah `scripts/`.
