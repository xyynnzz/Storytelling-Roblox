# Advanced Physics & Interaction Director PRO MAX V13

Setel `"physics_mode":"v13"` pada proyek atau adegan. Renderer Classic 2D memakai rig lama dan menjalankan director baru untuk adegan tersebut. Jalur V10.1, V11, V12 dan mode legacy tetap terpisah dari aktivasi fisika. Kebijakan V12 tetap berlaku. Pengguna hanya menyerahkan take VO karakter.

## Merancang aksi dari naskah

1. Buat daftar aktor, barang, furnitur, jalur, dan titik kontak dari naskah. Gunakan aset lama dengan ID tetap. Untuk properti baru, gunakan Dynamic Asset Creator dan tetapkan pusat collider, ukuran, material, dan anchor yang sesuai dengan gambar.
2. Pecah aksi menjadi hasil kecil yang bisa diperiksa. Untuk gelas, misalnya, susun `pickup → use → handoff` dan pastikan pemilik penerima memiliki tangan kosong. Untuk kendaraan, susun `board → drive → exit`. Tentukan lane yang terpisah, kursi yang berbeda, dan waktu yang cukup untuk berjalan, pose, serta transisi kamera.
3. Tulis `adegan[].actions` mengikuti [skema aksi](action-v13.schema.json). Isi `id`, `actor`, `action`, `target` jika relevan, serta `after` untuk dependensi. Gunakan `start` sebagai waktu paling awal. `duration` bisa mengatur perpindahan atau lamanya aksi. Waktu dan durasi memakai detik relatif adegan. `override` meneruskan opsi V10.1, termasuk titik kontak, pose, tujuan, atau rute yang ditulis manual.
4. Susun jeda dan reaksi setelah peristiwa, lalu periksa lintasan, genggaman dan framing pada stills atau strip. Perencana memvalidasi dependensi, durasi adegan, jangkauan lompatan, dan beberapa precondition aset. Kesalahan aksi utama menghentikan kompilasi dengan pesan kegagalan. Perencana tidak memindahkan aktor seketika sebagai fallback.

```json
[
  {"id":"ambil","actor":"dreams","action":"pickup","target":"gelas","start":0.8},
  {"id":"minum","actor":"dreams","action":"use","target":"gelas","after":["ambil"],"duration":1.2},
  {"id":"serah","actor":"dreams","action":"handoff","target":"gelas","to":"saka","after":["minum"]}
]
```

| Aksi | Perilaku |
|---|---|
| `walk`, `run`, `climb`, `follow` | Rute V10.1 dengan footprint benda. `follow` memilih posisi target yang direncanakan dengan `offset` lane. |
| `obby`, `jump` | Obby memakai permukaan Mountain Adventure, menggabungkan jalan tangga dengan lompatan yang diuji terhadap gravitasi, perpindahan vertikal dan batas jarak. `jump` menerima `speed` dan `jump_speed` sebagai parameter jangkauan. |
| `sit`, `stand` | Kursi dan sofa V10.1, termasuk anchor `sutradara.tempat_duduk`. Gunakan offset manual untuk kursi yang digeser. |
| `pickup`, `place`, `handoff`, `use` | Ledger V10.1 menjaga pemilik, tangan, dan posisi. `use` menahan gestur pegang selama interval. Gunakan properti `kelola:true` dan titik `kontak` untuk aset khusus. |
| `handshake`, `high_five`, `point` | Mengarahkan tangan ke satu titik, diuji dengan solver dua ruas rig yang sudah ada. Gunakan `point` dunia untuk target yang membutuhkan pengarahan khusus. |
| `push`, `pull`, `drop` | Props kinematik berpindah ke `to:[x,y]`. `drop` melepaskan body dinamik dengan `velocity:[vx,vy]` awal opsional. |
| `open`, `close` | Untuk prop `custom_`, lebar visual diproyeksikan terhadap bukaan. Collider navigasi dilepas setelah buka penuh. Isi `point:[x,y]` pada aksi prop untuk menempatkan genggaman sebelum gerak dimulai. Pilih geometri dengan origin di engsel. |
| `board`, `drive`, `exit` | Kendaraan stok dengan body kinematik. `board` menerima `seat:[dx,dy]`. `drive` menerima `to:[x,y]`; penumpang mengikuti anchor dan roda bergerak saat kendaraan berjalan. `exit` menerima tujuan turun. |
| `pose`, `face`, `wait` | Kontrol blok aksi dan pose. Gunakan `pose` dengan nama pose rig yang sudah tersedia. |

`benda[].physics` menerima `kind` (`dynamic`, `static`, `kinematic`), `half_size`, `center`, `material`, `mass`, `vx/vy`, `ax/ay`, `layer`, `mask`, `trigger`, dan `roll`. Setel `adegan[].physics.gravity`, `floor`, dan `material` untuk karakteristik map. Tambahkan aktor ke `physics.actor_colliders` untuk kontak body dinamik terhadap proksi aktor kinematik. Footprint navigasi dapat diatur melalui `halang`, dan overlap visual disengaja memakai `tabrakan:false` pada aktor. Fisika benda adalah AABB 2D dengan broad phase sapuan sumbu, deteksi tabrakan menyapu, impuls normal/tangensial, restitusi dan tidur. Benda bundar memakai rotasi visual dan resistansi penggelindingan.

Aktor tetap memakai rig tangan dan kaki V10 dengan route, fase kontak kaki, target genggam, dan koreksi pijakan tangga yang ada. Karakter yang dijadwalkan memiliki prioritas. NPC eksplisit dapat diberi `npc:{"route":[[x,y],...],"legs":2}` dan seed adegan. NPC berjalan serta berhenti dengan jeda seeded, memperhitungkan rute dan posisi yang diketahui saat perencanaan. Jika terhalang, jalur ambien dilewati dan peristiwa `navigation_blocked` dicatat. Kerumunan dekoratif tetap digambar oleh Living World.

## Timeline dan state

Simulasi benda memakai tick 120 Hz. Pemutaran renderer 30 FPS membaca tabel gerak hasil kompilasi. Satu tick fisika = 400 sampel pada jam 48 kHz. Saat render, simpan `action_plan.json`, `physics_timeline.json`, `physical_events.json`, dan `world_state.json` di `out/`. Lihat [skema plan](action-plan-v13.schema.json), [peristiwa](physical-events-v13.schema.json), dan [snapshot](world-state-v13.schema.json). Jadwal dan waktu peristiwa ekspor bersifat absolut, sedangkan state individual ditambah field `origin` adegan saat dipakai bersama timeline absolut.

Wrapper adegan mewarisi posisi aktor dan ledger V10.1. Untuk benda yang sama pada map yang sama, ulangi prop ber-ID tetap dengan `continue_physics:true`. Core fisika juga menerima `World.restore(snapshot)` untuk melanjutkan simulasi. Snapshot produksi mencakup lokasi aktor, pose, kepemilikan, pintu, kursi, kendaraan dan body. Overlay state seperti pintu saat pembukaan masih perlu diotorisasi kembali dalam adegan berikutnya jika dibutuhkan.

Kontak, kaki, pendaratan, properti, pintu, kursi dan kendaraan menghasilkan peristiwa berwaktu. Mixer V12 memilih material dan intensitas, lalu memakai waktu sampel yang sama untuk foley. Kamera V11 dapat memakai aksi sebagai beat otomatis. Gunakan `kamera.physics_beats:false` untuk prioritas editorial manual, atau tulis `shots` yang eksplisit. Framing mengamati posisi aktor dan prop bergerak dari timeline.

## Batas cakupan dan QC

Rute karakter direncanakan saat kompilasi. Engine mempertimbangkan footprint bergerak pada awal aksi, dengan validasi lintasan antartokoh V10.1. `replan:true` pada aksi walk atau konfigurasi fisika memeriksa lintasan terhadap gerak prop yang sudah terjadwal, memakai sapuan relatif pada interval 24 Hz. Perencana dapat menunda mulai hingga 1,4 detik, lalu melaporkan jalur tertutup bila rute tetap terhalang. Steering dinamis kontinu, platform bergerak untuk penumpang manusia, dan fisika rotasi collider belum tersedia. Penerapan moving platform saat ini diuji untuk body benda. Kaki memakai koreksi pijakan V10 dan lengan memakai solver dua ruas. IK kaki dua ruas umum, balance dinamis, dan koreksi setiap sendi masih terbatas. Pintu adalah proyeksi engsel layar. Kendaraan menggunakan jalur posisi kinematik tanpa suspensi, pintu kendaraan terartikulasi, atau model belok fisik.

Aksi `use` menyediakan gestur pegang; animasi spesifik per fungsi, furniture anchor generatif, jendela atau laci berartikulasi, dan otomatisasi NPC seperti antre atau percakapan belum tersedia. Snapshot bisa dilanjutkan pada body dan ledger pilihan. Replay snapshot lengkap seluruh sutradara dan cache simulasi antarrender belum tersedia. Cache potongan render V12 dan render adegan selektif tetap dipakai.

Runtime diuji untuk ketersediaan Montreal Forced Aligner, WhisperX, Vosk, PyTorch dan ONNX tanpa model atau backend yang siap untuk alignment Bahasa Indonesia. Profil yang menyediakan alignment kata/fonem eksternal tetap dapat mengimpornya lewat V12. Preview tanpa alignment terukur tetap memakai energi. Kalibrasi akurasi kata dan fonem memerlukan ground truth.

`python scripts/quality_v13.py PROYEK LAPORAN.json` mengukur replay, koreksi overlap body, endpoint gerak, genggaman, galat permukaan dan drift kaki. Galat genggam dibandingkan dengan batas 8 unit dunia, endpoint gerak dengan 2 unit, dan penetrasi kontak benda istirahat dengan 0,01 unit. Drift kaki adalah perpindahan horizontal per frame saat fase tanam, setelah fase masuk dan keluar gerak; ini berbeda dari pergeseran kaki saat swing. Tinjau pencilan gerak dan keterbatasan visual.
