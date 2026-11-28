# Interaction Director V10.1

Setel `"interaksi": "v10.1"` di akar proyek atau tambahkan daftar `interaksi` hanya pada adegan yang membutuhkannya. `"sutradara": false` mematikan director pada adegan tertentu. Proyek V9.8 dan V10 tetap dapat memakai skema lamanya.

V10.1 memakai cue tujuan yang ditulis oleh AI atau penulis. Renderer menyusun posisi, waktu perpindahan, jalur, arah rig dan kontak tangan ketika film dibuka. Daftar cue mendukung `t` atau pemicu narasi `kata` seperti aksi lama.

## Contoh

```json
{
  "latar": "cafe_game",
  "durasi": 8,
  "tokoh": [
    {"id": "dreams", "mulai_di": "kiri"},
    {"id": "saka", "mulai_di": "kanan"}
  ],
  "benda": [
    {"id": "meja_saji", "jenis": "meja", "x": -130, "tetap": true, "lapis": "belakang"},
    {"id": "minuman", "jenis": "gelas", "kelola": true, "di_atas": "meja_saji"}
  ],
  "interaksi": [
    {"t": 0.4, "tokoh": "dreams", "aksi": "ambil", "benda": "minuman"},
    {"t": 3.2, "tokoh": "dreams", "aksi": "serahkan", "benda": "minuman", "ke": "saka"},
    {"t": 6.3, "tokoh": "saka", "aksi": "bicara", "teks": "Makasih!", "durasi": 1.2}
  ]
}
```

## Cue dan aturan

| `aksi` | Parameter | Perilaku |
|---|---|---|
| `jalan`, `hindari`, `lari`, `naik` | `ke`, opsional `durasi` dan `hadap_akhir` | Cari jalur dari posisi akhiran sebelumnya. Gunakan ID benda solid sebagai tujuan untuk berhenti di dekatnya. |
| `duduk` | `ke` (ID sofa/kursi), opsional `pose` | Dekati lokasi dan cocokkan tinggi kaki dan panggul dengan kursi. Gunakan `sofa_bawaan` pada map `ruang_tamu`. |
| `berdiri` | Opsional `ke`, `durasi` | Bangkit dari tempat duduk. Bila ada tujuan, jalur dimulai setelah transisi berdiri. |
| `ambil` | `benda`, opsional `tangan` | Dekati benda yang tersedia, jangkau, lalu alihkan kepemilikan saat genggaman mencapai benda. |
| `serahkan` | `benda`, `ke` (ID penerima), opsional `tangan_penerima` | Dekati penerima dan samakan titik kontak. Kepemilikan beralih pada frame kontak. |
| `taruh` | `benda`, `ke` (permukaan, titik bernama, atau koordinat pusat benda) | Dekati posisi, lepaskan benda, lalu pertahankan lokasinya saat adegan berlanjut. |
| `bicara` | `durasi` atau `sampai`, opsional `teks` dan `ekspresi` | Aktifkan mulut pembicara tanpa menghentikan gerak. `teks` membuat balon dan VO memakai alur audio proyek. |
| `hadap` | `ke` (`depan`, `kiri`, `kanan`) | Baurkan tampilan arah dengan easing. Peralihan dari satu sisi ke sisi lain melewati tampak depan. |

`ke` bisa berupa landmark bernama, angka `x` yang memakai permukaan otomatis, atau `[x, y]`. Landmark umum meliputi `awal`, `tengah`, `akhir`, `kiri` dan `kanan`. Map obby juga menyediakan `tangga_1` hingga `tangga_7`. `sutradara.titik` menambah atau mengubah landmark. Aktor boleh memakai `mulai_di` untuk landmark awal atau `lanjut` untuk posisi dan arah terakhir di map yang sama.

Benda dengan `kelola: true` memakai ID unik sefilm. Setel `di_atas` ke ID furnitur atau isi posisi manual. Untuk tumbler atau aset kustom, `offset_genggam` menggeser pusat gambar dari titik tangan. Gunakan `pemilik` dan `tangan` untuk membuka adegan dengan benda sedang digenggam. Kepemilikan bertahan melalui potongan dan benda ikut ke map baru bila pemegangnya hadir. Benda yang diletakkan hanya tampak di map tempatnya ditaruh. `reset: true` pada deklarasi ulang menginisialisasi ulang benda dengan sengaja. Jadwalkan cue berikutnya untuk benda yang sama setelah interaksi sebelumnya selesai.

## Override yang tersedia

- Atur `x`, `y`, dan `hadap` pada aktor. `pijak: false` menonaktifkan penyesuaian kaki pada tangga, dan `tabrakan: false` mengecualikan aktor dari pemeriksaan antaraktor. `sutradara.lantai` dan `sutradara.jalur_y` mengatur bidang pijak dan rentang jalur di map datar.
- Gunakan `halang: [setengah_lebar, setengah_kedalaman]` pada benda statis nonstandar, atau `halang: false` untuk dekorasi. `jarak_aman` mengganti margin per cue.
- Isi `jalur: [[x, y], ...]` untuk mengarahkan lewat titik tengah tertentu. Ini mengambil alih pencarian dan pemeriksaan benda statis untuk cue itu. Pemeriksaan antaraktor tetap berlaku.
- Gunakan `sutradara.tempat_duduk` untuk mendefinisikan tempat duduk kustom sebagai `[x, y, hadap]`. `posisi` mengganti posisi aktor pada cue duduk atau manipulasi benda. `kontak` mengganti titik genggam.
- Aksi V10 di `tokoh[].aksi` masih tersedia untuk pose, pintu masuk, lompatan, dan pengaturan tangan manual. Jadwalkan perpindahan manual dan perpindahan otomatis secara terpisah untuk tiap aktor.

## Cakupan

Navigasi memakai profil dunia 2D dan jejak rintangan statis. Obby membaca data permukaan Mountain Obby. Map datar memakai bidang dan jalur kedalaman yang dapat disetel. Jalur tangga yang terputus membutuhkan lompatan manual. Tabrakan antaraktor yang bergerak dilaporkan saat kompilasi. Perubahan oleh kendaraan bergerak, NPC latar, atau collider tanpa metadata belum direncanakan ulang secara otomatis.

Peralihan arah adalah bauran rig 2D. Tempat duduk dan benda kustom memerlukan metadata bila bentuk atau ketinggiannya berbeda dari preset. Lengan yang berada di luar jangkauan dilaporkan; setel ulang posisi atau titik kontak untuk memperbaikinya. Kepemilikan dibawa antaradegan utama. Panel komik memiliki perilaku lokal dan tidak memperbarui ledger film. Sinkron mulut dengan VO memakai energi suara, dan tidak memodelkan fonem.
