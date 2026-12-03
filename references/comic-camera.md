# V13.1 Phase 6 — Animated Comic Camera Director

Pilih `kamera.mode: comic` per adegan atau `kamera: comic` di proyek. Mode V11 tetap tersedia. Mode komik memakai shot, movement, easing, projection, continuity, audio dialogue windows, serta transisi V11. Depth dan blur dimatikan secara default.

Planner membuka ruang adegan, menahan percakapan biasa, lalu memilih perubahan yang memengaruhi cerita. Perpindahan besar dapat memicu full-body tracking. Pegangan benda menggunakan waktu kontak V13, termasuk pose dan posisi benda di tangan. Ekspresi, simbol, dan jeda pendengar menjadi alasan untuk close-up atau reaction. Tanda seru komedi dapat memicu punchline zoom. Shot kamera tetap memakai sumbu layar 2D.

## Override

Tambahkan `kamera.beats` untuk aksen editorial pada planner otomatis. Gunakan `kamera.shots` untuk timeline eksplisit tanpa celah. Semua tipe shot V11 tetap tersedia. `minimum_hold` memberi jarak antarbeat otomatis. Contoh beat berikut memberi dua panel reaksi.

```json
{
  "mode": "comic",
  "beats": [
    {"start": 4.2, "kind": "reaction", "targets": ["saka", "vi"],
     "presentation": {"type": "split"},
     "transition": {"type": "comic_panel", "duration": 0.30},
     "reason": "Pasangkan wajah datar Vi dengan respons Saka."}
  ]
}
```

- `presentation.type: freeze` menerima `at` relatif terhadap awal shot dan `hold` 0,06–0,50 detik. Frame gambar ditahan sebentar. Clock produksi, subtitle, kepemilikan benda, dan audio tetap berjalan. Gunakan pada pose jelas atau jeda sebelum dialog.
- `presentation.type: split` menerima dua aktor dari `actors` atau `targets`. Landscape memakai panel berdampingan dan portrait memakai panel bertumpuk. Urutkan panel sesuai urutan perhatian penonton.
- `comic_panel` menerima durasi dan arah seperti transisi V11. Gunakan pada shot atau `scene_transition`. Untuk dolly dramatis pakai `push_in` atau `zoom` dengan durasi yang sesuai.
- Batas kepala dan aksesori memakai perkiraan siluet rig. Cakupan kamera memberi ruang ekstra ketika ada cue kepala atau bubble. Cakupan aksi memperhitungkan tangan saat reach aktif dan benda terkelola. Extreme close-up merupakan crop mata yang disengaja. Komposisi terlalu rapat tetap dapat menggeser atau menyembunyikan simbol melalui aturan anti-tumpang-tindih Phase 5.

Timeline JSON menambahkan `director`, interval master 48 kHz, sumber pemicu, dan parameter presentasi bagi shot komik. Ketika kamera menahan gambar atau membagi layar, subtitle V12 tetap digambar sekali pada output film. Pengguna hanya menyediakan VO. Audio Director menangani musik, ambience, foley, dan efek suara.

[Preview Piala Warung](../templates/preview-v13.1-phase6/README.md)
