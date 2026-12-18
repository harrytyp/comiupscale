# Pruefbericht Build/Emulation: Issue #32 nach main gemergt (1218n)

Stand 2026-12-18, Arbeitsbaum `/opt/data/worktrees/comi-build`, Lane-Branch
`build/sichtbranches-1218n`. Kein Quelltext, keine Assets, kein `getenv`-Schalter,
kein Tag/Release, kein Issue-Kommentar, keine Issues geschlossen.

## Pruefung des Coder-Branches

Gepruefter Branch: `issue32-video-ffmpeg`, Commit
`4662cd3f` "README und setup.sh: ffmpeg-Hinweis fuer HD-Videos (#32)"
(1 Commit vor `8690285f`).

- `git diff --stat 8690285f...issue32-video-ffmpeg`: nur `README.md`,
  `setup.sh`, `reports/konform/issue32/ffmpeg_hinweis.md` (+48/-2).
- `git diff origin/main^1...origin/main -- setup.sh`: keine `getenv`-Neuheit,
  keine Aenderung an der `.ia.mp4`-Auswahl (nur Warnblock in Step 6, +4
  Zeilen: `if`, zwei `echo`, `fi`).
- `bash -n setup.sh`: Exit 0.
- `grep -ni ffmpeg README.md`: Treffer in Zeile 16 (Funktionen "HD videos")
  und Zeile 45 (Video-Abschnitt "Optional: 4K cutscenes").
- `grep -ni ffmpeg setup.sh`: Treffer in Zeilen 174-176 (Step-6-Block vor
  dem Download der 4K-Cutscenes).
- Warnzeile ohne ffmpeg (`env PATH=/nonexistent /bin/bash -c` mit dem
  Step-6-Schnipsel aus Zeilen 174-177):
  `ffmpeg not found in PATH: HD videos will fall back to 8-bit silently.` und
  `Install ffmpeg or set [comi] ffmpeg_path in scummvm.ini.` erscheinen,
  Exitcode 0, kein Abbruch.
- Gegenprobe ohne die Aenderung (alter Step-6-Block ohne `if`): keine
  Warnzeile, Exitcode 0.
- Gegenprobe mit ffmpeg im PATH (`/opt/hermes/tools/ffmpeg-9.0.1-linux-x64/bin`):
  keine Warnzeile, Exitcode 0. `setup.sh` wurde nicht komplett gestartet.
- `git diff --check`: Exit 0.

## Merge

`git merge-base --is-ancestor 4662cd3f origin/main`: Exit 0 (ancestor
bestaetigt). Der `--no-ff`-Merge liegt als Commit `4a35739d`
"Merge branch 'issue32-video-ffmpeg': Issue #32 ffmpeg-Hinweis fuer HD-Videos
in README und setup.sh" auf `origin/main` (Eltern: `8690285f` und
`4662cd3f`); keine Konflikte. Dieser Bericht kommt als Folge-Commit dazu.

## Score

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`:
`COMI: 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`
(Stand 2026-12-18T23:11:33Z).

`decisions/pending/comi-sicht-32.md` bleibt unberuehrt; #32 bleibt offen.
