# BEFUND 20 – Erster Scrollraum (Strand) rendert alles zu gross

**Ergebnis:** Auf `cd1a9e53` ist der Fehler **nicht mehr reproduzierbar**. Der erste
scrollende Strand ist **Raum 33** (`danjrbch`, Danger Beach) mit 1200x480 Quellflaeche
und HD-Hintergrund `0033_danjrbch.png` = 4800x1920. Der Lader leitet den Massstab
korrekt aus `bg/room` ab: **4800/1200 = 4**. Das HD-Komposit ist 2560x1920
(= 640x480 * 4), nicht doppelt. Die alte Formel aus der Zeit vor `a969258c`
(`bg.w / _screenWidth` = 4800/640 = **7**) erzeugte genau das im Issue beschriebene
"zu gross"; sie ist in `room.cpp` bereits ersetzt. Ein Code-Fix ist fuer dieses Issue
nicht mehr noetig.

## 1. Raum und Repro

Raum ueber den Spielverlauf/`--boot-param` festgenagelt: `HD_JUMP_ROOM=33` landet laut
`ROOM CHANGE` in Raum 33; das ist der Scrollstrand `danjrbch` (1200x480).
Zwei weitere Kandidaten wurden gegengeprueft: Raum 44 (`armsdlr`, Strand mit Kanone,
952x480) und Raum 14 (`fortbase`) sind ebenfalls bereits bei Massstab 4.

Lauf (Lane-Build, `cd1a9e53`):

```
cd /opt/data/worktrees/comi-c/run
DISPLAY=:99 HD_JUMP_ROOM=33 HD_CAPTURE_ROOM=33 HD_SCROLL_TEST=1 HD_DUMP_SEQ=1 \
  HD_EXIT_AFTER=400 HD_EXIT_AFTER_SHOTS=8 \
  HD_DUMP_DIR=/opt/data/worktrees/comi-c/reports/konform/issue20/room33_ist \
  /opt/data/worktrees/comi-c/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini --path=game comi
```

Belegzeilen (Logs in `reports/konform/issue20/logs/`):

```
WARNING: HD: loaded bg for room 33 (4800x1920) scale=4 (room 1200x480)!
F=60 hdgeom: scale=4 camX=0 camY=0 bg=4800x1920 room=1200x480 comp=2560x1920 xstart=0 vs=640x480 pitch=648
```

Damit sind beide Zahlen belegt:

```
erwartete HD-Breite = Raumbreite * 4 = 1200 * 4 = 4800
tatsaechlich benutzt = _hdBackgroundSurface.w = 4800
Komposit            = 640 * 4 = 2560   (nicht 8x)
```

Die alte, im Issue vermutete Ursache steht so noch im git-Verlauf:
`git show a969258c` zeigt die Ersetzung von
`_hdScale = MAX(1, _hdBackgroundSurface.w / _screenWidth)` (= 4800/640 = 7 fuer Raum 33,
= 3808/640 = 5 fuer Raum 44) durch `bg/room`. Aktuelle Stelle:
`scummvm/fork/engines/scumm/room.cpp:403`.

## 2. Sichtbarer Massstab und Pixelvergleich

Gleiche Kamera, gleicher Frame, 8-Bit-Referenz (`r*.ppm`) gegen HD-Komposit (`h*.ppm`)
aus demselben Lauf (`room33_ist`, Frame 00002):

```
8bit = 640x480      HD-Komposit = 1280x960 (Engine-Dump = Komposit/2)
Korrelation        = 0.903
MAD (0..255)       = 5.07   (Mittel ueber die drei Kanaele)
Abweichung > 25    = 100762 Pixel (8.20 %, Summe der drei Kanaldifferenzen)
```

Nachtrag des Orchestrators (selbst nachgerechnet an den abgelegten PNGs): MAD 5.07 und
8.20 % reproduzieren genau, wenn "> 25" auf die Summe der drei Kanaldifferenzen geht;
pro Kanal gemittelt sind es 2,65 %. `reports/sicht/20/8bit.png` liegt als
LANCZOS-Upscale in 1280x960 vor, nicht in 640x480.

Damit liegt die Korrelation ueber 0,8; der Massstab ist 4,0 (Komposit 2560x1920 fuer
einen 640x480-Bildschirm). Ein doppelt angewendeter Massstab (8 oder 16) wuerde das
Komposit auf 5120x3840 bzw. 10240x7680 aufblasen; `hdgeom` zeigt das nicht.

Gegenprobe Raum 44 (`armsdlr`, 952x480): `scale=4`, `bg=3808x1920`, In-Engine-Paar
Frame 00005 Korrelation 0.873, MAD 14.89. Auch dort kein doppelter Massstab.

## 3. Ergebnis

- Raum 33: `scale=4`, `bg=4800x1920`, `room=1200x480`, `comp=2560x1920`.
- Raum 44: `scale=4`, `bg=3808x1920`, `room=952x480`, `comp=2560x1920`.
- Ursache des urspruenglichen Fehlers (`bg.w / screenWidth`) ist in `a969258c`
  behoben; auf `cd1a9e53` nicht reproduzierbar.
- Kein Code-Fix, keine Asset-Aenderung in diesem Lauf.

## 4. Sichtpruefung

`reports/sicht/20/` enthaelt das same-frame Paar aus dem Engine-Dump
(`hd.png` = HD-Komposit, `8bit.png` = 8-Bit-Referenz, `diff.png`), Korrelation 0.903.

Hinweis zum Aufnahmeweg: `sicht.sh` per ffmpeg-Fensterfang lieferte fuer Raum 33/44
nur Korrelation 0.14/0.08, weil der HD-Fensterfang nicht denselben Bildinhalt wie der
8-Bit-Lauf zeigte (die 8-Bit-Aufnahme stimmt mit `bg_0033` bei x=0 mit 0.90 ueberein,
die HD-Fensteraufnahme nicht). Deshalb wurde das belastbare, exakt gleiche Frame-Paar
aus dem Engine-Dump (`HD_DUMP_SEQ=1`) verwendet.

## Belege

- `reports/konform/issue20/logs/room33_ist.log`, `hd_state_room33.log`
- `reports/konform/issue20/logs/room44_ist.log`, `hd_state_room44.log`
- `reports/konform/issue20/room33_ist/` (cam.txt, frames.txt, h*/r*-PPM)
- `reports/konform/issue20/room44_ist/`
- `reports/konform/issue20/paare/` (ausgewaehlte Paare als PNG)
- `reports/sicht/20/` (hd.png, 8bit.png, diff.png, messung.txt, meta.json, index.html)

## Nachmessung 2026-12-13 auf `ab5ea780` (origin/main)

Ein Lauf, nur Raum 33, nur #20 (Auftrag c20, #26 nicht angefasst):

```
bash /opt/data/projects/comi-hd/autopilot/sicht.sh c20 33
-> Paar h00003.ppm/r00003.ppm Korrelation 0.948 -> sicher
```

Logzeilen (`reports/konform/issue20/c20_ab5ea780/run.log`):

```
WARNING: HD: loaded bg for room 33 (4800x1920) scale=4 (room 1200x480)!
WARNING: HD DEBUG: frame=30 bg=4800x1920 screen=640x480 comp=2560x1920 autoshots=0!
```

Zahlen gegen die vorher festgelegten Schwellen:

| Zahl | Gemessen | Schwelle | Urteil |
|---|---|---|---|
| scale | 4 | = 4 | ok |
| bg | 4800x1920 | 4800x1920 | ok |
| comp | 2560x1920 (= 640x480 * 4) | <= 2560x1920 | ok |
| Korrelation 8-Bit/HD, Frame 00003 | 0.948 | >= 0.8 | ok |
| `harness/regress.py` (gegen `baseline.json`) | Exit 0, keine Regression | Exit 0 | ok |

Ausrichtung: gleicher Frame `h00003.ppm`/`r00003.ppm`, Korrelation 0.948,
mittlere Differenz 12.43, abweichende Pixel 93002 (`messung.txt`).
Massstab weiterhin aus `bg/room`, `scummvm/fork/engines/scumm/room.cpp:424`
(Kommentar ab :411); `gfx.cpp`-`getenv(`-Treffer unveraendert 17.
Kein Code-Fix, keine Asset-Aenderung.

Belege dieser Nachmessung:

- `reports/konform/issue20/c20_ab5ea780/` (hd.png, 8bit.png, 8bit_nativ.png, diff.png, messung.txt, ausrichtung.txt, run.log)
- `reports/sicht/c20/` (hd.png, 8bit.png, diff.png, messung.txt, meta.json, index.html, volle Aufloesung)
- Dumps des besten Paars: `_measure_archive/c20_ab5ea780/` (h00003.ppm, r00003.ppm, cam.txt, frames.txt)
