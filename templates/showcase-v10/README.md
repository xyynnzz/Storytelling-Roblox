# Showcase Storytelling Roblox V10

[Unduh MP4 perbandingan](showcase.mp4)

1920 × 1080, 30 FPS, 31,5 detik. Video bisu dengan balon dialog dan gerak mulut simulasi.

| Waktu | Map | Pementasan |
|---|---|---|
| 00:00 | Grand Hub | Dreams berjalan, berbicara, dan melambai kepada Saka |
| 00:04,5 | Dance Plaza | Vi berlari di tampak depan, menggerakkan kepala dan menunjuk |
| 00:09 | Mountain Obby | Key melompat dan mendarat pada dua platform |
| 00:13,5 | City Park | Nuy duduk dan berdiri di tampak samping |
| 00:18 | Hutan | Mak mengganti ekspresi, melirik, dan memberi dua gesture |
| 00:22,5 | Block Cafe | Vanesa mengambil kado dan menyerahkannya kepada Saka |
| 00:27 | Dance Plaza | Dreams dan Key duduk, bangkit, dan saling menyapa |

Kiri dirender dari baseline V9.8 `9299870b884709a0ebb6711b1eeabd8d3693a69a`. Kanan dirender dari branch V10. Keduanya memakai `proyek.json` yang sama untuk memperlihatkan bagaimana setiap renderer menangani cue. Render V9.8 mengabaikan field baru. Tiap panel dirender pada 960 × 900 dan kemudian digabung dalam kanvas 1920 × 1080.

## Render ulang

Jalankan dari root repositori V10 dengan FFmpeg dan dependensi proyek tersedia. Gunakan direktori sementara baru agar potongan video di-cache per renderer.

```sh
demo="$(mktemp -d)"
git worktree add --detach "$demo/baseline" 9299870b884709a0ebb6711b1eeabd8d3693a69a
mkdir "$demo/v98" "$demo/v10"
cp templates/showcase-v10/proyek.json "$demo/v98/"
cp templates/showcase-v10/proyek.json "$demo/v10/"
PYTHONHASHSEED=0 python "$demo/baseline/scripts/render.py" "$demo/v98" --draft
PYTHONHASHSEED=0 python scripts/render.py "$demo/v10" --draft
font=assets/fonts/Poppins-Bold.ttf
ffmpeg -filter_complex_threads 2 -i "$demo/v98/out/video_bisu.mp4" -i "$demo/v10/out/video_bisu.mp4" \
  -filter_complex "[0:v][1:v]hstack=inputs=2,pad=1920:1080:0:106:color=0x151b2b,drawbox=x=958:y=106:w=4:h=900:color=0x151b2b:t=fill,drawtext=fontfile=$font:text='STORYTELLING ROBLOX':fontcolor=white:fontsize=38:x=(w-tw)/2:y=10,drawtext=fontfile=$font:text='V9.8  /  BASELINE':fontcolor=0xc0cbe3:fontsize=28:x=34:y=65,drawtext=fontfile=$font:text='V10  /  ANIMATION':fontcolor=0x9beac8:fontsize=28:x=994:y=65,drawtext=fontfile=$font:text='SKENARIO SAMA   /   TAMPAK DEPAN DAN SAMPING   /   30 FPS':fontcolor=0xc0cbe3:fontsize=24:x=(w-tw)/2:y=1027" \
  -c:v libx264 -preset fast -crf 18 -pix_fmt yuv420p -an -movflags +faststart "$demo/comparison.mp4"
git worktree remove "$demo/baseline"
```
