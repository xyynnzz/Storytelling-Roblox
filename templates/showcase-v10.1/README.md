# Showcase Storytelling Roblox V10.1

[Unduh showcase MP4](showcase.mp4)

1920 × 1080, 30 FPS, 51,5 detik. Audio memakai musik dari renderer dan efek suara. Percakapan ditampilkan lewat balon dan gerak mulut simulasi.

| Waktu | Map | Aksi |
|---|---|---|
| 00:00 | Grand Hub | Saka mencari jalur mengitari peti dan air mancur |
| 00:07,5 | Block Cafe | Dreams mengambil gelas dari meja dan menyerahkannya ke Saka |
| 00:15,5 | Ruang tamu | Vanesa mendekati sofa, duduk, lalu berdiri |
| 00:22,5 | Mountain Obby | Key berjalan menanjak dan menapak di anak tangga |
| 00:29,5 | Block Cafe | Nuy bicara sambil berjalan dan Saka masih membawa gelas |
| 00:36,5 | Hutan | Mak mengambil buku dari meja dan kado dari lantai dengan tangan berbeda |
| 00:44 | Dance Plaza | Vi menghindari peti dan koper, lalu berbalik |

Render ulang dari root repositori. Gunakan direktori kerja baru agar cache video dan audio sesuai dengan versi proyek.

```sh
demo="$(mktemp -d)"
cp templates/showcase-v10.1/proyek.json "$demo/"
PYTHONHASHSEED=0 python scripts/render.py "$demo" --draft --jobs 3
python scripts/audio.py "$demo"
```

Jika ada rekaman dialog, isi `vo` dan sesuaikan `narasi` serta cue yang terkait agar durasi adegan mengikuti rekaman.
