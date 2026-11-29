# V13.1 Phase 5 — Comic Visual Effects Director

Animated Comic memakai efek prosedural untuk memperjelas aksi, emosi, dan jeda komedi. Phase 4 dilewati. Arah Lighting, Shadow & Depth diganti dengan Comic Visual Effects & Scene Enhancement. [Konfigurasi](comic-effects.schema.json) · [Pementasan](../templates/preview-v13.1-phase5/README.md)

## Pementasan

Aktifkan `comic_fx` pada proyek atau adegan. Konfigurasi adegan menggantikan konfigurasi proyek untuk adegan tersebut. Gunakan `enabled: false` untuk versi bersih. Mulai dari intensitas `subtle`, `standard`, atau `exaggerated`. `actors` menerima pengali atau tingkat intensitas per ID pemeran. Beri satu aksen utama per beat, beri ruang bagi tatapan atau diam, lalu lakukan recovery.

```json
{
  "comic_fx": {
    "style": "standard",
    "max_active": 3,
    "actors": {"saka": "exaggerated", "vi": "subtle"},
    "disable": ["trail-saka-0"],
    "effects": [
      {"id": "run-saka-0", "color": "#fff0bb", "audio": false},
      {"id": "idea", "type": "light_bulb", "actor": "dreams", "start": 2.10,
       "duration": 0.9, "anchor": "head", "curve": "pulse"},
      {"id": "skid-word", "type": "typography", "screen": [0.30, 0.23],
       "start": 3.2, "duration": 0.7, "scale": 0.7, "text": "WUSSH!",
       "typography": "stretch", "rotation": -8, "priority": 72}
    ]
  }
}
```

Cue dapat memakai `actor`, `object`, `world` dalam unit panggung, atau `screen` sebagai pecahan lebar dan tinggi. `anchor` memilih kepala, badan, kaki, atau objek. `offset` memakai satuan desain 1080p. Simbol kepala menggunakan batas konservatif rambut dan aksesori. Renderer mempertahankan ukuran simbol dalam layar, menggesernya dari kepala lain dan subtitle, atau menyembunyikannya ketika ruang habis. Jejak dunia menggunakan proyeksi kamera, arah serta kecepatan. Latar `background` berada di belakang karakter. `behind` menempatkan gerak di belakang aktor, dan `front` menempatkan simbol sebelum overlay dialog. Gunakan `local`, `overlay`, `full` atau `reaction` untuk menata luas dan penekanan latar.

`entrance`, `curve` dan `exit` mengatur timing utama. Teks mendukung pop, bounce, shake, stretch, rotate, slide, fade, dan letters. `font` menerima file font dalam folder proyek. Gunakan teks pendek seperti “DUK!” atau “WUSSH!” untuk satu beat yang perlu penekanan. Cue bubble tersedia untuk speech, thought, whisper, shout, nervous, angry, ellipsis, dan offscreen. Pakai `bubbles: true` bila menginginkan bubble komik bersama V12. Bubble legacy tetap mengikuti pengaturan lama.

## Seleksi otomatis dan audio

Aturan memakai perpindahan aktor, ekspresi berwaktu, emosi dialog, kata pemicu, genre, aksi V13, dan physical event. Contohnya lari cepat menghasilkan jejak. Komentar sarkastis dapat diikuti ellipsis Vi setelah rekaman selesai. Gunakan `automatic: false` untuk pengarahan sepenuhnya manual, `disable` untuk menghapus satu ID otomatis, atau cue dengan ID yang sama untuk menimpanya. `priority` dan `max_active` mengatur kepadatan per layer. Template berbagi generator bentuk, sehingga variasi baru dapat disusun dengan cue berlapis serta perubahan posisi, warna, fase animasi, dan intensitas.

`start_sample` dan `end_sample` memakai clock master 48 kHz. V12 membaca cue efek berdasarkan ID dan menggabungkannya dengan foley dan mix produksi. `audio: false` meredam cue. Untuk penyesuaian gunakan `audio: {"kind":"pop","offset":0.04,"gain":0.25}`. Preset suara memakai generator lokal. Pengguna hanya menyediakan VO resmi. Musik, ambience, efek, dan mastering tetap tanggung jawab Audio Director.

Renderer mengindeks interval aktif, memakai cache bentuk dan sampel partikel deterministik, serta menggambar efek melalui tile transparan. Gunakan `render.py --scene` untuk iterasi satu adegan. `out/comic_effect_timeline.json` menyimpan cue hasil kompilasi. Regenerasi visual diperlukan saat konfigurasi efek berubah. Katalog memuat keluarga bentuk grafis. Efek shake, bounce, dan motion blur komik bekerja pada gambar efek. Afterimage menggambar pose sebelumnya untuk karakter yang ditargetkan.
