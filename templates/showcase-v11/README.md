# Showcase Storytelling Roblox V11

[Film 70 detik](showcase.mp4) · [Contact sheet](contact-sheet.jpg) · [Camera timeline JSON](camera-timeline.json) · [Benchmark render](benchmark.json)

MP4 1920 × 1080, 30 FPS, H.264 dan AAC. V11 tampil layar penuh. Cuplikan perbandingan menempatkan V10.1 di kiri dan V11 di kanan dengan pementasan dan waktu yang sama. Musik serta efek suara berasal dari renderer. Dialog memakai balon dan gerak mulut simulasi karena rekaman dialog tidak tersedia.

| Mulai | Skenario | Pendekatan V11 |
|---|---|---|
| 00:00 | Komedi di lobi | Two shot, OTS, dan punch-in ke reaksi Saka |
| 00:14 | Petualangan di Mountain Obby | Orientasi peta, tracking Key di tangga, lalu pull-back |
| 00:28,5 | Percakapan santai di kafe | Group shot Vanesa, Vi, dan Nuy diselingi insert gelas |
| 00:42 | Misteri hutan malam | Ruang kosong, dorongan pelan ke Mak, dan detail kompas |
| 00:56 | Percakapan emosional di kota | Close-up saat Nuy berbicara, reaksi Vanesa, dan kembali ke two shot |

## Render ulang

Jalankan dari root repositori dengan FFmpeg, Pillow, dan NumPy. Kedua renderer membaca salinan `proyek.json` yang sama. Benchmark mencatat render video bisu pada resolusi asli dengan tiga pekerja dan `--draft`. Angka RSS adalah jumlah sampel memori proses renderer, pekerja, dan encoder. Proses pencampuran audio dan pembuatan cuplikan perbandingan dikecualikan.

```sh
demo="$(mktemp -d)"
git worktree add --detach "$demo/legacy" 79d941fa9d1e1712ff82b6aaace1ba7f87726e2e
mkdir "$demo/v101" "$demo/v11"
cp templates/showcase-v11/proyek.json "$demo/v101/"
cp templates/showcase-v11/proyek.json "$demo/v11/"
PYTHONHASHSEED=0 python "$demo/legacy/scripts/render.py" "$demo/v101" --draft --jobs 3
PYTHONHASHSEED=0 python scripts/render.py "$demo/v11" --draft --jobs 3
python scripts/audio.py "$demo/v11"
python templates/showcase-v11/compare.py "$demo/v101/out/video_bisu.mp4" \
  "$demo/v11/out/Storytelling-Roblox-V11-Cinematic-Camera_v1.mp4" "$demo/hasil"
cp "$demo/v11/out/camera_timeline.json" "$demo/hasil/camera-timeline.json"
```

Gunakan `python scripts/render.py <proyek> --camera-timeline` jika hanya perlu meminta daftar shot dan warning. Untuk revisi kamera, mulai dari cue yang memindahkan perhatian dan bandingkan frame sebelum serta sesudah edit.
