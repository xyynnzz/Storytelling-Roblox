# V11 Cinematic Camera Director PRO

Aktifkan `"kamera": "v11"` pada akar proyek atau `"kamera": {"mode": "v11"}` pada adegan. Pilih `mode: legacy` untuk shot yang masih memakai `awal` dan `gerak` kamera lama. Director tetap memakai rig Roblox Classic 2D dan koordinat dunia yang sama.

## Mengarahkan dari cerita

Tentukan informasi yang sedang ditunggu penonton. Shot pembuka menunjukkan tempat, arah, dan jarak. Setelah orientasi jelas, pilih objek atau reaksi yang paling berpengaruh. Biarkan suasana dan keadaan tokoh menentukan tempo. Genre dan emosi merupakan masukan, sehingga dua adegan dengan genre sama dapat punya liputan berbeda.

```json
{
  "kamera": {
    "mode": "v11",
    "genre": "drama",
    "minimum_hold": 1.65,
    "dialogue": [
      {"start": 2.1, "end": 5.5, "speaker": "nuy", "emotion": "sedih", "important": true},
      {"start": 7.0, "end": 10.1, "speaker": "vanesa", "important": true}
    ],
    "beats": [
      {"t": 5.55, "until": 7.0, "kind": "reaction", "targets": ["vanesa"],
       "reason": "Beri penonton waktu melihat Vanesa berpikir sebelum menjawab."}
    ]
  }
}
```

Masukan otomatis mencakup `narasi`, `emosi`, `latar`, durasi, ukuran, posisi, aksi, cue `bicara` dari V10.1, dan balon. `dialogue` menerima detik atau cue kata dan memberi informasi untuk pengambilan kamera. Pasangkan dengan cue aktor atau VO untuk gerak mulut. Penggabungan dialog pendek dan minimum hold menghindari pemotongan setiap pergantian pembicara. Aktor di setiap shot mempertahankan posisi dunia. OTS menempatkan pengamat pada sisi yang sesuai dari subjek. `important` memberi prioritas pada dialog yang penting.

Genre yang tersedia ialah `comedy`, `horror`, `adventure`, `drama`, dan `daily_life`. Beat yang tersedia ialah `establish`, `action`, `reveal`, `object`, `reaction`, `punchline`, `emotion`, `suspense`, dan `dialogue`. Isi `t`, `kata`, atau `start`. `until` menandai akhir beat dan membuka kesempatan kembali ke liputan utama. Beat bisa membawa `targets`, tipe shot, gerak, transisi, fokus, dan alasan.

## Shot library

| Shot | Tipe |
|---|---|
| Lingkungan dan eksplorasi | `extreme_wide`, `establishing`, `wide` |
| Tokoh dan gerak badan | `full_body`, `medium`, `medium_close_up` |
| Mata, wajah, atau respons | `close_up`, `extreme_close_up`, `reaction` |
| Relasi dan arah pandang | `two_shot`, `group_shot`, `over_the_shoulder`, `point_of_view` |
| Benda dan permukaan penting | `insert`, `detail` |
| Tekanan komposisional | `low_angle`, `high_angle`, `dutch_angle` |

Close-up melindungi kepala dan sengaja memotong badan. Extreme close-up membingkai mata. Wide dan full body berusaha menjaga seluruh siluet. Pada OTS, `foreground` menunjuk aktor yang diproyeksikan sebagai siluet dekat pada sisi layar. POV memakai posisi layar dan target yang dilihat, dengan pengamat di luar gambar. Low/high angle mengubah ketinggian komposisi. Dutch menambahkan roll; sudut tersebut tetap berupa rig 2D.

## Override dan timeline

Untuk penataan manual, gunakan `kamera.shots`. Shot mulai dari 0, saling berurutan, lalu tepat berakhir bersama adegan. Waktu dalam daftar input relatif ke adegan.

```json
{"id": "shot-buku", "start": 3.5, "end": 6.2,
 "type": "insert", "targets": ["buku"],
 "movement": {"type": "object_focus", "from": ["mak"], "target": ["buku"],
              "duration": 1.4, "speed": 1, "intensity": 0.9},
 "easing": "smooth", "focus": {"targets": ["buku"], "blur_from": 1, "blur": 4},
 "transition": {"type": "cross_dissolve", "duration": 0.45},
 "reason": "Pindahkan perhatian dari Mak ke buku yang akan ia ambil."}
```

| Kontrol | Nilai |
|---|---|
| Target | ID aktor atau benda, termasuk benda yang dikelola V10.1. Beri ID pada benda biasa. |
| Motion | `hold`, `pan`, `tilt`, `tracking`, `follow`, `dolly_in`, `dolly_out`, `push_in`, `pull_back`, `zoom`, `shake`, `roll`, `character_focus`, `object_focus`, `group_tracking`, `dynamic_reframing`, `punchline_zoom` |
| Easing | `smooth`, `ease_in`, `ease_out`, `linear` |
| Tempo gerak | `movement.duration`, `movement.speed`, dan `movement.intensity`. `movement.from` dan `movement.target` menentukan bidang fokus. `movement.to` dapat mengunci target x, y, zoom, roll, dan blur. |
| Koreksi pose | `position: [x,y]`, `zoom`, `offset: [x,y]` dengan pecahan layar, atau `keyframes` berisi `time` relatif ke shot dan pose target. |
| Framing | `locked: true` menghormati komposisi manual. Batas peta tetap berlaku. `bounds: [xmin,xmax,ymin,ymax]` boleh disetel per adegan. |
| Cut/transisi | `hard_cut`, `fade_in`, `fade_out`, `cross_dissolve`, `dip_to_black`, `match_cut`, `whip_pan`, `zoom_transition`, `foreground_wipe`. Atur `duration` dan `direction` bila relevan. `kamera.scene_transition` berlaku di batas adegan. `kamera.fade_out` memberi fade di akhir adegan. |

Match cut dalam adegan dapat menerima `target` dan `anchor: [x,y]` dalam pecahan layar. Dengan target bersama, titik pusat shot keluar menjadi anchor bawaan. Foreground wipe memakai matte warna dengan arah gerak; untuk transisi yang dimotivasi objek, potong ketika objek foreground melintasi gambar. Whip dan zoom paling efektif ketika arah gerak atau ukuran subjek memang berubah.

Ekspor dengan `python scripts/render.py <proyek> --camera-timeline`. Berkas `out/camera_timeline.json` memakai waktu absolut film. Setiap shot memuat ID, interval, tipe, target, posisi, zoom, gerakan, easing, fokus, transisi, alasan, keyframe, dan tiga sampel kamera. Daftar adegan mencatat dialog, genre, dan warning kontinuitas.

## Framing, depth, dan QC

Auto framing memakai estimasi siluet yang mempertimbangkan ukuran aktor, pose, posisi, lompatan, dan benda yang bergerak atau digenggam. Override `camera_box: [left,top,right,bottom]` tersedia untuk benda dengan bentuk khusus. Format portrait memakai safe area yang lebih ketat. Balon, teks, dan subtitle tetap lewat jalur overlay proyek.

Parallax mengikuti strata Living World yang sudah ada. `kamera.foreground` merujuk ID benda adegan yang dipasang pada lapisan dekat. Foreground yang bertabrakan dengan estimasi wajah dipindah ke belakang; matte OTS dipendekkan untuk melindungi wajah target. Depth blur terutama berlaku pada latar. Rack focus menggeser pembobotan target dan blur, sambil menjaga wajah tetap tajam. `atmosphere` memberi perspektif atmosfer di latar. `depth: false` mematikan efek lensa tambahan, dan `intensity` mengatur tingkat blur.

Warning mencakup hold singkat, zoom besar, potensi jump cut, eyeline yang saling menjauh, pergantian posisi layar, target yang hilang, serta foreground yang menutup wajah. Potongan ke adegan lain pada map yang sama juga diperiksa untuk posisi, arah pandang, arah gerak, dan urutan layar. Gunakan `continuity_reset: true` ketika lompatan lokasi atau waktu di map yang sama adalah bagian cerita. Timeline otomatis melarutkan beberapa hard cut yang terlalu serupa atau terlalu besar. Daftar manual tetap dapat menahan hard cut yang disengaja. Periksa contact sheet dan render pada batas shot, saat properti berpindah tangan, serta ketika seorang tokoh bergerak keluar frame.

### Batas representasi

Analysis mengikuti cue terstruktur, metadata dan heuristik naskah. V11 belum melakukan transkripsi, diarization, atau interpretasi audio bebas. Bounding box didekati dari rig dan shape, sehingga potongan ekstrem dan komposisi berlapis memerlukan pemeriksaan visual. Spasial POV, OTS, dolly, high/low, depth of field, dan foreground wipe merupakan teknik komposit 2D. Mereka memakai pergeseran framing, parallax, maupun matte. Modul belum merender kedalaman per piksel atau memutar kepala secara 3D. Ekspor timeline mencatat adegan utama; panel komik tetap memiliki timeline render lokal.
