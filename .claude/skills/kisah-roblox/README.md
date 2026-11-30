# Kisah Roblox di Claude Code

## Hubungkan GitHub dan buka proyek

Jalankan di terminal dengan Git, GitHub CLI (`gh`), dan Claude Code (`claude`) tersedia.

```sh
gh auth login --hostname github.com --git-protocol https --web
gh auth status --hostname github.com
gh repo clone xyynnzz/Storytelling-Roblox -- --branch dev/v13.1-visual-overhaul
cd Storytelling-Roblox
gh pr view 6 --repo xyynnzz/Storytelling-Roblox
claude
```

Jika repositori sudah diklon, buka foldernya dan jalankan perintah berikut pada checkout yang bersih.

```sh
git fetch origin
git switch dev/v13.1-visual-overhaul
git pull --ff-only
claude
```

Claude Code membaca skill proyek dari `.claude/skills/kisah-roblox/SKILL.md`. Ketik contoh ini di chat Claude Code.

```text
/kisah-roblox Cek status Draft PR #6 dan tunjukkan preview V13.1.
```

```text
/kisah-roblox Baca naskah ini, cek Character Registry, dan siapkan Dialogue Production Sheet.
```

Untuk pemasangan pribadi, salin folder skill ke `~/.claude/skills/kisah-roblox/`. Buka Claude Code dari root Storytelling Roblox agar referensi repo tersedia. Skill memakai Git dan GitHub CLI untuk akses GitHub.
