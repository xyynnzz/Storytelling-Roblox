# Storytelling Roblox
V9.8 baseline: Python/Pillow/FFmpeg 2D block-style storytelling engine. See SKILL.md for production workflow and scripts/check_env.sh for environment checks. See PROJECT_MEMORY.md for roadmap and CONTEXT_ROUTER.md for module routing.

## V10 Animation

Aktifkan `"animasi": "v10"` di `proyek.json` untuk memakai layer gerak, gesture independen, pijakan, dan target tangan. Proyek lama mengikuti konfigurasi V9.8. Ikuti [Animation Director](SKILL.md#v10--animation-director) dan [format adegan](references/format-adegan.md#layer-animasi-v10).

[Showcase V9.8 dan V10](templates/showcase-v10/README.md) memakai naskah yang sama untuk kedua renderer. Perintah pengujian tersedia di bawah ini.

```sh
bash scripts/check_env.sh
python -m compileall -q scripts
python scripts/test_animation_v10.py
python scripts/test_motion_v8.py
python scripts/test_sideview_all.py
```
