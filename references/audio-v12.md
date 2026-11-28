# Advanced Audio Director PRO V12

## Menyiapkan produksi

Aktifkan `"audio_mode": "v12"` pada `proyek.json`. Mode bawaan memakai jalur audio legacy. Gunakan Python 3.11+, FFmpeg dengan filter `loudnorm`, NumPy dan Pillow. TTS lokal memerlukan eSpeak NG. Aktifkan `"kamera":"v11"`, `"animasi":"v10"` dan `"interaksi":"v10.1"` sesuai kebutuhan adegan.

1. Tentukan speaker, relasi, perubahan emosi, tujuan, kata yang ditekankan, dan jeda dari naskah. Simpan dialog asli ke `adegan[].dialogue`. Nama dan panjang adegan tetap mengikuti pementasan.
2. Pilih profil suara per speaker. Untuk posisi tetap, beri `start` dalam detik relatif ke adegan. Tanpa `start`, dialog mengikuti klip sebelumnya dan `pause_after`. Gunakan `overlap:true` untuk dialog silang yang disengaja, dan `important:true` untuk punchline atau beat dramatis.
3. Jalankan tahap persiapan, tinjau SRT/VTT serta warning, kemudian render dan mix.

```sh
python scripts/audio.py PROYEK --prepare --jobs 2
python scripts/render.py PROYEK --stills auto --draft
python scripts/render.py PROYEK --draft --jobs 3
python scripts/audio.py PROYEK
```

Hilangkan `--draft` untuk supersampling final. Gunakan `--scene 2` untuk mengekspor film bisu adegan kedua. Cache potongan visual V12 dibedakan berdasarkan proyek dan alignment visual. Setelah mengedit gain atau EQ, jalankan mixer kembali untuk menggunakan video bisu yang sama. Saat mengimpor take pengganti, persiapkan ulang dan periksa perubahan durasi dan edit kamera.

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

## Provider

| Adapter | Konfigurasi | Verifikasi |
|---|---|---|
| `local` | `voice` eSpeak. `STORYTELLING_ESPEAK` dapat memilih executable | eSpeak NG 1.52.0, demo Indonesia |
| `recorded` | `recording` dengan `file`, `license`, `source` dan status identitas opsional | WAV, MP3, M4A, OGG, FLAC |
| `google` | Voice dan model Gemini TTS. `GOOGLE_API_KEY` | Endpoint belum diuji |
| `openai` | Voice dan model TTS. `OPENAI_API_KEY` | Endpoint belum diuji |
| `elevenlabs` | Voice ID, model, voice settings. `ELEVENLABS_API_KEY` | Endpoint belum diuji |
| `azure` | Voice Azure. `AZURE_SPEECH_KEY` dan `AZURE_SPEECH_REGION` | Endpoint belum diuji |
| `edge` | CLI `edge-tts` dan voice terpasang | Endpoint belum diuji |
| Custom | Daftarkan callable `register_provider(name, adapter)` sebelum `prepare` | Kontrak Python |

`direction` menyimpan emosi, intensitas 0–1, tempo, proyeksi, jeda, penekanan, hubungan dan intent. Sintesis local mengeksekusi tempo dan proyeksi sambil mempertahankan pitch profil. Google dan OpenAI menerima instruksi delivery. Azure dan Edge memakai prosody rate. ElevenLabs mengandalkan voice settings yang dipilih. Aksen, tawa, bisik, dan tekanan kontekstual bergantung pada kemampuan provider dan perlu diperiksa auditori. Gunakan `--allow-cloud` hanya setelah layanan jaringan dan biaya disetujui. Simpan kredensial di environment variable.

## Rekaman eksternal, cache dan alignment

Gunakan `recording: {"file":"input/vi.wav","license":"izin produksi","source":"take 2"}` untuk klip dialog. Untuk rekaman per karakter atau percakapan lengkap, daftar sumber yang sama sekali di `audio_v12.recordings`, lalu referensikan nama rekaman pada setiap dialog. Karakter juga bisa punya entri recording dengan nama speaker. Tandai speaker dan batas take lewat `trim_start` serta `trim_end` dalam detik relatif ke file. Fitur ini menerima anotasi manusia. Gunakan `bus:"narration"` untuk VO. Program mengubah audio dialog menjadi PCM mono 48 kHz untuk panning dan mix stereo.

File PCM cache dan SHA-256 disimpan pada `out/voice-cache`. Aset dari rekaman identik memiliki satu ID walau dipakai oleh beberapa speaker atau trim. Kunci cache sintesis berasal dari provider, konfigurasi profil, teks pelafalan dan arahan penyampaian. Saat mengubah model provider dengan nama sama, hapus entri cache yang relevan atau perbarui konfigurasi profil dengan versi baru.

Masukkan `words`, `phonemes` atau `visemes` berupa daftar entri `{"value":"u","start":0.25,"end":0.40}`, dalam detik relatif ke **awal klip setelah trim**. Viseme manual mengalahkan hasil pemetaan fonem. Kategori mulut Classic 2D adalah `closed`, `open`, `wide` dan `round`. Ketika hanya timestamp kata tersedia, subtitle dapat mengikuti kelompok kata dan mulut tetap mengikuti energi. Tanpa alignment, energi dihitung per 20 ms dan dipakai untuk gerak mulut. Nilai itu adalah resolusi analisis, bukan galat fonem. SRT dan VTT tanpa word alignment memakai satu cue per klip. Gunakan `subtitle` di `audio_v12` untuk `burn`, `bubble`, `font`, `color`, `outline`, `size` dan `position` (`auto`, `top`, `bottom`). Mode auto memakai perkiraan kotak wajah untuk memilih posisi. Tinjau tumpukan dialog dan objek penting secara visual, khususnya pada 9:16.

## Master Timeline dan kamera

`out/audio_master_timeline.json` memakai [JSON Schema](audio-master-timeline-v12.schema.json). `duration`, `start`, `end` dan `offset` adalah integer pada sample clock 48.000 Hz. Batas akhir eksklusif. `clip.alignment` relatif ke awal klip, sedangkan `clip.offset` menunjuk ke aset PCM. `validate()` memeriksa invariants lintas field seperti durasi aset dan batas adegan. `assets` menyimpan checksum, lisensi, file, metadata teknis dan referensi pemakai. Setelah mix, timeline juga mencatat sound cues dan keluaran kamera.

Kamera V11 menerima dialog dan emotion beat yang sudah disinkronkan. Shot manual tetap bisa digunakan. `kamera.audio_dialogue:false` mengembalikan routing cue kamera authoring untuk adegan itu. Dialog dipakai bersama aturan kontinuitas dan reaction shot V11 agar overlap atau dialog pendek tidak harus memicu cut.

## Foley, ambience dan mix

Langkah V10 memakai kontak kaki yang sama dengan animasi. Landing dan sebagian efek berasal dari event renderer. Pilih `environment_audio.surface` dengan `grass`, `dirt`, `wood`, `stone`, `concrete`, `snow`, `sand` atau `water`. Jenis langkah memiliki variasi deterministik. Cue manual di `audio_cues` mendukung bus, jenis, start/end relatif, speaker sumber, listener, pan, distance, occlusion, reverb, gain dan fade. Cue berkas menerima file, license, offset dan loop. Tempatkan cue pintu, furnitur, pakaian, kendaraan dan serah-terima pada frame kontak dari blocking adegan.

Ambience prosedural dapat dipilih dengan `environment_audio.preset`. Pilihan meliputi `city`, `forest`, `mountains`, `cafe`, `school`, `home`, `lobby`, `crowd`, `wind`, `rain`, `river`, `waterfall`, `birds`, `traffic` dan `night`. Ini berupa tekstur sintetis. Isi `environment_audio.weather` dengan `rain` atau `wind` sebagai titik integrasi awal V14. Untuk cuaca yang berubah dalam adegan, gunakan beberapa audio cue ambience dengan fade. Pemrosesan spasial menggunakan panning stereo, posisi relatif kamera atau karakter, atenuasi dan pantulan indoor sederhana. Dialog utama punya batas minimal atenuasi.

Setel `musik:"auto"` untuk cue musik prosedural sesuai genre. Gunakan `musik:"none"` untuk jeda dramatis dan cue music eksplisit untuk fade dan overlap. Bus dialogue, narration, foley, sfx, ambience dan music dapat diatur lewat `audio_v12.mix`, dengan `automation` per bus berisi pasangan `at` (detik absolut) dan `gain`. Mixer memberi koreksi RMS untuk dialog, ducking musik, EQ, kompresi dan normalisasi loudness. `noise_reduction` opsional memakai FFmpeg `afftdn`. Target bawaan -14 LUFS dan -1 dBTP. Periksa master WAV dan AAC terukur serta warning dalam `audio_quality_report.json`. Stem FLAC stereo 48 kHz dipisah per bus dan per karakter. Master WAV stereo PCM 24-bit dan AAC/M4A tersedia di `out/`.

## Batas implementasi

Direction lokal adalah rule-based dengan cue naskah. Alignment word dan phoneme memerlukan data impor, dan showcase memakai energi dan timing klip. Duduk, berdiri, pengambilan, peletakan dan serah-terima memakai cue kontak V10.1. Jenis pintu dan kendaraan perlu cue manual. Sumber spasial dan occlusion merupakan aproksimasi 2D. Pemeriksaan kontinuitas berbasis aturan dan metrik sinyal. Mixing memproses bus di RAM. Render selektif dan cache dialog tersedia, sementara pemrosesan mix panjang dan reuse stem individual masih dapat ditingkatkan.
