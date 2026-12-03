# V13.1 Visual & Animation Quality Overhaul

## Audit V13

Baseline adalah commit `a8d12338a07fd09e8178db5323a6c92995187c35` dari Draft PR #5. Contact sheet diambil dari file MP4 yang dikirim pada V13, dengan dua frame per adegan. [Bukti frame audit](../templates/preview-v13.1/delivery/v13-audit-contact-sheet.jpg)

| Prioritas | Temuan yang terlihat | Sumber di renderer |
|---|---|---|
| 1 | Mobil sekitar setengah tinggi badan dan penumpang tampak berada di depan kabin. Pintu rumah dan meja terlalu pendek. | Geometry kendaraan V96 memakai badan 320 × 195 unit untuk avatar 456 unit. Rumah depan memakai pintu 250 unit. Meja dan kursi memakai angka terpisah dari rig. Collider, anchor, dan box kamera mengikuti ukuran yang berbeda. |
| 1 | Siluet NPC ambien tampak mini saat berada di dekat karakter. | `crowd.py` menggambar rig 265 unit dengan faktor .48–.72 pada depth 1. NPC yang memakai preset karakter penuh berasal dari `Aktor` dan mengikuti skala berbeda. |
| 2 | Duduk tampak kaku dan kursi hampir hilang di balik badan. Gelas terlihat dekat ujung tangan, tetapi frame saja belum memastikan hold serta release. | `interactions.py` memetakan tinggi dudukan ke hip rig. `tokoh.py` dan `sideview.py` punya pose duduk terpisah. Kontak memakai solver jangkauan pada waktu tertentu. Kualitas transisi perlu ditinjau pada playback. |
| 2 | Banyak frame menangkap mata tertutup. | `animation.blink` pada V10 menaikkan input ke easing setelah pusat kedipan. Nilai di-clamp ke 1 sehingga mata dapat tetap tertutup sampai siklus berikutnya. Disimpan untuk fase animasi setelah persetujuan Phase 1. |
| 3 | Kelompok saling menutupi dan bidang gambar kadang memotong anggota badan, terutama close-up gelas. | Gambar aktor diurutkan berdasarkan layer dan y, sementara staging menempatkan beberapa subjek pada jalur layar sama. Kamera V11 membingkai dari siluet perkiraan dan insert properti. Physics/navigation mengatur footprint di koordinat dunia, sehingga lulus collider belum menjamin jarak pada layar. |
| 3 | Lingkungan datar dan kedalaman bayangan terbatas. | Layer map V13 banyak memakai blok dengan panel berulang dan warna seragam. Kedalaman Canvas dan contact shadow sudah ada, namun arah cahaya, material, dan pemisahan layer belum ditata untuk setiap shot. |

## Standar skala Phase 1

`H` adalah 456 unit dari lantai ke puncak kepala dasar avatar dewasa, sebelum topi dan rambut. Preset, aksesori dan proporsi rig dipertahankan. Depth menggambarkan letak subjek dari kamera. Skala geometris menggambarkan ukuran aset di jalur interaksi.

| Kategori | Referensi di bidang interaksi |
|---|---|
| Avatar / NPC | Avatar 1 H, NPC ambien dewasa sekitar .86–.95 H sebelum proyeksi depth. Preset anak tetap menggunakan skala desainnya. |
| Pintu / jendela / rumah | Tinggi pintu 1,30 H, lebar .58 H, tinggi jendela .64 H, lebar rumah 3,65 H, tinggi dinding 1,67 H. Patokan gerbang gedung mengikuti ketinggian lantai sekitar 1,70 H. |
| Meja / kursi / sofa | Permukaan meja .52 H. Kursi dudukan .25 H, sandaran .57 H, sofa dudukan .30 H, punggung .56 H. |
| Kasur / lemari | Lebar kasur 1,80 H, kasur sekitar .41 H dari lantai pada prop stok. Lemari 1,40 H tinggi. |
| Mobil / kendaraan lainnya | Mobil panjang 2,80 H dan tinggi .96 H. Bus, truk, sepeda motor dan sepeda memiliki profil tersendiri. Kendaraan tertutup memakai posisi kursi dan bukaan kaca yang terikat ke geometri kendaraan. |
| Jalur / alam / Obby | Lebar jalan City Park 1,25 H pada bidang layar, trotoar sekitar .38 H, patokan pohon 1,65 H. Kenaikan tangga Mountain Adventure .155 H, panjang segmen jembatan .31 H, lebar batu .42 H. |
| Benda pegang | Gunakan .18 H sebagai patokan diameter atau lebar barang kecil. Siluet, fungsi, dan jangkauan tangan menentukan ukuran akhir. |

Gunakan `"world_scale":"v13.1"` pada proyek atau satu adegan. Prop standar memiliki rasio bersama untuk proyeksi, footprint navigasi dan box kamera. Bila definisi body fisika sudah tersedia, ukuran dan center body mengikuti profil yang sama. Aset kustom dapat mengisi `dimensions_h:[width,height]` dan `camera_box` dalam koordinat lokal asal untuk mendapatkan transform yang sama. Gunakan `world_scale:false` per prop untuk miniatur atau blocking manual. Offset grip aset yang dinormalisasi ditransformasi bersama titik asal. Kamera V11 memakai box lokal berskala. Kamera preview ini dikunci agar skala mudah dibandingkan.

Kendaraan fase pertama memakai slot `seat:"driver"` atau `"passenger"` dan proyeksi bukaan kaca yang membatasi gambar penumpang pada kendaraan tertutup. Koordinat `seat:[x,y]` tetap merupakan override dalam satuan dunia. Chair dan sofa yang diskalakan memakai tinggi dudukan untuk posisi hip dan menjaga kaki dekat permukaan. Fase ini meninjau pose diam setelah duduk. Gerak turun ke kursi dan masuk kendaraan mendapat peninjauan tersendiri pada fase interaksi.

Perubahan visual bawaan dipusatkan pada kendaraan stok, prop furnitur, fasad Rumah Depan, jalan City Park, meja latar kafe, dan NPC ambien. Standar skala kategori lain menjadi acuan authoring. Detail grafis seluruh arsitektur dan vegetasi masih mengikuti map yang ada. Penyesuaian model aset map, cahaya, interaksi dan kamera untuk seluruh scene mengikuti checkpoint masing-masing.

## Pemeriksaan penerimaan

- Pakai pementasan, kamera, durasi, dan rasio yang sama untuk perbandingan. Periksa siluet karakter, kaki terhadap lantai, kabin terhadap penumpang, top meja terhadap lengan, dan jarak antar subjek pada layar.
- Bandingkan koordinat layar dengan anchor serta collider dunia. Periksa pose khusus dari depan dan samping bila cukup ruang render.
- Pisahkan hasil pengujian otomatis dari penilaian visual. Preview 12 detik dan frame tambahan kabin dipakai untuk evaluasi Phase 1. Mata tertutup dan pose statis pada beberapa sampel dikonfirmasi sebagai pekerjaan fase animasi, dengan persetujuan sebagai prasyarat.

## Phase 1 R2

`world_scale: v13.1-r2` mempertahankan dimensi rumah, pintu, meja, dan mobil dari R1. Aset lingkungan di bidang interaksi sekarang memakai profil per kategori. Pagar pekarangan setinggi .46 H dan tetap menyisakan jalur masuk. Bangku selebar 1,22 H punya dudukan .27 H. Pohon blok setinggi 1,65 H memakai footprint batang di bidang jalan. Profil yang sama memasok dimensi visual, box kamera, footprint navigasi, dan collider statis. Collider pohon memakai batang agar tajuk tetap bisa berada di atas jalur.

NPC ambien menggunakan acuan dewasa .92–1,00 H sebelum perspektif. Dua jalur belakang memakai faktor jarak tetap, sehingga tinggi geometris yang tampak turun ke sekitar .66–.79 H sebelum zoom Canvas. Perubahan kamera dan lokasi aktor tidak mengubah faktor ini. NPC pemeran memakai skala preset masing-masing.

Untuk kursi berskala, aktor berjalan ke titik lantai sebelum berpindah ke posisi duduk. Dudukan menentukan posisi pinggul, dan kaki menggunakan acuan lantai saat turun dan naik. Mobil tertutup memakai titik pendekatan dekat pintu, perpindahan ke slot duduk, lalu jalur keluar yang kembali ke lantai. Siluet di kabin dibatasi oleh bukaan kaca saat pintu tertutup. Preview menguji mobil dalam keadaan parkir. Artikulasi pintu dan gerak pelvis masih bergaya 2D; peninjauan naturalitas pose penuh tetap mengikuti fase animasi dan interaksi.

[Preview dan metode perbandingan tiga versi](../templates/preview-v13.1-r2/README.md)

## Phase 2

Atur `"animasi":"v13.1"` pada proyek, adegan, atau aktor. Mode bisa dipadukan dengan `world_scale: v13.1-r2`. Proyek tanpa pilihan animasi tetap memakai perilaku lama.

- Jalur jalan dan lari yang searah memakai kecepatan sambung pada batas segmen. Tapak kaki bertumpu di satu titik dunia, kemudian terangkat dan melangkah ke kontak berikutnya. Foley mengikuti cue kontak yang sama.
- Gerak bahu, ayunan tangan, dan kemiringan badan mengikuti kecepatan serta fase langkah. Putaran depan/profil memakai transisi siluet dari rig 2D yang tersedia. Persiapan lompat dan pemulihan badan mengikuti jadwal fisika V13.
- Pose idle dan irama kedipan bervariasi per tokoh. Pose bicara dan pandangan pendengar mengikuti pembicara aktif dari timeline V12. Mulut tetap memakai viseme atau fallback energi V12.
- Evaluasi sekurangnya satu siklus tumpuan pada jalan dan lari dari frame berturut-turut. Ukur pergeseran kaki di koordinat dunia dan laporkan jalur serta interval yang diukur. Periksa ayunan, arah pandangan, kontak, dan transisi dari preview kamera tetap.

[Pementasan, hasil pengukuran, dan preview Phase 2](../templates/preview-v13.1-phase2/README.md)

## Phase 3

Gunakan `interaction_quality: v13.1` pada proyek atau adegan. Opsinya mengaktifkan rig Phase 2 bagi aktor yang dikompilasi oleh Interaction Director. Panggung dapat memakai `world_scale: v13.1-r2`.

| Aksi | Anchor dan aturan pementasan |
| --- | --- |
| Pick up dan place | Daftarkan prop dengan `kelola: true`. `offset_genggam` adalah vektor pusat benda dari genggaman, sebelum rotasi. Untuk place, `to` menerima ID meja atau koordinat pusat benda. Aksi memakai batas jangkauan rig. |
| Serah-terima | Tempatkan pemberi dan penerima dalam jangkauan bersama. Gunakan `override.kontak` bila perlu menggeser titik temu. Ledger berganti pada frame kontak yang sama dengan peristiwa foley pada timeline 48 kHz. |
| Duduk dan berdiri | `seat_anchor` menentukan permukaan dudukan relatif terhadap prop. Sisakan ruang kaki di depan kursi. `seat_facing` memberikan arah default bagi furnitur baru. Rig mengoreksi pivot pinggul dan mempertahankan koordinat kaki selama tubuh turun atau bangkit. |
| Minum | Gunakan `action: use` pada `gelas` yang sudah digenggam. Gunakan `facing` untuk memilih profil kiri atau kanan. Algoritme memiringkan gelas di sekitar genggaman dan membawa bibir gelas ke mulut. |
| Tarik, dorong, buka dan tutup | `grip` pada aksi atau `grip_anchor` pada prop memakai koordinat lokal gambar. `point` tetap menerima titik dunia. Untuk prop bergerak yang memiliki body V13, gunakan body kinematik. Tangan mengikuti anchor selama perpindahan atau perubahan engsel. |
| Kabin | Gunakan `board` dan `exit` pada kendaraan tertutup dengan skala R2. Aksi merencanakan pendekatan, jangkauan gagang, lalu perpindahan melalui bukaan kabin. Sisakan waktu untuk tahap pintu saat menjadwalkan aksi berikutnya. |

`lapis: interaksi` pada furnitur mengurutkannya bersama aktor pada bidang tanah. `depth_layer` mengatur urutan tambahan bila pementasan memerlukan penyesuaian. Benda di tangan mengikuti layer pemegang. Transisi pintu dan kabin memakai proyeksi bidang layar 2D dan memerlukan blocking yang terbaca dari kamera adegan.

[Preview dan metrik Phase 3](../templates/preview-v13.1-phase3/README.md)

## Phase 3 R2

Audit dari `c60227a` menemukan bahwa pemecah IK profil selalu memakai pole `-1` walaupun sumbu X lokal menunjuk ke depan. Tanda itu menempatkan siku pada sisi berlawanan dari fleksi profil. Forward kinematics lama juga memakai sudut siku bertanda, sedangkan pembauran IK menginterpolasi dua arah ruas secara terpisah. Kombinasi ini bisa melewati pose siku terbalik. Mirror kiri membalik tanda tekukan di layar, sehingga audit arah harus memakai koordinat lokal. Pergantian siluet dominan juga dapat memindahkan pivot tangan pada tengah putaran.

`arm_rig: v13.1-r2` mengaktifkan hierarki bahu–siku–pergelangan bersama. Profil memakai arah depan tubuh sebagai pole. Tampak depan memakai arah luar masing-masing lengan. Proyeksi menerapkan mirror setelah pose lokal dihitung. Solver membaurkan arah bahu dan besar fleksi pada sisi engsel yang sama. Fleksi dibatasi 0–145° dan IK penuh menyisakan minimal 0,5° saat menjulur. Panjang ruas lokal tetap mengikuti rig asli. Di target dekat pivot atau posisi belakang-atas bahu, bobot IK berkurang untuk menghindari lompatan sudut. Posisikan kontak penting dalam jangkauan dari arah badan yang dipilih.

Proyek dengan `interaction_quality: v13.1` memakai rig ini secara default. Aktifkan `arm_rig: v13.1-r2` untuk produksi Phase 2 yang hanya memakai animasi. `arm_rig: legacy` menyediakan pembanding Phase 3. Gunakan `arm_debug: true` di proyek atau adegan untuk melihat sendi, derajat fleksi, dan target.

Saat berputar, kedua pose diproyeksikan ke layar dari sudut pandang yang sedang dibaurkan. Tulang yang diproyeksikan dapat terlihat lebih pendek dari ukuran lokalnya. Kontak kritis sebaiknya ditempatkan setelah orientasi badan stabil. Gunakan kamera tetap dan periksa gerakan pada interval subframe untuk membedakan tekukan yang salah dari perubahan proyeksi.

[Video diagnostik dan pengukuran](../templates/preview-v13.1-phase3-r2/README.md)

## Phase 7 — Validasi terintegrasi

Gunakan cerita dengan aksi sebab-akibat dan cek kontak kaki, tangan, gestur, ekspresi, simbol, framing, subtitle, dan kontinuitas prop. Bandingkan blocking yang sama dari checkpoint V13. Phase 4 dilewati sesuai keputusan pengguna. Phase 5 memprioritaskan efek komik, sementara karakter tetap dirender dalam gaya Classic 2D. [Film dan laporan](../templates/showcase-v13.1/README.md)
