# Bericht Build/Emulation Issue #36 – Sichtlauf Raum 9 mit `hdfontoff=true`

Datum: 2026-12-19. Lane-Branch: `build/issue36-hdfontoff-1219` (Basis `origin/main` `812fd86b`).
Rolle: build. Kein Quelltext, keine Assets, kein neuer Schalter, kein Merge, kein Push.

## Fix-Branch und Build

- `issue36-brett-text`: Kopf `1022ca3b` (Merge mit frueherem Sichtbeleg `f1d2f5b5`), Fix-Commit
  `d4f6f830` ("fix(#36): hdAlphaMask des Inventarbretts blockiert Text-Rueckholung nicht"),
  Basis `7b542209` (`git merge-base --is-ancestor 7b542209 issue36-brett-text` rc 0).
  `1022ca3b` ist auf main in `782e396a` zurueckgenommen, der Branch traegt den Fix weiter.
- Build im Lane-Worktree: `scummvm/fork/build-x11` mit Konfiguration/Objekten aus dem
  Haupt-Repo uebernommen (wie `reports/konform/BEFUND_36_BUILD.md`), `gfx.cpp` fuer den Build
  aus `issue36-brett-text` (`git show issue36-brett-text:scummvm/fork/engines/scumm/gfx.cpp`)
  eingesetzt und danach per `git checkout` wieder auf HEAD zurueckgesetzt. `git diff --stat --
  scummvm/fork/engines/scumm/gfx.cpp` auf dem Lane-Branch leer; `grep -c getenv` auf
  `issue36-brett-text:.../gfx.cpp` = 21.
- Build: `bash /opt/data/projects/comi-hd/autopilot/build-lane.sh "$PWD/scummvm/fork/build-x11"`
  (ccache 4.11.2 aus `/opt/data/cache/scratch/opencode/ccache-deb`, `CCACHE_DIR=/opt/data/cache/ccache`)
  -> **rc 0** (`LINK scummvm`).
- Binary: `scummvm/fork/build-x11/scummvm`, sha256
  `b9d360dd69c98b23da555e3b1e8577b25f9498331a0d119869a883b753cdc4b8`,
  `strings | grep -c inv-board-blast-text` = 1.

## 8-Bit-Schriftpfad `hdfontoff=true`

- Laufkonfiguration `run/scummvm.ini` (Kopie aus `release/linux/scummvm_video.ini` mit
  `hdfontoff=true` in beiden Sektionen, Kopie als `laufconfig.ini`):
  `grep -n hdfontoff laufconfig.ini` -> `8:hdfontoff=true` (`[scummvm]`),
  `17:hdfontoff=true` (`[comi]`).
- `run.log`: `Using configuration file: /opt/data/worktrees/comi-build/reports/sicht/36-hdfontoff/run/scummvm.ini`.
- `run/hd_state.log`: `F=0 room=9 hdRoom=9 ... fontMgr=1/0` (HD-Schrift deaktiviert, 8-Bit-Fallback aktiv).
- `sicht.sh` schreibt den INI-Pfad fest auf `$REPO/release/linux/scummvm_video.ini`; die
  Laufkonfiguration wurde deshalb ueber einen `SICHT_BIN`-Wrapper eingesetzt, der nur das
  `--config=`-Argument auf die Kopie umbiegt und die Lane-Binary ausfuehrt. `release/` und
  `scummvm/` im Repo blieben unveraendert.

## Sichtlauf

- Frischer Lauf mit
  `SICHT_BIN=<Wrapper auf Lane-Binary> SICHT_OUT="$PWD/reports/sicht/36-hdfontoff"
  SCUMMVM_SAVEPATH=/opt/data/local/comi-hd-repo/reports/konform/issue61/raum9_run/saves
  HD_CAPTURE_INV=1 SICHT_CMD=$'load 16\n\nroom 9\n\nkey i\n\ngmove 140 208'
  SICHT_CMD_WARTE=4 SICHT_CMD_DELAY=2 SICHT_FRAMES=45 SICHT_TICKS=180 bash
  /opt/data/projects/comi-hd/autopilot/sicht.sh 36 9`.
- Abweichung vom Auftragsbefehl: `load 16` (Save aus `issue61/raum9_run/saves`) ist wie im
  Repro `reports/konform/issue36/` noetig, weil `key i` im reinen Boot-Param-Pfad das Inventar
  nicht oeffnet (Gegenprobe ohne `load 16`: `FRAMESTATE inv=0`, `key i` wirkungslos).
  `HD_CAPTURE_INV=1` ist noetig, weil `sicht.sh` die geoeffnete Oberflaeche sonst nicht dumpt.
- Laufbeleg `hd_state.log` (Rohlogs im gemeinsamen Dump-Ordner
  `/opt/data/projects/comi-hd/work/dumps/issue36-hdfontoff-1219/`):
  Raum 9 ab F=20, Inventar offen `inv=1` ab F=38, `JEV SAY ... Heliumballons` ab F=73,
  `F=90/120/150 step2.6g inv-board-blast-text: restored=19984 rect=(0,0)-(2560,1888)`
  (F=60 vor dem Hover noch `restored=0`).
- `sicht.sh` waehlte automatisch `h00009/r00009` (Korrelation 0.987, noch vor dem offenen
  Inventar). Fuer den Beleg wurde aus derselben frischen Sequenz das stabile offene
  Hover-Paar `h00034/r00034` (F=103, t=515) gewaehlt; `h00025..h00046` sind je pixelgleich
  (h sha256 `57d0c197...`, r sha256 `f3b183dd...`). `seq/` vor dem Commit geloescht.
- Gewaehltes Paar: Korrelation **0.962**, mittlere Differenz **14.73**, Abweichung
  **182068** Pixel >25; `ausrichtung.txt` beginnt mit `sicher`; kein `ersatzpaar` in
  `meta.json`; `meta.json:room` 9; `meta.json:stand` 2026-12-19.

## Textpixel-Messung (Fenster `(400,760)-(880,880)`, Farbe 255,211,83, Tol 55)

`measure_issue36_text_cover.py` auf `h00034.ppm`/`r00034.ppm`
(Ausgabe in `textpixel_messung.txt`):

- HD mit Fix: **1860** Textpixel, bbox `(530,814,777,843)`.
- 8-Bit-Referenz: **640** Textpixel, bbox `(225,407,388,435)`.
- Vergleich belegte Zahlen: vorher **0**, Fix **1860**, ohne Brett **2561** -> Fix-Wert
  getroffen (links durch `actorBBoxMask` begrenzt).

## Vision-Gate

- Befehl (mit `--sicht` auf den Belegordner, da `reports/sicht/36` als fremder Altordner
  existiert):
  `/opt/data/local/comi-hd-repo/venv/bin/python3 harness/vision_gate.py gate --issue 36
  --raum 9 --sicht "$PWD/reports/sicht/36-hdfontoff" --fenster 400,760,480,120 --frage
  "Ist im rechten HD-Bild der Hover-Text ueber dem offenen Inventarbrett sichtbar, ohne dass
  das Brett verdeckt oder verschoben ist?"`
- **Exitcode 0, Status `bestanden`**, beide Modelle einig `ja`
  (`primary` xiaomi/mimo-v2.6-flash, `cross` xiaomi/mimo-v2.6-pro; Raumkatalog best_raum 9).
- `ergebnis.json` und `montage.png` unter `reports/sicht/36-hdfontoff/vision_gate/`.
- `index.html` per `/opt/data/projects/comi-hd/autopilot/sicht_html.py
  reports/sicht/36-hdfontoff` erzeugt.

## Pruefzeilen

- Build rc: **0**; Binary sha256 `b9d360dd...`; `strings` enthaelt `inv-board-blast-text`.
- `git diff --stat -- scummvm/fork/engines/scumm/gfx.cpp`: leer (keine Quelltext-Aenderung).
- `grep -n hdfontoff laufconfig.ini`: `8:hdfontoff=true`, `17:hdfontoff=true`;
  `fontMgr=1/0` im Lauf.
- Textpixel HD: **1860** > 0 (Vergleich 0 vorher, 1860 Fix, 2561 ohne Brett).
- `ausrichtung.txt`: `sicher`, Korrelation 0.962 >= 0.8; kein `ersatzpaar`; `room` 9;
  `stand` 2026-12-19; `seq/` geloescht.
- Vision-Gate: **Exit 0 bestanden**.
- `git diff --check`: **rc 0**.
- Issue #36 bleibt OPEN; kein Merge, kein Push, kein Tag.
