# Gaya "Editorial Data Storytelling" (mode opsional)

Dipakai **hanya bila user meminta** video berbasis data: grafik batang/garis, angka naik, perbandingan, laporan visual (bukan cerita avatar). Terpisah dari dunia blok: jangan dicampur dengan tokoh atau musik cerita kecuali user minta.

## Warna dan huruf
| unsur | nilai |
|---|---|
| latar | krem `#fffdf7` |
| tinta (teks, sumbu, garis tipis) | `#222222` |
| seri yang penting (satu saja) | merah `#d62828` |
| seri lainnya | biru redup `#457b9d` |
- Label dan angka **minimal 28 px** (di 1080 px tinggi/lebar; skalakan bila ukuran lain). Tidak ada teks lebih kecil dari itu, termasuk sumbu dan sumber data.
- Satu keluarga huruf bersih untuk label dan angka. Anotasi memakai gaya tulisan tangan; bila font tulisan tangan tidak tersedia, pakai font bawaan skill (`Poppins Bold`) sedikit miring (±3°) dan beri tahu user bahwa itu perkiraan.

## Aturan satu layar
- **Satu bacaan per layar:** satu grafik, satu pesan. Pesan berikutnya = layar berikutnya.
- Merah hanya untuk seri/angka yang jadi inti pesan layar itu. Selebihnya biru redup. Tidak ada warna ketiga.
- **Satu anotasi tulisan tangan per grafik** yang menjelaskan *mengapa perubahan ini penting* (bukan mengulang angkanya), dengan garis/panah tangan pendek ke titik yang dimaksud.

## Gerak
| hal | aturan |
|---|---|
| batang dan garis | tumbuh dari garis dasar selama **20 frame** (30 fps ≈ 0,67 dtk) dengan ease-out |
| penghitung angka | berputar naik ke **nilai persis** lalu **berhenti mati** (tanpa memantul atau melewati nilai akhir; format angka sama dengan data, mis. pemisah ribuan, desimal) |
| urutan | sumbu dan label dulu, lalu seri biru, lalu seri merah, lalu anotasi |
| selain itu | tidak ada partikel, glow, atau hiasan |

## Data: aturan keras
- **Hanya angka dari data yang diberikan user.** Jangan memperkirakan, membulatkan, atau menambah angka dari ingatan.
- Angka turunan (selisih, persen perubahan, rata-rata) **tidak dibuat sendiri**; bila pesan butuh itu, hitung dari data yang ada, tampilkan hitungannya di catatan kerja, dan minta persetujuan user sebelum ditampilkan.
- Judul, satuan, periode, dan sumber ditulis persis seperti di data. Tidak ada data → tanya, jangan mengarang.
- Setelah render, cocokkan **setiap angka di layar** dengan berkas data (frame akhir tiap layar).

## Cara membuat (ringkas)
1. Baca data (csv/xlsx/tempel) dan tulis rencana layar: satu baris per layar (pesan | grafik | seri merah | anotasi).
2. Gambar tiap layar dengan Pillow atau SVG/HTML; muat skill `dataviz` bila tersedia untuk bentuk grafik dan sumbu.
3. Render per frame 30 fps, gabung dengan ffmpeg (H.264 + AAC, 16:9 atau 9:16). Skrip dibuat di folder proyek, bukan mengubah `scripts/`.
4. QC: lihat frame akhir tiap layar, cek ukuran huruf ≥ 28 px, hanya satu merah per layar, dan cocokkan angka dengan data.

Mesin render bawaan skill belum punya modul grafik; ini panduan gaya.
