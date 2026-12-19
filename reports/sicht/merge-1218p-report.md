# Build-Bericht Lane `build/sichtbranches-1218p`: issue36-brett-text (#36) und sicht15-closed (#15 Teil 1)

Datum: 2026-12-19. Rolle: build. Basis `origin/main` 7b542209 (danach 8594b509).

## Pruefzeilen

### `issue36-brett-text` (Kopf `59677208`, Kette `ae783782` -> `016b01d2` -> `d4f6f830` -> `59677208`) — ROT, nicht gemergt

- `git diff --stat 7b542209..59677208`: 13 Dateien, nicht nur `scummvm/fork/engines/scumm/gfx.cpp` und ein Bericht: zusaetzlich `reports/konform/issue36/ebene.md`, `reports/sicht/merge-36-brett-report.md` sowie der komplette Sichtordner `reports/sicht/36-brett/` (u. a. `8bit.png`, `hd.png`, `diff.png`, `8bit_nativ.png`, `index.html`, `meta.json`, `sicht_cmd.log`, `vision_gate/ergebnis.json`). Verstoss gegen den Coder-Auftrag ("Diff nur gfx.cpp und ein Bericht") und gegen die erlaubten Dateien.
- `git diff --stat 7b542209..ae783782`: nur `scummvm/fork/engines/scumm/gfx.cpp` und `reports/konform/issue36/ebene.md`; `ae783782` allein ist aber nicht baubar (`getPixels()`-Fehler, behoben erst in `016b01d2`) und erreicht die Textpixel-Zahl nicht (Fix in `d4f6f830`).
- Keine neuen `getenv`-Namen im Diff; `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` auf `59677208` = 21. `git diff --check 7b542209..59677208` Exit 0.
- `vision_gate/ergebnis.json` auf dem Branch: `"status": "abgelehnt"` (Exit 3), Grund `raum_bild_passt_nicht`: HD-Bild passt zu Raum 26 (Abstand 5.2) statt Raum 9 (54.8). Kein bestandener Gate-Nachweis.
- Nachpruefung des Fixes (Lane-Binary aus `59677208`, eigener Build mit `build-lane.sh` nach Configure mit `main`-Parametern, `make -j1` unter `build.lock`, `ccache` mit `LD_LIBRARY_PATH` aus dem entpackten Paket; Build Exit 0):
  - Repro `reports/konform/issue36/repro/run_inventory_open.sh final36new_mit 1 <hd>` (Raum 9, offenes Inventar, `hdfontoff`, Hover "Heliumballons", Label `final36new_mit`): `shots=9 room=9 inv=1`; Textpixel im Fenster `(400,760)-(880,880)`, Textfarbe `(255,211,83)`, Toleranz 55: `h00005`..`h00008` = **1860** (bbox `(530,814,777,843)`), vor dem Fix 0. `hd_state.log`: `step2.6g inv-board-blast-text: restored=19984 rect=(0,0)-(2560,1888)`.
  - Ohne Brett (`object_map.json` obj 114 `suppress=true, rooms={}`, Label `final36new_ohne2`): Textpixel = **2561** (bbox `(450,768,777,871)`), unveraendert.
  - Regress `harness/regress.py baseline.json` (im Haupt-Repo): Exit 0, `Faelle: 33 Baseline, 38 jetzt, 5 neu`, `keine Regression`.
- Trotz funktional gruener Messung ist die Branch-Kopf-Pruefung rot (Scope-Verletzung durch zusaetzliche Dateien/Sichtordner, Gate abgelehnt). Branch `issue36-brett-text` bleibt ungemergt stehen, kein Merge-Commit.

### `sicht15-closed` (Kopf `6bfdbbaf`) — GRUEN, bereits auf `origin/main`

- `git diff --stat 7b542209..6bfdbbaf`: nur Dateien unter `reports/sicht/15-closed/` (10 Dateien, `git ls-tree` ohne `seq/`).
- `reports/sicht/15-closed/vision_gate/ergebnis.json`: `"status": "bestanden"`, Exit 0, beide Modelle einig `nein`; `montage.png` vorhanden.
- `reports/sicht/15-closed/ausrichtung.txt` beginnt mit `sicher`; `index.html` vorhanden; kein `seq/`; `meta.json` room 19, stand `2026-12-18`.
- `git merge-base --is-ancestor 6bfdbbaf origin/main` Exit 0. Der Merge ist bereits als `--no-ff`-Merge `8594b509` ("Merge branch 'sicht15-closed'...") in `origin/main` enthalten; in dieser Lane kein weiterer Merge noetig.

## Merge-Commits

- `sicht15-closed`: `8594b509` (bereits auf `origin/main`; Eltern `7b542209` + `6bfdbbaf`).
- `issue36-brett-text`: keiner (rot, nicht gemergt; Branch `issue36-brett-text` auf `59677208` belassen).

## Ancestor-Pruefung

- `git merge-base --is-ancestor 6bfdbbaf origin/main` -> rc 0.
- `git merge-base --is-ancestor 59677208 origin/main` -> rc 1 (nicht gemergt, beabsichtigt).
- `git diff --check` -> rc 0.

## Score-Zeile

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`:

`COMI: 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`
