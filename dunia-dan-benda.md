# Latar (set) dan benda

Latar flat-vector pastel bergaya blok: lantai/dinding bergradien lembut, bayangan di kaki dinding, garis tepi tipis berwarna; lantai `y=0`; tiap latar punya lapisan **belakang** (di belakang tokoh) dan **depan** (meja, selimut, semak yang menutupi tokoh bagian bawah) + lapisan jauh yang bergeser lebih lambat saat kamera bergerak.

| `latar` | isi | posisi penting |
|---|---|---|
| **`lobi`** (`spawn`, `lobby`, `hub`) | baseplate biru berubin besar, pad SPAWN kuning, siluet kota blok, **dua portal** ke game lain (kiri/kanan) dengan papan, papan besar di atas (`papan`, `papan_kiri`, `papan_kanan`) | pad x −330…330; portal kiri x −900, kanan x 1000; papan besar x 0 y≈−830 |
| **`obby`** (`parkour`) | langit + platform warna-warni melayang (parallax), lantai ubin warna di atas **lava oranye-merah**, checkpoint bendera hijau, kill-brick merah | bendera x 700; kill-brick x −1000…−760; lantai tak terbatas kiri-kanan |
| **`tycoon`** (`pabrik`) | baseplate hijau, pabrik + cerobong, dropper, konveyor dengan kotak, **pad KOLEKTOR** + koin besar (`papan_kolektor`), pagar plot | pabrik x −880…−140; konveyor x −110…750; pad x 820…1060; pagar x 1180… |
| **`kota`** (`roleplay`, `kota_game`) | kota blok: KAFE, TOKO, HOTEL, RUMAH SAKIT, jalan beraspal + trotoar; cocok untuk tracking panjang | gedung x −1200, −300, 700, 1700; trotoar y 0…50 |
| **`hutan`** (`map`) | pohon blok berlapis, baseplate hijau, batu blok abu | batu x 300 |
| `kamar` | kasur + bantal + boneka kelinci, selimut, nakas + **jam digital** (`jam`), jendela dengan matahari/bulan, rak tanaman, lukisan, karpet | kasur x −640…50; jam x 185 y −214; jendela x 520 |
| `ruang_belajar` (`meja_belajar`) | rak buku, papan gabus, **meja komputer** + lampu (cahaya hangat di malam) — tempat main game di dunia nyata | meja x −60…760, kursi x 230 (tokoh `duduk_game` di x 230) |
| `ruang_tamu` (`ruang_keluarga`) | sofa biru + bantal, **kucing oranye**, TV, tanaman | sofa x −200 |
| `meja_makan` (`dapur`) | meja dengan piring & susu, kursi, jendela | meja x −640…560 |
| `rumah_depan` | rumah, pintu, jendela, pagar, halaman | pintu x 0 |
| `jalan` (`komplek`, `kampung`) | deretan rumah + pohon berulang, trotoar, tiang lampu (tracking panjang) | tak terbatas |
| `taman`, `lapangan`, `padang`, `kantin`, `kelas`, `lorong`, `atap`, `perpustakaan`, `sekolah_luar` | latar nyata tambahan (bila cerita keluar dari game) | lihat kode `dunia.py` |
| `polos` | gradasi pastel (`warna`) + lingkaran lembut | judul, penjelasan, bab baru, layar "loading" |

`waktu`: `pagi` (kuning hangat) · `siang` (biru terang) · `sore` (oranye) · `malam` (biru tua, bintang, bulan, lampu menyala, tokoh diwarnai lembut).
Latar baru: tambahkan fungsi `xxx_b(c,t,o)` / `xxx_f(c,t,o)` di `scripts/dunia.py` (salinan proyek) lalu daftarkan di `SET` — hanya bila cerita benar-benar butuh tempat lain (arena PvP, kastil blok, pantai, ruang server). Ikuti gaya: isian pastel, garis `OUT` 4 satuan, balok dengan `blok(...)`, lantai dengan `alas_blok(...)` (ubin garis, **tanpa titik-titik stud kecil**).

## Benda
Genggam (`bawa` / `benda`): `hp buku pensil stik bola kertas gelas payung kado bunga uang laptop weker jam`.
Ikon komik (`benda`/`efek` aktor): `tanda_seru tanya hati bintang kilau zzz bohlam not keringat centang silang koin debu gerak awan_pikir awan`.
Onomatopoeia lewat `teks` gaya `seru` ("BRAK!", "TING!", "ZZZ…", "DUAR!").

## Elemen "UI game" yang tersedia
- **Nametag** di atas kepala: **mati dan tidak dipakai** kecuali user memintanya. Bila diminta: `"nametag": true` di proyek atau per aktor (`true` = nama preset, atau teks bebas).
- **Balon chat** (`balon`, gaya `bicara`) = chat/ucapan; gaya `pikir` = monolog.
- **Teks seru** (`teks`, gaya `seru`): "AAAH!", "CHECKPOINT!", "GG!", "LAG!", "BRUH".
- **Kapsul** (`teks`, gaya `kapsul`): label seperti "Malam Minggu · 20:00", "Level 3", "Server penuh".
- Layar loading/judul: latar `polos` + `teks` gaya `judul`.

## Map V5 — default
`lobi` / `lobby` / `hub`: plaza modern dengan portal dan spawn. `obby`: rainbow obby dengan checkpoint dan platform dekoratif; lantai utama tetap kontinu untuk kompatibilitas animasi. `lobi_klasik`, `obby_klasik`: alias kompatibilitas menuju desain baru. Map baru: `arena` (tim biru/merah), `avatar_shop` (etalase avatar), `cafe_game` (kafe blok). Semua tetap renderer 2D, bukan map Roblox interaktif.

Default untuk latar kosong atau tidak dikenal: `lobi`. Delapan map game adalah pilihan utama; latar dunia nyata dan `polos` tetap tersedia bila dipilih eksplisit.

## V9.6 — Properti tambahan
Kendaraan: `mobil bus sepeda motor truk`. Furnitur: `sofa kasur meja kursi lemari tv kulkas komputer`. Genggam: `tablet kamera mikrofon burger pizza es_krim botol ransel senter kompas koper kardus sapu tas_belanja`. Set: `tenda`. Semua terdaftar di benda.BENDA. Kendaraan dan furnitur memakai titik jangkar bawah; barang kecil memakai pusat.
Contoh benda bergerak: `{"jenis":"mobil","x":-600,"y":0,"ke_x":800,"durasi":5,"t":0,"tetap":true,"bergerak":true,"lapis":"belakang","skala":1.5}`. `ke_y` opsional; interpolasi halus. `tetap` menonaktifkan efek muncul. `bergerak` memutar detail roda. Barang kecil dapat digunakan lewat `bawa` aktor. Duduk atau naik kendaraan harus dikoreografikan dengan pose dan posisi aktor; belum ada pengaitan kursi otomatis, collision atau fisika.
