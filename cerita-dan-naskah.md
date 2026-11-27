# Dari naskah ke storytelling bergambar (dunia Roblox)

## A. Hanya topik/ide → tulis naskah dulu
Tulis naskah cerita (narator + dialog singkat bila perlu), tampilkan, lalu dalam pesan yang sama minta **satu kali**: file voiceover dari naskah itu + rasio (16:9 atau 9:16). Tak ada mesin suara di skill ini; jangan mengarang suara. Boleh buat **draf bisu** (`"vo": null`) dengan jelas disebut draf.

### Bentuk storytelling Roblox yang bekerja
**Narator dulu, gambar belakangan.** Naskah ditulis sebagai cerita lisan satu suara. Pilih sudut pandang di awal dan konsisten:
- **Orang pertama** (default storytime): "Jadi guys, malam minggu itu gua login..." Tokoh utama = `dreams` (atau tokoh yang diminta user) sebagai si narator di dalam cerita.
- **Orang ketiga:** "Ada satu pemain baru bernama Noob..." cocok untuk cerita tentang orang lain atau legenda server.
Dialog hanya **kutipan pendek** (≤ 8 kata) lewat `balon`, sisanya diceritakan narator. Jangan menulis naskah berupa percakapan bolak-balik.

**Struktur:**
1. **Hook (0–3 dtk):** satu kalimat yang bikin penasaran. ("Gua pernah ditertawakan satu server gara-gara jatuh ke lava, dan itu hari terbaik gua." / "Ini cerita noob yang bikin gua berhenti jadi sombong.") Frame pertama sudah ada gerak + tokoh utama.
2. **Konteks singkat (3–10 dtk):** kapan, di mana (1 map jelas: lobi, obby, tycoon, kota), dan apa yang diinginkan narator.
3. **Kejadian berurutan:** tiap adegan satu kejadian baru ("lalu", "tapi", "ternyata"). Selang-seling ramai (lobi, kota) dan sepi (obby, hutan), dan sesekali komentar narator yang jujur/lucu ("jujur, gua panik banget").
4. **Titik balik:** momen yang mengubah cerita (trik ketemu, kerja sama berhasil, salah paham terungkap). Dibayar kamera (`punch`/`vinyet`), ikon (`tanda_seru`/`bohlam`), dan musik berubah.
5. **Penutup:** akibat + **pesan atau punchline** yang diucapkan narator, satu kalimat yang melekat. Boleh kembali ke dunia nyata ("dan Ibu manggil makan") sebagai penutup hangat. Tanpa outro panjang.
Panjang adegan 3–8 detik (±8–20 kata). Kalimat pendek, bahasa lisan, boleh sedikit bercanda.

**Pola storytime:** noob yang mengubah cara pandang gua · obby rage lalu menang bareng · pemain jago yang meledek akhirnya minta maaf · tycoon dari nol sampai penuh · roleplay kota yang kacau tapi lucu · teman online yang ternyata tetangga · server lag di momen penentu · pertama kali ngajarin pemain baru · event lobi dan kerja sama tim · "ortu manggil makan" sebagai punchline · tips dan trik (lobi → demonstrasi → hasil).
**Batas konten:** ramah semua umur. Ejekan, kalah, dan ngambek boleh sebagai bagian cerita, selalu berakhir sikap sehat (berdamai, minta tolong admin, main bareng). Tanpa kekerasan eksplisit, tanpa scam atau ajakan memberi data akun/password, tanpa curang yang dibenarkan, tanpa membujuk beli apa pun. Tanpa logo/maskot/karakter resmi Roblox atau game berlisensi lain; nama map dibuat sendiri; jangan mengklaim fakta fitur, harga, atau mata uang game. Cerita fiksi boleh, tapi jangan menyamar sebagai pengalaman nyata tokoh/orang sungguhan.

## B. Ada VO + naskah (zero-prompt)
1. `proyek_baru.py` menyalin VO, membersihkan tag (`[excited]`, `[short pause]`) dari naskah, mencetak `DURASI_VO`.
2. Pecah naskah menjadi adegan **berurutan, tanpa ada kalimat terlewat**; `narasi` = potongan persis (tanda baca boleh sama).
3. Untuk tiap adegan putuskan **berurutan**: (a) lokasi + waktu, (b) siapa di layar & posisinya, (c) aksi/ekspresi per kalimat, (d) **kamera** (ukuran awal → gerakan → alasan), (e) ikon/teks/efek, (f) transisi masuk, (g) suasana musik.
4. Tulis rencana adegan (satu baris per adegan) sebelum membuat JSON:
```
00:00–04:50 | HOOK   | obby siang, Noob lari lalu lompat (narator: "ditertawakan satu server") | lebar + ikut → punch saat jatuh | tanda_seru + "AAAH!" | lucu
04:50–09:50 | EJEK   | Pro menertawakan Noob | lebar → push ke dekat wajah Noob | balon chat | tegang
```
5. Jadwal adegan ditempel ke jeda VO terdekat; kata dipetakan perkiraan dari panjang huruf di bagian bersuara. Jika user punya hasil alignment kata (`input/words.json`: `[{"w":"kata","s":1.2,"e":1.5}, …]` urut sesuai naskah), mesin memakainya otomatis → sinkron lebih presisi. Jujur ke user: tanpa itu sinkron kata ±0,2 dtk.

## C. Prinsip sutradara (wajib dipikirkan, bukan hiasan)
- **Narator membawa rasa, gambar membawa bukti.** Tiap adegan mengandung aksi yang bisa dipahami dengan suara dimatikan; narator menambah sudut pandang, bukan membacakan ulang gambar.
- **Tokoh utama konsisten** (id, penampilan, ekspresi khasnya). Lawan bicara berbeda siluet (rambut/hijab/kacamata/warna baju). Tanpa nametag di atas kepala (kecuali user memintanya).
- **Variasi:** hindari 3 adegan beruntun dengan ukuran bidikan, latar, dan pose sama. Ganti ukuran atau lokasi atau tempo.
- **Ruang kosong:** tokoh kecil di tengah lantai kosong terlihat lemah → dekatkan kamera atau isi dengan figuran/benda.
- **Emosi lewat tubuh:** ekspresi + pose + ikon + kamera bersama-sama. Satu saja tidak cukup untuk momen penting.
- **Rasa waktu:** gunakan `waktu` (pagi→siang→sore→malam) dan label kapsul ("Level 3", "20:00") untuk lompatan waktu. **Dua dunia:** pindah dari kamar (pemain duduk) ke dunia game (avatar) dengan transisi `iris`, supaya penonton paham itu layar game.
- **Hormati fakta:** cerita boleh fiksi, tetapi klaim fakta/angka di layar harus benar; tandai fiksi sebagai cerita bila perlu. Jangan menampilkan tokoh asli/merek nyata sebagai karikatur.
