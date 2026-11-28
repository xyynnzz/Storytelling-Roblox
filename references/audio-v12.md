# Advanced Audio Director PRO V12

## Menyiapkan produksi

Aktifkan `"audio_mode": "v12"` pada `proyek.json`. Mode VO V12 bawaan adalah `official`. Pengguna menyediakan take VO dialog karakter. Advanced Audio Director memasok seluruh audio pendukung dan menghasilkan mix serta master. Gunakan Python 3.11+, FFmpeg, NumPy dan Pillow. Aktifkan kamera V11, animasi V10, dan interaksi V10.1 sesuai kebutuhan adegan.

1. Beri `adegan[].id` yang stabil. Isi `dialogue[]` dengan `id`, `speaker`, dan `text`. Tambahkan `emotion`, `intensity`, `emphasis`, `intent`, `relationship`, `pause_after` dan `overlap` bila relevan. Setel `bus:"narration"` untuk narasi. Simpan dialog asli untuk subtitle.
2. Jalankan `audio.py PROYEK --prepare` untuk mengekspor [Dialogue Production Sheet](#dialogue-production-sheet) dan memeriksa take. Jika masih ada yang kurang, `out/voiceover_status.json` berisi `awaiting_voiceover` dan daftar jalur yang dibutuhkan.
3. Setelah menerima take, jalankan kembali `--prepare`, periksa timing baru, lalu render dan mix.

```sh
python scripts/audio.py PROYEK --prepare --jobs 2
python scripts/render.py PROYEK --stills auto --draft
python scripts/render.py PROYEK --jobs 3
python scripts/audio.py PROYEK
```

Output resmi adalah `out/film.mp4`. Gunakan `--draft` untuk preview kualitas visual atau `--scene 2` untuk film bisu adegan kedua. Setelah mengubah mixing saja, mixer dapat memakai film bisu yang sama. Setelah mengganti take, jalankan kembali tahap persiapan dan render supaya audio dan gambar memakai timing yang sama.

## Dialogue Production Sheet

`audio.py PROYEK --production-sheet` menulis `out/dialogue_production_sheet.csv` dan `out/dialogue_production_sheet.json` tanpa menyiapkan audio. Lembar berisi Scene ID, Character ID, Dialogue ID, teks, panduan pelafalan, intonasi, emosi, intensitas, penekanan, relasi, dan jalur setiap take.

Letakkan satu rekaman pada `input/voiceover/<scene_id>/<character_id>/<dialogue_id>.wav`, atau ganti ekstensi dengan `.mp3` atau `.m4a`. Contoh untuk Key pada dialog `peta-02` di adegan `lobi` adalah `input/voiceover/lobi/key/peta-02.m4a`. Pencocokan memakai tiga ID tersebut. Satu ID dapat dipakai ulang di adegan atau karakter lain. Beberapa berkas dengan tiga ID yang sama perlu diselesaikan saat memilih take. Gunakan huruf ASCII, angka, tanda hubung, atau garis bawah untuk ID. Bila ID adegan kosong, sistem memakai nomor urut seperti `scene-01`.

## Voice Bible

`assets/audio/voices.json` berisi profil persisten dan opsi render. `voice_id` menaungi identitas editorial dan dipakai untuk pemeriksaan kontinuitas. `identity_status: demo` menandai seluruh suara sintetis bawaan. Zen Dian hanya terdaftar di audio.

| Karakter | Arahan |
|---|---|
| Dreams | Laki-laki muda, tenang, informatif, tempo sedang. Menjelaskan dengan jelas. |
| Saka | Laki-laki, pitch lebih tinggi, tajam dan keras. Tempo cepat, percaya diri, mudah meledak. |
| Vanesa | Perempuan muda, santai, sinis. Tekanan ringan ketika menyindir Saka. |
| Vi / Vivy | Perempuan, datar, intonasi minimal. Komedi lewat komentar pendek. |
| Nuy | Perempuan remaja, aksen Medan tipis. Aku, kau, Bang dan Kak sesuai lawan bicara. |
| Mak / Matcha | Perempuan muda 20-an, dominan Jakarta dengan Jawa tipis. Gua dan lo, cepat dan cerewet, tegas serta peduli. |
| Key | Perempuan remaja, imut, lembut, manja. Menyebut diri Key, menyapa Bang/Kak diikuti nama. |
| Zen Dian | Laki-laki muda ramah, ringan dan airy. Pitch di bawah Saka, cepat dan antusias. |

Gunakan `audio_v12.voices` untuk NPC, karakter kustom dan pemetaan provider per proyek. NPC baru memerlukan profil lengkap dengan ID unik. Referensi audio opsional dengan persetujuan pemilik rekaman dan izin penggunaan. Field `reference_audio` mendokumentasikan referensi dan belum dipakai untuk cloning. Override pelafalan diterapkan ke teks sintesis saja. Untuk bahasa Indonesia, `Key` menjadi `Kéy` dan telah diuji sebagai `k'Ej` pada eSpeak NG. Patuhi pilihan kata Voice Bible saat menulis, termasuk dialog yang diimpor.

## Mode dan rekaman eksternal

| Mode | Sumber suara | Keluaran |
|---|---|---|
| `official` (bawaan) | Take eksternal pengguna | `awaiting_voiceover` sampai lengkap, lalu `voiceover_ready` dan `out/film.mp4` setelah render |
| `preview` | Rekaman yang tersedia atau eSpeak lokal | `preview` dan `out/preview.mp4` setelah render |

Setel `audio_v12.voiceover_mode: "preview"` secara eksplisit untuk preview sementara. Adapter Google, OpenAI, ElevenLabs, Azure dan Edge tetap tersedia sebagai kode adapter. Pipeline produksi dan preview memakai kebijakan sumber pada tabel. Simpan kredensial di environment variable untuk penggunaan adapter di luar pipeline. Arahan performa menjaga tempo dan intonasi sebagai panduan untuk pengguna saat merekam.

Untuk impor manual, gunakan `recording: {"file":"input/vi.wav","license":"izin produksi","source":"take 2"}`. Tetapkan `audio_v12.recordings` untuk referensi rekaman yang dipakai berulang. Untuk rekaman kelompok yang telah dianotasi pengguna, pakai `trim_start` dan `trim_end` untuk menunjuk bagian take secara eksplisit. Impor manual juga mendukung OGG dan FLAC. Take hasil pencocokan otomatis dipakai utuh.

File PCM cache dan SHA-256 disimpan pada `out/voice-cache`. Aset dari rekaman identik memiliki satu ID walau dipakai oleh beberapa speaker atau trim. Kunci cache sintesis berasal dari provider, konfigurasi profil, teks pelafalan dan arahan penyampaian. Saat mengganti take, jalankan `--prepare` agar checksum dan aset yang sesuai dipilih kembali. Simpan take resmi di luar Git.

Masukkan `words`, `phonemes` atau `visemes` berupa daftar entri `{"value":"u","start":0.25,"end":0.40}`, dalam detik relatif ke **awal klip setelah trim**. Viseme manual mengalahkan hasil pemetaan fonem. Kategori mulut Classic 2D adalah `closed`, `open`, `wide` dan `round`. Ketika hanya timestamp kata tersedia, subtitle dapat mengikuti kelompok kata dan mulut tetap mengikuti energi. Tanpa alignment, energi dihitung per 20 ms dan dipakai untuk gerak mulut. Nilai itu adalah resolusi analisis, bukan galat fonem. SRT dan VTT tanpa word alignment memakai satu cue per klip. Gunakan `subtitle` di `audio_v12` untuk `burn`, `bubble`, `font`, `color`, `outline`, `size` dan `position` (`auto`, `top`, `bottom`). Mode auto memakai perkiraan kotak wajah untuk memilih posisi. Tinjau tumpukan dialog dan objek penting secara visual, khususnya pada 9:16.

## Timing berdasarkan take

Jadwal resmi mengukur durasi dekode setiap take pada 48 kHz. Dialog yang lebih panjang menggeser dialog berikutnya untuk mempertahankan jeda, kecuali overlap ditandai secara eksplisit. Adegan bertambah panjang sesuai kebutuhan dan adegan setelahnya ikut bergeser. Durasi adegan yang ditulis adalah durasi minimum. `audio_v12.voiceover_tail` menambah ruang di belakang dialog terakhir (bawaan 0,25 detik). Pose dan ekspresi yang perlu bereaksi tepat waktu dapat mengikuti awal atau akhir dialog.

```json
{
  "aksi": [
    {"t":{"voiceover":"peta-02","edge":"start"},"pose":"mikir"},
    {"t":{"voiceover":"peta-02","edge":"end","offset":0.15},"pose":"sorak"}
  ]
}
```

Gunakan objek anchor yang sama pada waktu cut kamera atau cue lainnya. `character` membedakan Dialogue ID yang dipakai oleh beberapa karakter dalam adegan yang sama. Cue dengan detik tetap mempertahankan posisi relatif pada adegan. Ekspresi dari arahan emosi aktif selama klip resmi, dengan opsi `dialogue[].expression` untuk memilih ekspresi eksplisit. Jeda klip kembali memakai ekspresi adegan.

## Master Timeline dan kamera

`out/audio_master_timeline.json` memakai [JSON Schema](audio-master-timeline-v12.schema.json). `duration`, `start`, `end` dan `offset` adalah integer pada sample clock 48.000 Hz. Batas akhir eksklusif. `clip.alignment` relatif ke awal klip, sedangkan `clip.offset` menunjuk ke aset PCM. `validate()` memeriksa invariants lintas field seperti durasi aset dan batas adegan. `assets` menyimpan checksum, lisensi, file, metadata teknis dan referensi pemakai. Setelah mix, timeline juga mencatat sound cues dan keluaran kamera.

Kamera V11 menerima dialog dan emotion beat yang sudah disinkronkan. Shot manual tetap bisa digunakan. `kamera.audio_dialogue:false` mengembalikan routing cue kamera authoring untuk adegan itu. Dialog dipakai bersama aturan kontinuitas dan reaction shot V11 agar overlap atau dialog pendek tidak harus memicu cut.

## Foley, ambience dan mix

Langkah V10 memakai kontak kaki yang sama dengan animasi. Landing dan sebagian efek berasal dari event renderer. Pilih `environment_audio.surface` dengan `grass`, `dirt`, `wood`, `stone`, `concrete`, `snow`, `sand` atau `water`. Jenis langkah memiliki variasi deterministik. Cue manual di `audio_cues` mendukung bus, jenis, start/end relatif, speaker sumber, listener, pan, distance, occlusion, reverb, gain dan fade. Cue berkas menerima file, license, offset dan loop. Tempatkan cue pintu, furnitur, pakaian, kendaraan dan serah-terima pada frame kontak dari blocking adegan.

Ambience prosedural dapat dipilih dengan `environment_audio.preset`. Pilihan meliputi `city`, `forest`, `mountains`, `cafe`, `school`, `home`, `lobby`, `crowd`, `wind`, `rain`, `river`, `waterfall`, `birds`, `traffic` dan `night`. Ini berupa tekstur sintetis. Isi `environment_audio.weather` dengan `rain` atau `wind` sebagai titik integrasi awal V14. Untuk cuaca yang berubah dalam adegan, gunakan beberapa audio cue ambience dengan fade. Pemrosesan spasial menggunakan panning stereo, posisi relatif kamera atau karakter, atenuasi dan pantulan indoor sederhana. Dialog utama punya batas minimal atenuasi.

Setel `musik:"auto"` untuk memilih suasana dari genre, emosi dialog, waktu atau lokasi. Generator mengatur variasi progresi akor, lead, tempo, dan nada dasar dari identitas cerita. Take baru dapat mengubah durasi cue tanpa mengubah aransemen. Sumber dan beat marker tercatat di Audio Master Timeline. Cue berkas dapat dipakai jika aset tersedia dan lisensinya dicatat. Berkas yang hilang atau cue tanpa lisensi memakai fallback prosedural dan alasan fallback tercatat di timeline. Cuaca dapat mengikuti `environment_audio.weather` atau waktu efek visual `hujan` dan `salju`. Cue komedi dan suspense bisa dipicu pada akhir dialog penting, di samping cue transisi kamera dan foley yang sudah tersedia. Gunakan `musik:"none"` untuk jeda dramatis dan cue music eksplisit untuk fade dan overlap. Bus dialogue, narration, foley, sfx, ambience dan music dapat diatur lewat `audio_v12.mix`, dengan `automation` per bus berisi pasangan `at` (detik absolut) dan `gain`. Mixer tetap menyediakan ducking musik dan pengaturan level bus. Pada VO resmi, mode bawaan mempertahankan kanal mono/stereo, pitch dan tempo. Master memakai gain global yang dibatasi true peak. Biarkan `audio_v12.mix.approved_voice_processing` bernilai false kecuali pengguna menyetujui pemrosesan tambahan seperti EQ, kompresi, RMS leveling, occlusion, atau noise reduction. Target bawaan sekitar -14 LUFS dan true peak maksimal -1 dBTP. Periksa master WAV dan AAC terukur serta warning dalam `audio_quality_report.json`. Stem FLAC stereo 48 kHz dipisah per bus dan per karakter. Master WAV stereo PCM 24-bit dan AAC/M4A tersedia di `out/`.

## Batas implementasi

Direction lokal adalah rule-based dengan cue naskah. Alignment word dan phoneme memerlukan data impor, dan showcase memakai energi dan timing klip. Duduk, berdiri, pengambilan, peletakan dan serah-terima memakai cue kontak V10.1. Jenis pintu dan kendaraan perlu cue manual. Sumber spasial dan occlusion merupakan aproksimasi 2D. Pemeriksaan kontinuitas berbasis aturan dan metrik sinyal. Mixing memproses bus di RAM. Render selektif dan cache dialog tersedia, sementara pemrosesan mix panjang dan reuse stem individual masih dapat ditingkatkan.
