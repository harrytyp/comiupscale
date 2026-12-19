# Merge-Bericht Build/Emulation Issue #36 (Raum 9)

Stand: 2026-12-19. Lane-Branch `build/issue36-revert-fix-1219`
(Kopf `aa229470`), Arbeitsbaum `/opt/data/worktrees/comi-build`.
`git fetch --prune origin` ausgefuehrt. Kein neuer `getenv`-Name, keine Assets,
nichts geloescht oder verschoben, kein Tag, kein Release. Fremde
Arbeitsbaum-Aenderungen (`FixFiles.bat`-EOL, `opencode.json`, `run/`) blieben
unberuehrt; Build-Verzeichnis und `build.log` sind untracked und nicht im
Commit. Kein neuer Sichtlauf und kein neuer Vision-Gate-Aufruf.

## Gate-Beleg (bereits auf main, nicht neu aufgerufen)

- Dateien auf `origin/main`: `reports/sicht/36-hdfontoff/vision_gate/ergebnis.json`
  und `montage.png`, dazu `reports/sicht/36-hdfontoff/meta.json`,
  `ausrichtung.txt`, `messung.txt`, `textpixel_messung.txt`.
- `ergebnis.json`: `"status": "bestanden"`, Exit 0, `"ja_nein": "ja"`,
  `"status_text": "beide Modelle einig: ja"`, `"zeit": "20261219-044321"`,
  `"raum": "9"`, Fenster `[400, 760, 480, 120]`. Beide Modelle
  (`xiaomi/mimo-v2.6-flash`, `xiaomi/mimo-v2.6-pro`) antworteten `ja`
  (Hover-Text `Heliumballons` ueber dem offenen Inventarbrett sichtbar, Brett
  unverdeckt und unverschoben).
- Sichtpaar `h00034/r00034` (F=103): `meta.json` Raum 9,
  `hdfontoff=true`, `ausrichtung.txt` sicher, Korrelation **0.962**,
  Abweichung **182068** Pixel >25. Textpixel im Fenster: **1860** HD
  (mit Fix) gegen **640** 8-Bit; vorher 0, ohne Brett 2561.

## Merge auf origin/main

- `origin/main` vorher: `7f7d7c1b` ("Merge branch 'analyse60-opengl'").
- Merge-Commit: `782277a8`
  ("Merge branch 'build/issue36-revert-fix-1219': Fix #36 Hover-Text ueber
  HD-Inventarbrett (Gate Exit 0)"), Eltern `7f7d7c1b` (main) und `aa229470`
  (Lane-Branch, enthaelt den Fix-Inhalt aus `d4f6f830` sowie die Belege).
- Inhalt des Branches gegen die Merge-Basis: nur
  `scummvm/fork/engines/scumm/gfx.cpp` (+135/-32) plus Belege unter
  `reports/`; keine Aenderung an `hd/`, `release/`, `decisions/`, `used/`,
  `todo/`, `archive/`, `harness/`, `scripts/`.

## Pflichtbeweise auf origin/main

- `git grep -n hdPreBlastTextPixels origin/main -- scummvm/fork/engines/scumm/gfx.cpp`
  findet die Kernzeile:
  `origin/main:scummvm/fork/engines/scumm/gfx.cpp:837:static byte *hdPreBlastTextPixels = nullptr;`
  (weitere Treffer u.a. Zeile 5872 `if (hdInvBoardDrawn && hdPreBlastTextValid && hdPreBlastTextPixels && hdInvBoardSurf)`).
- `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` = **21** (auch auf
  `origin/main` = 21, keine neuen `getenv`-Namen).
- `git diff --check` = rc 0.

## Build und Regression

- Konfiguration im Lane-Verzeichnis `scummvm/fork/build-x11` frisch mit den
  Flags aus `config.log` (`--opengl-mode=none --disable-nasm
  --disable-all-engines --enable-engine=scumm --enable-engine=scumm-7-8
  --with-sdl-prefix=/opt/data/tmp/sdl-x11
  --with-png-prefix=/opt/data/local/comi-hd-repo/build/install/native-prefix
  --with-zlib-prefix=/opt/data/local/comi-hd-repo/build/install/native-prefix`).
- Build ueber `/opt/data/projects/comi-hd/autopilot/build-lane.sh`
  (`flock` auf `build.lock`, `make -j1`, ccache 4.11.2,
  `CCACHE_DIR=/opt/data/cache/ccache`): **BUILD_RC=0**, `LINK scummvm`.
  Binary `scummvm/fork/build-x11/scummvm`, sha256
  `6e5e0a1860e96749fb34f6bb68dfcce60fe378b281074469331ccc83c5add195`.
- Regression (`/opt/data/local/comi-hd-repo/venv/bin/python3
  /opt/data/projects/comi-hd/harness/regress.py
  /opt/data/projects/comi-hd/harness/baseline.json` im Haupt-Repo-Baum, da
  der Lane-Worktree sparse ohne `reports/sicht` ist):
  `Faelle: 33 Baseline, 38 jetzt, 5 neu` (`19, 30, 65, 66, 67`),
  `keine Regression`, **REGRESS_RC=0**.

## Sichtbeleg

- Vorhandener Beleg `reports/sicht/36-hdfontoff/` (Paar `h00034/r00034`)
  genuegt; kein neuer Lauf noetig, keine Datei in `reports/sicht/36-fix-merge`
  angelegt.
- Raum: 9. Fenster: 400,760,480,120. Paar `h00034/r00034`, Korrelation 0.962,
  Abweichung 182068 Pixel >25, `ausrichtung.txt` sicher, `meta.json` Raum 9
  und `hdfontoff=true`.

## Issue #36 und Score

- Issue #36 (`Text hidden behind HD objects`) ist **CLOSED**; genau ein
  englischer Abschlusskommentar dieser Lane ergaenzt:
  "Fixed on main (merge 782277a8): 8-bit hover text is drawn above the HD
  inventory board, verified with pair h00034/r00034 (Vision-Gate exit 0,
  both models agreed). Build rc 0 and harness/regress.py exit 0 on the merged
  state."
- Score (`/opt/data/local/comi-hd-repo/venv/bin/python3
  /opt/data/scripts/score_projects.py`):
  `COMI: 7 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`.
