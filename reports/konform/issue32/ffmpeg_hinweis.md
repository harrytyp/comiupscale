# Issue #32 – ffmpeg-Hinweis fuer HD-Videos

Stand 2026-12-18, Branch `issue32-video-ffmpeg` von `origin/main` (`8690285f`).
Nur `README.md` und `setup.sh` geaendert, kein Build/Emulator/Download-Lauf.

## Diff

`README.md` (+5/-1 Zeilen):
- Zeile 16 (Funktionen-Zeile "HD videos"): `ffmpeg` in `PATH` oder
  `[comi] ffmpeg_path` in `scummvm.ini` noetig, sonst stiller 8-Bit-Rueckfall.
- Zeilen 43-47 ("Optional: 4K cutscenes"): derselbe Hinweis mit Verweis auf
  `docs/INSTALL-DETAILS.md`.

`setup.sh` (+4 Zeilen, Step 6 vor dem Video-Download, Zeilen 174-177):
```bash
if ! command -v ffmpeg >/dev/null 2>&1; then
    echo "  ⚠️  ffmpeg not found in PATH: HD videos will fall back to 8-bit silently."
    echo "      Install ffmpeg or set [comi] ffmpeg_path in scummvm.ini."
fi
```
Kein Abbruch, kein Download-Abbruch; die `.ia.mp4`-Logik bleibt unveraendert.

## Pruefung

- `grep -ni ffmpeg README.md`: Treffer Zeile 16 und 45 (Video-Abschnitte).
- `grep -ni ffmpeg setup.sh`: Treffer Zeilen 174-176 (Step-6-Block).
- `bash -n setup.sh`: Exit 0.
- Warnzeile ohne ffmpeg (PATH=`/usr/bin:/bin`, `command -v ffmpeg` leer):
  beide Warnzeilen ausgegeben, Exitcode 0.
- Warnzeile mit ffmpeg im PATH (`/opt/hermes/tools/ffmpeg-9.0.1-linux-x64/bin/ffmpeg`):
  keine Warnzeile, Exitcode 0.
- `git diff --stat origin/main..HEAD`: nur `README.md`, `setup.sh`,
  `reports/konform/issue32/ffmpeg_hinweis.md`.

## Score

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`:
`COMI: 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien` (Stand 2026-12-18).

Issue #32 bleibt offen; kein GitHub-Kommentar, keine `decisions/pending`-Datei.
