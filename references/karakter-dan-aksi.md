# Avatar blok (gaya Roblox) — rig, ekspresi, pose, casting

**Gaya:** BLOCKY flat-vector ala avatar game blok. Kepala kotak membulat berkulit, badan/lengan/kaki balok (lengan dua ruas bersudut tumpul, "tangan" = ujung lengan berkulit), rambut ber-highlight, mata oval hitam berkilau, pipi merona, mulut huruf-D merah, sepatu = ujung kaki berwarna, bayangan lembut di lantai.
**Kulit:** field `kulit` per tokoh: nama `pucat` `terang` `kuning_langsat` `sawo` `sawo_tua` `coklat` atau `[r,g,b]`, mis. `{"dasar":"dreams","kulit":"sawo"}`.
**Seragam (opsional):** `{"dasar":"dreams","seragam":true}` mengganti pakaian jadi kemeja putih + dasi + celana/rok abu-abu (untuk cerita yang menyelipkan sekolah). Opsi lain: `lengan` (`pendek`|`panjang`), `tambal` (celana patchwork), `kelinci` (tas boneka), `hoodie`, `selempang`, `headphone`.
Mulut **bergerak mengikuti energi suara VO** pada tokoh yang `bicara`. Berkedip tiap ±3 dtk, bernapas pelan.
**Jangan mengubah gaya** ini kecuali user meminta. Lihat semuanya: `python3 scripts/galeri.py galeri.png --semua`.

## Tokoh bawaan (`tokoh` di proyek.json)
**Tokoh utama (7: Dreams, Saka, Vanesa, Vi, Nuy, Mak, Key; rincian Saka di SKILL.md):** **`dreams`** (cowok, rambut hijau berantakan + headphone, hoodie + sweater belang; **tokoh utama default**) · **`vanesa`** (cewek, rambut panjang ash-blonde + jepit bintang, tas kelinci; **lawan main/teman utama**) · **`vivy`** (alias `vi`; cewek, rambut hitam panjang bergelombang, kacamata merah-putih di kepala, jepit bunga, tank top merah dengan huruf m + bawahan krem, sepatu merah, tas stroberi hati; **tokoh utama ketiga**, wajah lebih detail: mata berkilau, bulu mata, pipi merona). **`saka`** (cowok 22, teman Dreams; topi putih bercoret wajah, rambut hitam acak, kacamata kotak hitam, hoodie putih + dasi merah, celana pendek putih, tas botol pink polos) · **`nuy`** (cewek 20; rambut ash-taupe lurus berponi + pita hitam besar, mata biru, blazer hitam + pita putih, rok kotak, kaki putih bergaris hitam, tas kelinci hitam berhati) · **`mak`** (alias `matcha`; cewek 20; topi putih dengan emblem atlet generik, rambut hitam panjang bergelombang, atasan knit putih cheongsam, celana lebar putih berenda) · **`key`** (cewek 18, teman dekat; topi putih berbintang abu, dua kuncir hitam berponi, tank top belang mint, celana krem motif kucing, ransel beruang). **NPC / pemeran pendukung:** **`noob`** (kulit kuning, kaos biru, celana hijau, botak: pemain baru yang polos) · **`pro`** (jambul hitam, kacamata, hoodie hitam: pemain jago/rival/troll) · **`kiki`** (hijab pink, atasan kuning, rok biru: teman satu tim) · `bayu` (keriting + headphone, kaos oranye: si jahil/kocak) · `mira` (bob coklat, atasan ungu: pemain misterius) · `admin` (jas hitam + dasi merah, kacamata: moderator/penengah) · dunia nyata: `ayah` · `ibu` (hijab hijau) · `adik` (kecil, skala 0.8). Guru/tokoh dewasa lain: modifikasi `ayah`/`ibu`.

**Peran cepat:** pemain baru → `noob` · jago sombong → `pro` · sahabat → `vanesa`/`vivy`/`key`/`kiki` · penengah → `admin` · ortu yang memanggil → `ibu`/`ayah`.

Pemeran sendiri / modifikasi:
```json
"tokoh": { "dreams": "dreams", "vanesa": "vanesa", "vivy": "vivy",
           "dito":  {"dasar": "bayu", "rambut": "rapi", "kemeja": "kuning", "nama": "Dito"},
           "wati":  {"dasar": "kiki", "hijab": "ungu", "hijab_tua": [140,100,200], "kacamata": true} }
```
Field: `rambut` (`jambul keriting rapi botak kuncir bob uban acak`; khusus tokoh utama: `dreams vanesa vivy nuy mak key`; `acak` dipakai Saka) · `rambut_warna` · `hijab` + `hijab_tua` · `kemeja` · `kemeja_garis` · `dasi` (warna/null) · `bawah` (`celana`/`rok`) · `bawah_warna` · `sepatu` · `headphone` · `hoodie` · `selempang` · `garis_tebal` · `lengan_warna` · `ransel` · `kacamata` · `kumis` · `jenggot` · `peci` · `topi` · `bulu_mata` · `skala` · `mata_warna` (iris berwarna, perlu `wajah_detail`) · `pita` · `topi_bintang` · `rok_kotak` · `kaki_warna` + `kaki_garis` (kaki berbalut warna/garis di bawah rok) · `kelinci_warna` · `tas_beruang` · `kancing_cina` · `renda` · `motif_kucing` · `tanpa_lengan` · `celana_pendek` · `kacamata: "kotak"` · `topi_coret` · `tas_botol` · `tanpa_tali` (hoodie tanpa tali).
Warna: nama (`putih hitam merah biru pink kuning hijau ungu oranye coklat abu navy krem …`) atau `[r,g,b]`.
Tokoh yang **menjadi tokoh utama konsisten di semua adegan** (id sama, penampilan sama). Tokoh figuran: preset berbeda, jangan ganti-ganti warna.

## Ekspresi (`ekspresi`)
`senang` `tenang` `tertawa` `kaget` `marah` `mikir` · `sedih` `malu` `ngantuk` `menguap` `tidur` `semangat` `panik` `bangga` `jahil` `cemberut` `cemas` `lega` `terpana` `datar`
(alias: senyum=tenang, kecewa=sedih, bingung=mikir, ketawa=tertawa, heran=kaget, kesal=cemberut, takut=panik)
Ganti ekspresi di **setiap perubahan perasaan** (tiap ±2–3 dtk); wajah yang sama 8 detik terasa mati.
`lihat: [0.9, 0.2]` menggeser pupil/wajah (melirik kucing, melihat ke pembicara).

## Pose (`pose`)
- **Berdiri/gestur:** `diam` `santai` `lambai` `lambai2` `tunjuk` `tunjuk_kiri` `tunjuk_atas` `ide` `pinggang` `jempol` `silang` `sorak` `peregangan` `garuk` `mikir` `dagu` `kaget` `sedih` `marah` `kepal` `menyerahkan` `angkat_tangan` `angkat_bahu` `tepuk` `menguap` `pegang_dada` `hormat` `memeluk` `bersandar` `membungkuk` `hormat_bendera`
- **Bergerak:** `jalan` `lari` `berjinjit` (otomatis dipakai bila ada `ke_x` dengan gaya jalan/lari)
- **Duduk (badan turun, paha mendatar ke arah `hadap`):** `duduk` `duduk_santai` `duduk_hp` `duduk_nulis` `duduk_game` `duduk_sorak`
- **Memegang:** `pegang_hp` `pegang_buku` `menulis`
- **Rebah:** `tidur` (kepala di kiri) `tidur_kanan` — taruh `x,y` sehingga kepala jatuh di bantal; di latar `kamar` pakai `x:-158, y:-167` (tokoh tidur di kasur, selimut menutupi badan). Duduk di kasur: `x:-250, y:-30`, pose `peregangan`/`kaget`.

Posisi bantu per latar (lantai y=0; tokoh duduk memakai y lantai juga):
| situasi | x | catatan |
|---|---|---|
| duduk di meja belajar | `230` | `latar: ruang_belajar`, pose `duduk_nulis`, meja menutupi kaki |
| duduk di sofa | `-200` | `latar: ruang_tamu`, `duduk_game`/`duduk_hp` |
| tidur di kasur | `-158`, `y -167` | `latar: kamar`, pose `tidur`, `selimut: true` |
| berdiri di pad SPAWN | `-250…250` | `lobi`, pad x −330…330 |
| berdiri di platform obby | `-900…600` | `obby`, bendera checkpoint x 700 |
| di pad kolektor | `940` | `tycoon` |
Jarak dua tokoh berdiri berdampingan ±300–400 satuan.

## Aksi & ikon di atas kepala
`"efek": "tanda_seru"` (kaget) · `tanya` (bingung) · `bohlam` (ide) · `hati` (suka) · `zzz` (tidur) · `keringat` (cemas) · `bintang` (pusing) · `kilau` (senang) · `not` (bersenandung). Pasangkan dengan ekspresi + gerak kamera agar terbaca.

## Dialog (hemat; storytelling dibawa narator)
- Default: **narator murni** (tanpa `bicara`), tokoh beraksi dan berekspresi. Mulut tokoh bergerak hanya bila VO adalah suara tokoh itu (mis. narator orang pertama = `dreams` bicara).
- Satu pembicara per kalimat: `"bicara": true` (atau jendela waktu) pada pembicara; yang lain `lihat` ke arah pembicara.
- Pakai **balon** untuk dialog tanpa suara tokoh (narator membacakan cerita). Balon + mulut bergerak dalam adegan yang sama hanya jika VO memang suara tokoh itu.

## Ekspresi & pose untuk cerita game (rujukan cepat)
| rasa | ekspresi | pose | ikon |
|---|---|---|---|
| semangat mulai main | `semangat` `senang` | `duduk_game` `sorak` | `kilau` |
| jatuh ke lava / fail | `panik` `kaget` | `kaget` `angkat_tangan` | `tanda_seru` |
| rage / kesal | `marah` `cemberut` | `kepal` `silang` | `keringat` |
| diejek / sedih | `sedih` `datar` | `sedih` `bersandar` | — |
| dapat ide / trik baru | `mikir` → `semangat` | `ide` `tunjuk` | `bohlam` |
| menang / checkpoint | `tertawa` `bangga` | `sorak` `jempol` `tepuk` | `kilau` `bintang` |
| minta maaf / malu | `malu` `cemas` | `garuk` `menyerahkan` | `keringat` |
| jahil / troll | `jahil` `senang` | `pinggang` `silang` | — |
Arahkan pandangan dengan `lihat` (melirik ke pemain yang diejek) — sering lebih kuat daripada dialog.


## Referensi tujuh karakter terbaru
Lihat `assets/referensi/manifest.json` untuk pemetaan seluruh lembar visual. Preset renderer 2D diperbarui; referensi bukan rig 3D.
