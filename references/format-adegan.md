# Format `proyek.json` — semua field

```json
{
  "judul": "Teman Baru di Obby",
  "ukuran": [1920, 1080],          // 9:16 → [1080, 1920]
  "fps": 30,
  "vo": "input/vo.mp3",            // null = draf bisu (mulut tokoh bergerak palsu)
  "musik": "auto",                 // "auto" | "none" | "input/musik.mp3"
  "mood_musik": "ceria",           // suasana bawaan bila adegan tak menyebut
  "vol_musik": 0.17,               // opsional
  "subtitle": true,                // subtitle per kata (kata yang diucapkan menyala kuning)
  "gaya_subtitle": "komik",        // "komik" (putih bergaris hitam) | "pil" (kotak putih)
  "fade_masuk": 0.5, "fade_keluar": 0.8,
  "sfx": true,
  "nametag": false,                // BAWAAN MATI. Jangan dinyalakan kecuali user memintanya (label nama di atas kepala avatar)
  "tokoh": { "dreams": "dreams", "admin": {"dasar": "admin", "nama": "Admin"} },   // daftar pemeran (lihat karakter-dan-aksi.md)
  "adegan": [ { ... } ]
}
```

Untuk navigasi, tempat duduk, dan benda yang dikelola otomatis, baca [skema Interaction Director V10.1](interaksi-v101.md).

## Adegan biasa

| field | isi |
|---|---|
| `latar` | game (utama; default `lobi`): `lobi` `obby` `tycoon` `kota` `hutan` `arena` `avatar_shop` `cafe_game` · dunia nyata: `kamar` `ruang_belajar` `ruang_tamu` `meja_makan` `rumah_depan` `jalan` `taman` `lapangan` `padang` `kantin` · lainnya: `kelas` `lorong` `atap` `perpustakaan` `sekolah_luar` `polos` (alias di `dunia-dan-benda.md`) |
| `waktu` | `pagi` `siang` `sore` `malam` — mengubah langit, matahari/bulan, warna keseluruhan, lampu menyala |
| `narasi` | **potongan naskah persis** yang diucapkan selama adegan ini, berurutan, lengkap. Dipakai membagi waktu, subtitle, dan pemicu `kata` |
| `musik` | suasana musik adegan: `ceria santai hangat sedih tegang semangat lucu misteri malam` |
| `tokoh` | daftar aktor (di bawah) |
| `kamera` | `{ "awal": ..., "gerak": [...] }` — lihat `kamera.md` |
| `benda` | benda/ikon bebas |
| `balon` | gelembung ucapan/pikiran |
| `teks` | judul, kapsul, onomatopoeia |
| `efek` | efek layar penuh |
| `sfx` | `[{ "t"|"kata": .., "jenis": "pop|ding|boing|thud|whoosh|sparkle|alarm|tanya|zzz|seru|kilat|iris", "gain": 1 }]` efek suara tambahan |
| `transisi` | transisi **masuk** ke adegan ini: `"geser"` atau `{"jenis":"iris","x":0.4,"y":0.6,"dur":0.6}` |
| `mulai` / `durasi` | paksa waktu mulai (koreksi sinkron) / lama adegan (hanya tanpa VO) |
| `opsi` | opsi khusus latar: `jam` ("07:00"), `alarm` (weker bergetar+bunyi), `papan` (teks papan nama; di `lobi` papan besar, mis. "LOBI"), `papan_kiri`/`papan_kanan` (nama portal di `lobi`), `papan_kolektor` (`tycoon`), `papan_tulis` (tulisan di papan kelas), `selimut` (true/false), `selimut_warna`, `warna` (latar `polos`), `lampu_nyala`, `kursi_x`, `lampu_x`, `sofa_x`. Boleh juga ditulis langsung di adegan (`"jam": "07:00"`) |

### Waktu: `t` atau `kata`
Setiap item bertanggal (aksi, benda, balon, teks, efek, gerakan kamera) memakai salah satu:
- `"t": 1.5` — detik sejak awal adegan
- `"kata": "hari pertamanya"` — saat frasa itu diucapkan (diperkirakan dari VO). Tambah `"geser": -0.2` untuk maju/mundur, `"urutan": 1` untuk kemunculan ke-2.
- penutup: `"sampai": 4.0` atau `"sampai_kata": "frasa"`.
Frasa tidak ditemukan → render mencetak `[PERIKSA] ...` dan memakai t=0. **Selalu baca baris `[PERIKSA]`** dan perbaiki ejaan frasa.

### Aktor (`tokoh[]`)
```json
{ "id": "dreams", "x": -200, "y": 0, "skala": 1.0, "hadap": "kanan|kiri|depan",
  "pose": "diam", "ekspresi": "senang", "ransel": true, "bawa": "hp", "lapis": 0,
  "nametag": false,                        // bawaan mati; hanya diisi bila user meminta label nama (true = nama preset, atau teks bebas)
  "bicara": true,                          // mulut bergerak mengikuti VO (dialog), atau [[t0,t1],[t0,t1]]
  "masuk":  {"dari": "kiri|kanan|atas|pop", "t": 0.2, "dur": 1.0, "gaya": "jalan|lari|jatuh|lompat|pop", "jarak": 1300},
  "keluar": {"ke": "kanan|kiri", "t": 6, "dur": 1.2},
  "aksi": [ ... ] }
```
`aksi[]` — tiap entri boleh berisi (semua opsional): `pose`, `ekspresi`, `hadap`, `lihat: [x,y]` (arah pupil −1…1), `bawa`, `ransel`, `skala`, `bicara`, gerak `ke_x`/`ke_y` + `durasi` + `gaya` (`jalan` `lari` `geser` `lompat`), dan ikon di atas kepala `efek` + `efek_dur`.
Pose lama→baru dicampur halus 0,3 dtk. `ke_x` otomatis memutar `hadap` dan menggerakkan kaki/lengan.
Dialog dengan dua suara: beri `bicara` pada **pembicara saja**; narator murni = tanpa `bicara`.

`bawa`: `"hp"` | `"buku"` | `"stik"` | `"pensil"` | `"bola"` | `"kertas"` | `"gelas"` | `"payung"` | `"kado"` | `"bunga"` | `"uang"` | `"laptop"` — atau `{"jenis":"hp","tangan":"kiri","layar":[r,g,b],"play":true}`.

### Layer animasi V10

Setel `"animasi": "v10"` di akar proyek atau di aktor tertentu. Aktor bisa memilih `"animasi": "v9.8"` untuk kembali ke rig lama dalam proyek V10.

| Field | Isi |
|---|---|
| `pose` | Pose dasar, termasuk `diam`, `duduk`, `duduk_santai`, dan `berdiri`. |
| `baur` | Detik transisi untuk kanal yang berubah pada cue, bawaan 0,28. Gunakan 0 untuk perubahan instan yang disengaja. |
| `kepala` | `[geser_x, miring_derajat]` relatif terhadap rig dan arahnya. `null` mengembalikan ke tengah. |
| `lihat` | Arah mata `[x, y]` antara −1 dan 1. |
| `tangan` | `{"kiri": "tunjuk_kiri", "kanan": "lambai"}`. Hanya tangan yang disebut berubah. Beri `null` untuk kembali ke pose dasar atau ayunan. |
| `jangkau` | `{"kanan": [x, y]}` dalam koordinat dunia. Gunakan tangan yang sama dengan `bawa.tangan`. `null` melepas target. |
| `bicara` | Gunakan jendela waktu dialog. Mulut mengikuti energi VO saat tersedia. Render bisu menggunakan level simulasi. |

```json
{"id": "dreams", "x": -300, "hadap": "kanan", "bicara": [[0.4, 2.0]],
 "aksi": [
   {"t": 0.2, "ke_x": 80, "durasi": 2.3, "gaya": "jalan"},
   {"t": 0.7, "kepala": [6, -8], "tangan": {"kanan": "lambai"}, "ekspresi": "semangat"},
   {"t": 1.6, "kepala": null, "tangan": {"kanan": null}, "baur": 0.35}
 ]}
```

Untuk mengambil benda, mulai menjangkau sebelum frame kontak. Pada frame kontak, sembunyikan benda yang terletak di dunia dengan `sampai` dan `"akhir_eksklusif": true` pada entri benda, lalu aktifkan `bawa` pada aktor di detik yang sama. `bawa` V10 menerima `dy` dalam koordinat dunia dan pengali `skala` untuk menyamakan posisi serta ukuran benda. Pada serah-terima, atur kedua tangan ke titik kontak yang sama, kemudian beri `"bawa": null` pada pemberi dan aktifkan `bawa` pada penerima. Lepaskan `jangkau` setelah kontak. Target di luar jangkauan dibatasi panjang lengan.

Gerak posisi satu aktor harus berurutan, berdurasi positif, dan bebas tumpang tindih. Untuk `jalan` / `lari`, `y` awal dan `ke_y` mendefinisikan bidang pijak datar atau lereng linier. Untuk tangga atau celah, buat gerakan `lompat` terpisah dengan tujuan pada tinggi permukaan pendaratan. Pertahankan skala dan orientasi saat satu gerak berlangsung. Gunakan `ke_x` sama dengan posisi awal jika melompat di tempat. Renderer tidak mendeteksi permukaan, kursi, atau tabrakan secara otomatis.

### Benda & ikon bebas (`benda[]`)
`{ "jenis": "bohlam", "x": 100, "y": -500, "skala": 1, "t": 2, "sampai": 4, "ikut": "dreams", "dx": 80, "dy": -40, "melayang": 40, "lapis": "belakang|depan" }`
`ikut` menempelkan ke kepala tokoh. Jenis: benda (daftar `bawa` + `weker`/`jam` dengan `"jam":"07:00"`) dan ikon `tanda_seru tanya hati bintang kilau zzz bohlam not keringat centang silang koin debu gerak awan_pikir awan`.

### Balon (`balon[]`)
`{ "oleh": "dreams", "teks": "Hai!", "kata": "melambai", "sampai": 5, "gaya": "bicara|pikir|teriak", "sisi": "kiri|kanan|auto", "lebar": 560, "ukuran": 40, "warna": "merah" }` — muncul di atas kepala, mengetik huruf demi huruf, selalu di dalam layar. Maks ±10 kata.

### Teks (`teks[]`)
`{ "isi": "GG!", "gaya": "seru|judul|kapsul|kata_besar", "posisi": "atas|tengah|bawah|kiri_atas|kanan_atas|[0.7,0.3]", "t": 2, "sampai": 4, "ukuran": 62, "warna": "biru", "sudut": -7 }`
- `judul`: pil berwarna (seperti "Karakter Pria") untuk bab/judul. `kapsul`: label kecil putih ("Pagi · 07:00"). `seru`: onomatopoeia komik ("BRAAK!", "TING!") — goyang & miring. `kata_besar`: satu kata besar bergaris.
- Jangan menggandakan subtitle: teks layar hanya untuk judul, label, angka, onomatopoeia.

### Efek (`efek[]`)
`flash` (`dur`,`kuat`) · `gelap` (`kuat`,`sampai`) · `vinyet` (`kuat`,`sampai`) · `garis_kecepatan` (`dur`) · `bar` (letterbox) · `hujan` · `salju`. **Jangan pakai `konfeti`** (partikel kecil dilarang; pakai ikon `kilau`/`hati`/`bintang` atau `flash`).

### Media user: screenshot & video (`media[]`)
Menyisipkan **gambar atau video milik user** (screenshot, rekaman layar, klip gameplay) ke dalam adegan. Berkas diberikan lewat `proyek_baru.py --media ...` (tersalin ke `input/media/`) atau ditulis jalurnya relatif terhadap folder proyek. Tokoh, latar, dan benda tetap digambar lewat kode; hanya media ini yang berasal dari luar.
```json
"media": [
  { "file": "input/media/dashboard.png", "kata": "dashboard", "sampai_kata": "angkanya",
    "gaya": "kartu", "posisi": "kanan", "lebar": 0.5, "masuk": "pop", "zoom": 1.12 },
  { "file": "input/media/gameplay.mp4", "t": 0, "gaya": "penuh", "mulai_klip": 4.0, "suara": true, "volume": 0.8 }
]
```
| field | isi |
|---|---|
| `file` | jalur berkas. Gambar: `png jpg jpeg webp bmp`. Video: `mp4 mov m4v webm mkv avi gif` (maks 180 dtk per klip) |
| `t` / `kata`, `sampai` / `sampai_kata` | kapan muncul dan hilang (aturan waktu sama seperti item lain). Tanpa `sampai`: gambar 3 dtk, video selama klipnya |
| `gaya` | `kartu` (bawaan: bingkai membulat + bayangan, tokoh tetap terlihat) · `penuh` (memenuhi layar, menutup adegan selama tampil) |
| `posisi` | `tengah` `kiri` `kanan` `atas` `bawah` `kiri_atas` `kanan_atas` atau `[x, y]` pecahan layar (hanya `kartu`; otomatis tidak menutupi subtitle) |
| `lebar` | lebar kartu sebagai pecahan lebar layar (bawaan 0,56 di 16:9; 0,84 di 9:16) |
| `pas` | khusus `penuh`: `muat` (bawaan, seluruh gambar terlihat di atas latar blur) atau `isi` (memenuhi layar, tepi terpotong) |
| `masuk` | `pop` (bawaan) · `fade` · `geser` (dari sisi terdekat) |
| `zoom` | skala akhir pelan (mis. `1.15`) untuk menekankan detail; bawaan 1 (diam) |
| `sudut` | miring dalam derajat (kartu) |
| video: `mulai_klip` | detik awal klip yang dipakai |
| video: `kecepatan` | 1 = normal, 0.5 = lambat, 2 = cepat (suara klip dilewati bila ≠ 1) |
| video: `ulang` | `true` = klip diulang bila adegan lebih panjang; bawaan menahan frame terakhir |
| video: `suara`, `volume` | `true` = suara klip ikut dimix (bawaan bisu); `volume` 0–1. Jangan menimpa kalimat narator: pakai saat narator diam atau `volume` kecil |
Frasa/berkas yang tidak ketemu → `[PERIKSA]`, media itu dilewati. Media muncul di bawah balon dan teks layar, di atas tokoh. Satu adegan boleh punya beberapa media.

## Adegan komik (`"tipe": "komik"`)
Halaman panel (seperti lembar komik): tiap panel = mini-adegan lengkap.
```json
{ "tipe": "komik", "grid": [3, 2], "narasi": "...", "warna_halaman": "krem",
  "zoom": { "panel": 3, "kata": "belajar", "dur": 1.2 },   // kamera masuk ke satu panel sampai memenuhi layar
  "panel": [ { "muncul": {"kata": "berangkat"}, "latar": "lobi", "tokoh": [...], "kamera": {"awal": {"ukuran":"lebar"}} } ] }
```
Panel muncul memantul saat `muncul`; waktu di dalam panel dihitung sejak ia muncul. Cocok untuk rangkuman, "jadwal sehari", perbandingan, atau pembuka "ini yang akan terjadi".
