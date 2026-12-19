# Bericht Build/Emulation Issue #36 – Revert des Reverts, Build, Sicht und Gate

Datum: 2026-12-19. Lane-Branch: `build/issue36-revert-fix-1219` (Basis `origin/main` `b9e22e12`).
Rolle: build. Kein Quelltext ausser der Revert-Aufloesung, keine Assets, kein neuer Schalter,
kein Tag, kein Release, kein Merge nach main, kein Push.

## Revert des Reverts

- Auf main hatte `782e396a` den Merge `1022ca3b` (`issue36-brett-text`) zurueckgenommen.
- `git revert -m 1 --no-edit 782e396a` im Lane-Worktree lief konfliktfrei durch:
  Commit `8dbb3ba5` ("Reapply \"Merge branch 'issue36-brett-text'\" ...") auf
  `build/issue36-revert-fix-1219`. Kein manueller Konflikt in
  `scummvm/fork/engines/scumm/gfx.cpp`.
- Fix-Inhalt entspricht dem Stand aus `ae783782` + `016b01d2` + `d4f6f830`.

## Pflichtbeweise vor dem Build

- `git grep -n hdPreBlastTextPixels scummvm/fork/engines/scumm/gfx.cpp`:
  `scummvm/fork/engines/scumm/gfx.cpp:837:static byte *hdPreBlastTextPixels = nullptr;`
  (weitere Treffer Z. 971, 972, 974, 975, 978, 983, 984, 986, 5872, 5895).
- `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` = **21** (unveraendert).
- `git diff --check` rc **0**.

## Build und Regress

- Frischer Worktree hatte kein `build-x11`; mit denselben Optionen wie im Haupt-Repo
  konfiguriert (`../configure --opengl-mode=none --disable-nasm --disable-all-engines
  --enable-engine=scumm --enable-engine=scumm-7-8 --with-sdl-prefix=/opt/data/tmp/sdl-x11
  --with-png-prefix=/opt/data/local/comi-hd-repo/build/install/native-prefix
  --with-zlib-prefix=/opt/data/local/comi-hd-repo/build/install/native-prefix`), rc 0.
- Build: `cd scummvm/fork/build-x11 && flock
  /opt/data/projects/comi-hd/autopilot/build.lock make -j1` -> **rc 0** (`LINK scummvm`),
  Binary `scummvm/fork/build-x11/scummvm` sha256
  `5e0cc7c0792e617048e3f5e0a69c940d5105f087b7858b8ebc7e69c62466c8a2`.
- `harness/regress.py /opt/data/projects/comi-hd/harness/baseline.json` (im Haupt-Repo mit
  vollem `reports/sicht`-Baum, da Worktree sparse) -> **Exit 0**: `Faelle: 33 Baseline,
  38 jetzt, 5 neu`, `keine Regression`.

## Frischer Sichtlauf Raum 9

- `SICHT_OUT=reports/sicht/36-revert-fix` mit `SICHT_BIN`-Wrapper auf die Lane-Binary und
  Laufkonfiguration `run/scummvm.ini` (Kopie als `laufconfig.ini`, `hdfontoff=true` in
  `[scummvm]` und `[comi]`), `SCUMMVM_SAVEPATH` aus `issue61/raum9_run/saves`,
  `HD_CAPTURE_INV=1`, `SICHT_CMD` = `load 16`, `room 9`, `key i`, `gmove 140 208`.
- `run/hd_state.log`: Raum 9, Inventar offen `inv=1`, `JEV SAY ... Heliumballons`,
  `F=60/90/120 step2.6g inv-board-blast-text: restored=19984 rect=(0,0)-(2560,1888)`.
- Gewaehltes Paar aus frischer Sequenz: `h00034/r00034`; `ausrichtung.txt` beginnt mit
  `sicher`, Korrelation **0.962**, mittlere Differenz 14.73, Abweichung 182068 Pixel >25;
  `meta.json`: `issue=36`, `room=9`, `stand=2026-12-19`, kein `ersatzpaar`.
  `seq/` vor dem Commit geloescht; Rohlogs im gemeinsamen Dump-Ordner
  `/opt/data/projects/comi-hd/work/dumps/issue36-revert-fix-1219/`.
- Sichtdateien: `8bit.png`, `hd.png`, `diff.png`, `ausrichtung.txt`, `messung.txt`,
  `meta.json`, `laufconfig.ini`, `sicht_cmd.log`, `index.html` unter
  `reports/sicht/36-revert-fix/`.

## Vision-Gate

- Befehl: `venv/bin/python3 harness/vision_gate.py gate --issue 36 --raum 9
  --sicht reports/sicht/36-revert-fix --fenster 400,760,480,120 --frage "Ist im HD-Bild
  rechts der Hover-Text ueber dem offenen Inventarbrett sichtbar, waehrend er im
  8-Bit-Bild links an derselben Stelle sichtbar ist?"`
- Ergebnis: **Exit 2 (`unklar`)**, Grund `primaeres Modell nicht erreichbar`; beide Modelle
  (`xiaomi/mimo-v2.6-flash`, `xiaomi/mimo-v2.6-pro`) lieferten `RATE_LIMITED` (weekly usage
  limit, Reset 2026-12-21T10:30:40Z). Kein Widerspruch der Modelle, sondern externes Limit;
  nicht wiederholt. `ergebnis.json` und `montage.png` unter
  `reports/sicht/36-revert-fix/vision_gate/` (Kopie aus
  `/opt/data/local/comi-hd-repo/reports/vision_gate/36-20261219-111108/`).
- Wegen Exit 2 **kein Merge nach main, kein Push, Issue #36 bleibt OFFEN**.
  Sicht-HTML `reports/sicht/36-revert-fix/index.html` liegt fuer Kolja bereit.

## Merge und Score

- Merge-Hash: keiner (Gate Exit 2, Fix-Inhalt bleibt auf `build/issue36-revert-fix-1219`).
- Score-Zeile: `COMI: 8 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`
  (`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`).
