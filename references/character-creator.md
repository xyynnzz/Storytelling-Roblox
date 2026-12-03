# V13.1 Phase 5.1 — Character Creator dan Persistent Registry

AI menyusun brief dari naskah dan menandai siapa yang tampak. Compiler mengenali slot pemeran di `adegan[].tokoh`, penanda `cast_present`, atau dialog `on_screen: true`. Kata dalam kalimat dialog tetap literal, termasuk nama orang yang hanya disebut. Brief yang belum digunakan tidak membuat aset. Judul ambigu menghasilkan kandidat Character ID untuk diperiksa. [Skema brief](character-creator.schema.json)

## Produksi lintas episode

```sh
python scripts/character_registry.py --registry characters compile naskah.json episode-a
python scripts/character_registry.py --registry characters compile kelanjutan.txt episode-b
python scripts/audio.py episode-a --production-sheet
```

JSON memakai schema proyek biasa dengan tambahan `character_creator`. Input teks mendukung baris `SERIES: KALONGAWI`, `EPISODE: episode-a`, `SCENE: awal | lobi | 5`, `CAST: Pak Darma | saka`, `CHARACTER: {"name":"Pak Darma","aliases":["Pak Kades"]}`, serta `Pak Darma: 0.6 | Selamat datang!`. Untuk naskah prosa bebas, AI menandai kemunculan, alias yang didukung konteks, serta detail desain ke salah satu format ini. Compiler tidak menyimpulkan identitas dari kalimat prosa secara probabilistik.

`character` pada slot aktor dapat berisi nama, alias, kode, atau objek `{"ref":"Pak Kades","outfit":"formal"}`. Aliases ditetapkan eksplisit pada brief. Gunakan Character ID jika dua karakter berbeda punya alias yang sama. Parameter seperti wajah, rambut, dan skala berasal dari aset registry. `npc_key` menentukan figur anonim yang dapat dipanggil kembali.

`registry.json` memuat index alias per seri. Manifest JSON per karakter diberi nama berdasarkan hash SHA-256 isinya. Manifest menyimpan profil, seed, konfigurasi rig dan ekspresi, voice, outfit, hubungan, versi, status, dan riwayat. Kompilasi membaca manifest pemeran yang diperlukan. Penulisan index dilindungi lock proses. Snapshot `proyek.json` menyertakan spesifikasi cast supaya render lama tetap dapat diulang secara mandiri.

## Desain dan pemeriksaan

Gunakan metode `modular`, `derivation` dengan `derive_from`, atau `original`. Komponen orisinal memakai bentuk Dynamic Asset Creator yang dibatasi pada anchor kepala, wajah, dan badan dengan geometri depan dan samping. Generator mendukung batik, sanggul, dan apron, serta konfigurasi procedural kustom. Skala seragam per usia dan tinggi dipakai oleh rig, collider, seat, IK dan batas kamera. Gaya tubuh memakai satu rig blocky yang sama. Pola outfit dan aksesori dapat berbeda antar tokoh.

Kompilasi memeriksa skala, aset, kesamaan dengan preset, tiga tampak, bounds, dan jangkauan IK. Karakter baru yang lulus mendapat lembar potret, ekspresi, outfit, dan urutan gerak dari renderer produksi. Gunakan `character_preview.py REGISTRY DESTINATION [IDS]` untuk membuat ulang lembar. Tambahkan `--video` untuk MP4 gerak 5 detik per karakter. Gunakan `--no-previews` pada kompilasi batch bila lembar dikelola terpisah.

## Siklus hidup

`update ID status approved` mencatat persetujuan dan `locked` membekukan identitas beserta outfitnya. Gunakan `update ID outfit outfit.json --name formal` untuk versi pakaian baru. Revisi memerlukan status `revision_requested`, kemudian gunakan `update ID revise patch.json` dan tinjau preview baru. Manifest lama serta snapshot episode tetap tersedia. `update ID promote "Ibu Lia"` mempromosikan NPC dan mempertahankan kode serta data bentuknya.

## Dialog

Profil berisi arahan suara, pengucapan, tempo, aksen, dan emosi. Produksi resmi memerlukan take pengguna melalui V12. Kode permanen dipakai untuk jalur rekaman meskipun slot render memakai varian outfit. Subtitle menampilkan nama karakter. TTS demo hanya tersedia dalam mode preview. Soundtrack, ambience, foley, dan efek tetap dibuat oleh Audio Director. [Showcase dan bukti kontinuitas](../templates/preview-v13.1-phase5.1/README.md)
