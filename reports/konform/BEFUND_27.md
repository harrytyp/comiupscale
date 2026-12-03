# BEFUND 27 – Banjo-Szene (Raum 25) ist falsch zusammengesetzt

**Ergebnis:** Die Szene besteht aus dem HD-Hintergrund `bg_0025.png` und den
Akteurs-Kostuemen **0146** (Koerper), **0147** (Saiten), **0148** und **0149**
(Hals/Teile). Raum 25 hat **keine** Banjo-Raumobjekte. Ein belegter Code-Fehler
verhinderte die Montage; ein zweiter im alten Commit behaupteter Fehler war
falsch:

1. Der HD-Koerper **AKOS 0146** wurde nie gezeichnet. Die Pruefung
   `if (hdCX <= 0 && hdCY <= 0)` verwarf den sichtbaren Akteur, weil sein Anker
   `hdCX=-1376, hdCY=0` ist (0 ist ebenfalls `<= 0`).
2. Ein zweiter, im alten Commit behaupteter Fehler war **falsch**: Schritt 2
   deckt bei `xstart=344` mit `visX = MIN(visW, vs->w - sdX)` nur die linken
   **296 von 640** Spalten ab, aber die Ausweitung auf die volle Breite
   (`visX = visW`) liest in das Pitch-Polster bzw. die Folgezeile. Ein
   Ringindex rettet das nicht, weil die Vergleichsvorlage keine gewrappte
   Haelfte enthaelt. Der Deckel bleibt; die rechte Fensterhaelfte wird in
   8 Bit nicht verglichen (Abschnitt 3 und 6.2).

Die **echte** Code-Aenderung ist der Kostuem-Guard in
`scummvm/fork/engines/scumm/gfx.cpp`. Der weisse Hals ist dagegen **keine**
Maske und kein 8-Bit-Rest, sondern die HD-Textur 0149, die ein treues Upscale
des Roh-Cels ist. Der Hintergrund ist richtig; `0025_banjo.png` ist Raum 60. Es
wurde kein Asset getauscht.

## 1. Reproduktion

Build (Lane):

```
bash /opt/data/projects/comi-hd/autopilot/build-lane.sh \
  /opt/data/worktrees/comi-c/scummvm/fork/build-x11
```

Aufnahme mit dem finalen Lane-Build (die `after2_dumps` im Commit-Zweig wurden
so neu erzeugt):

```
cd /opt/data/worktrees/comi-c/run
DISPLAY=:99 \
  HD_CAPTURE_ROOM=25 HD_DUMP_SEQ=1 HD_EXIT_AFTER=400 HD_EXIT_AFTER_SHOTS=14 \
  HD_DUMP_DIR=/opt/data/worktrees/comi-c/reports/konform/issue27/after2_dumps \
  HD_DUMP_STEPS=1 HD_DUMP_CLEAN=1 HD_DUMP_BG=1 HD_FIXED_DELTA=20 \
  /opt/data/worktrees/comi-c/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini \
  --path=game --boot-param=25 comi
```

Der Lauf liefert 14 Bilder (frames.txt: 1, 4, 7, ... 40; t=20..800). Kamera in
allen Bildern `xstart=344, y=0`, `camX=1376`, `camY=0`, `bg=5120x1920`,
`room=1280x480`, `comp=2560x1920`.

Messung (venv mit Pillow/numpy):

```
/opt/data/local/comi-hd-repo/venv/bin/python \
  reports/konform/issue27/measure_issue27.py
```

Den visX-Vergleich (Raum 25 und 44, je HEAD/A/B mit `HD_TINT_8BIT`) zeigt
`reports/konform/issue27/visx_check/results.txt`.

## 2. Kandidat 1 – Objekte: ausgeschlossen

`ROOM CHANGE: entering room 25` listet nur die UI-Objekte:

```
F=0 ROOM OBJ: oi=6 obj=189 ... dialog-increment-icon
F=0 ROOM OBJ: oi=5 obj=188 ... dialog-decrement-icon
F=0 ROOM OBJ: oi=4 obj=105 ... system-cursor-icon
F=0 ROOM OBJ: oi=3 obj=114 ... inventory-bg-object
F=0 ROOM OBJ: oi=2 obj=115 ... increment-inventory-arrow
F=0 ROOM OBJ: oi=1 obj=116 ... decrement-inventory-arrow
```

Im HD-Pack existiert **kein** Objekt mit Praefix `0025` (`hd/objects` enthaelt
982 Dateien, keine fuer Raum 25). Ein Objekt-Banjo gibt es also nicht; die
Banjo-Teile sind Akteure. Trace vor dem Fix:

```
costume HIT: actor=22 costume=0149 cel=0 pos=(-96,960) surf=596x1004 ...
costume HIT: actor=4  costume=0147 cel=2 pos=(-1108,1412) surf=2292x272 ...
costume HIT: actor=2  costume=0147 cel=0 pos=(-1088,1352) surf=2272x128 ...
costume HIT: actor=6  costume=0147 cel=3 pos=(-1068,1444) surf=2252x332 ...
costume HIT: actor=7  costume=0147 cel=4 pos=(-1028,1468) surf=2212x408 ...
costume HIT: actor=3  costume=0147 cel=1 pos=(-1100,1384) surf=2284x200 ...
costume HIT: actor=21 costume=0148 cel=0 pos=(-96,960) surf=1472x1484 ...
```

## 3. Kandidat 2 – Kamera: vertikal 0 px, horizontal Deckel bleibt

Vertikal: `hdgeom: scale=4 camX=1376 camY=0 ... room=1280x480`. Raumhoehe
(480) = Bildschirmhoehe (480), also **0 px** vertikaler Versatz; der
Schiffsdefekt tritt in Raum 25 vertikal nicht auf.

Horizontal deckt der Deckel `visX = MIN(visW, vs->w - sdX)` bei `xstart=344`
nur die linken 296 Spalten ab:

```
vorher/nachher cam.txt: 00000 344 0 640 480 fg=45.6 ... cw=296x480
```

`cw` ist nur die Fensterbreite der Heilungspruefung; der Vordergrundvergleich
laeuft ueber 296 Spalten. Der h-Dump zeigt die Grenze bei Bildschirmspalte 296:

| Fenster | vorher gegen bg_0025 | vorher gegen 0025_banjo | nachher (Deckel) gegen bg_0025 |
|---|---|---|---|
| links 0..295 | MAD 95,21 (>10: 79,7 %) | 101,66 | 57,60 |
| rechts 296..639 | MAD **6,96** (>10: 6,9 %) | **150,58** | **6,96** |

Eine Ausweitung auf die volle Breite wurde mit `HD_TINT_8BIT` in Raum 25
(`xstart=344`) und Raum 44 (`xstart=46`) vorher/nachher gemessen. Belege:
`reports/konform/issue27/visx_check/results.txt` und die dortigen `*.png`,
`*_cam.txt`. Weder der alte Commit noch ein Ringindex sind eine Verbesserung:

| Raum | Variante | fg % | Magenta 8-Bit (links/rechts) | Spalten |
|---|---|---|---|---|
| 25 | HEAD `visX=visW` (linear) | 49,0 | 21970 / **0** | 0..591 |
| 25 | A `(sdX+sx)%w` | 87,2 | 21970 / **115430** | 0..1279 |
| 25 | A `(sdX+sx)%pitch` | 82,9 | 21970 / **102300** | 0..1279 |
| 25 | B Deckel `vs->w - sdX` | 45,6 | 21970 / 0 | 0..591 |
| 44 | HEAD `visX=visW` (linear) | 3,9 | 9 / **214** | 32..1083 |
| 44 | A `(sdX+sx)%w` | 10,1 | 9 / **19462** | 32..1279 |
| 44 | A `(sdX+sx)%pitch` | 7,3 | 9 / **10742** | 32..1279 |
| 44 | B Deckel `vs->w - sdX` | 3,9 | 9 / 214 | 32..1083 |

Der lineare `visX=visW`-Weg liest ab `sdX+sx >= vs->w` das Polster und ab
`pitch` die Folgezeile (8-Byte-Polster, keine Extrazeilen). Der Ringindex
vergleicht die rechte Haelfte gegen eine Vorlage, die ab `sdX` nur bis `vs->w`
kopiert wird und keine gewrappte Haelfte hat; deshalb wird fast die ganze
rechte Haelfte als Vordergrund gemalt (Magenta in Spalte 1279). Nur der Deckel
ist belegt: rechts bleibt der HD-Hintergrund (MAD 6,96), links die 8-Bit-Buehne
(fg 45,6 %). Der Banjo-Koerper liegt mit seiner sichtbaren Flaeche
(1184x1920 HD = 296x480 8 Bit) vollstaendig in den linken 296 Spalten und wird
ueber das HD-Kostuem gezeichnet.

## 4. Kandidat 3 – Hintergrund: richtig, ausgeschlossen

Die Engine meldet:

```
HDAssetManager: room 25 has two different backgrounds
  (./hd/backgrounds/0025_banjo.png, ./hd/backgrounds/bg_0025.png);
  using ./hd/backgrounds/bg_0025.png
HD: loaded bg for room 25 (5120x1920) scale=4 (room 1280x480)
```

Vergleich der installierten Dateien mit der Spieldaten-Extraktion
(1280x480, `harness/extract_rooms.py`):

```
bg_0025.png    gegen 0025_bg.png  MAD  20,95   -> Raum 25
0025_banjo.png gegen 0025_bg.png  MAD 149,92   -> falscher Raum
```

`0025_banjo.png` ist bytegleich zu `0060_hotel-ex.png` (beide 9.903.615 Byte)
und enthaelt den Hotel-Hof von Raum 60. Der 8-Bit-Lauf passt zur Extraktion
0025 (beste Uebereinstimmung aller 65 Hintergruende: MAD 54,27 bei x=344; der
naechstbeste Raum liegt bei 82,5). Es wurde kein Hintergrund getauscht.

## 5. Kandidat 4 – Weisser Hals: HD-Textur, kein Maske-/8-Bit-Rest

Der helle Hals ist Kostuem **0149** (actor 22). Die HD-Datei ist ein treues
4x-Upscale des Roh-Cels aus den Spieldaten:

| Datei | Groesse | sichtbar | Mittel sichtbar | weiss | Roh*4 gegen HD |
|---|---|---|---|---|---|
| AKOS 0146 (Koerper) | 2560x1920 | 59,0 % | 148,7/180,9/115,6 | 1,8 % | **MAD 7,55** |
| AKOS 0149 (Hals) | 596x1004 | 34,6 % | 238,9/237,9/186,2 | 1,6 % | **MAD 9,34** |

Das Roh-Cel 0149 ist selbst hell (Mittel 240,0/241,3/193,0), der weisse Hals ist
also Quellgrafik. Ein grosser weisser Fleck im h-Dump bei h `x=641..723,
y=284..404` ist ebenfalls kein Maske-Rest: er liegt im Guybrush-Kostuem
0002 (Blit bei `hd=(1120,508)`) und stimmt mit dieser Textur ueberein
(MAD 11,0 auf 8.467 sichtbaren Pixeln), nicht mit dem Hintergrund.

## 6. Fix

### 6.1 Banjo-Koerper wurde als "nicht positioniert" verworfen

`gfx.cpp:3647`: Die Pruefung `hdCX <= 0 && hdCY <= 0` verwarf actor 5
(AKOS 0146), weil `hdCX=-1376, hdCY=0`. Der Anker ist gueltig: die sichtbare
Teilflaeche ist `1184x1920`. Neu wird nur der echte Ladezustand `(0,0)`
verworfen; das spaetere Clipping erledigt alles ausserhalb des Bildes.

### 6.2 8-Bit-Vordergrund bleibt auf die linke Fensterhaelfte begrenzt

`gfx.cpp` (berechnet `sdX`/`visX` kurz vor Schritt 1): Der Deckel
`visX = MIN(visW, vs->w - sdX)` bleibt. Der alte Zusatz `visX = visW` wurde
verworfen. `drawStripToScreen` kappt `width` auf `vs->w - x` und liest nicht
ueber das Zeilenende; die 8 Extrabytes aus `initVirtScreen` liegen im `pitch`
(Spaltenpolster fuer das weiche Scrollen), nicht als Extrazeilen. Ab
`sdX + sx >= pitch` liest ein lineares `visRow[sx]` die Folgezeile. Ein
Ringindex hilft nicht, solange die Vergleichsvorlage keine gewrappte Haelfte
hat (Abschnitt 3). Damit wird die rechte Fensterhaelfte in Raum 25/44 in 8 Bit
nicht verglichen, dort bleibt der HD-Hintergrund.

## 7. Messung vorher/nachher

Aus `measure_issue27.py` (Build und `after2_dumps` mit dem finalen Stand):

```
Kamera/vorher = nachher: fg=45.6 %
Hintergrund:   bg_0025 gegen Extraktion MAD  20.95
               0025_banjo gegen Extraktion MAD 149.92
h-Dump rechts (296..639) vorher gegen bg_0025 MAD   6.96
h-Dump rechts (296..639) nachher gegen bg_0025 MAD   6.96
h-Dump rechts (296..639) vorher gegen 0025_banjo MAD 150.58

Banjo-Koerper 0146, sichtbare HD-Flaeche:
  vorher : MAD 121.05
  nachher: MAD  22.95   (355.504 h-Pixel)
Vorher/Nachher gesamt: 268.261 h-Pixel (>10) geaendert

step2.6 vorher : loaded=9  px=1.072.122  kein DRAW kostuem fuer 0146
step2.6 nachher: loaded=10 px=2.635.509  DRAW kostuem actor=5 costume=0146
                 cel=1 hd=(-1376,0) blit=1184x1920
```

Der Koerper wird nach dem Fix also aus der richtigen HD-Textur gezeichnet; die
verbleibende Abweichung von 22,95 kommt aus Figuren-/Kantenmischung, nicht aus
einer fehlenden Flaeche. Die 268.261 geaenderten h-Pixel stammen aus dem
Kostuem 0146 (vorher nicht gezeichnet), nicht aus der zurueckgenommenen
`visX`-Aenderung.

## 8. Sichtpruefung

Ausgefuehrt mit dem Lane-Build (vorher `DISPLAY=:99 xdpyinfo` und
`pgrep -a scummvm`, kein fremdes Fenster):

```
SICHT_BIN=/opt/data/worktrees/comi-c/scummvm/fork/build-x11/scummvm \
  bash /opt/data/projects/comi-hd/autopilot/sicht.sh 27 25 30
```

Ergebnis: `8bit=(640,480) hd=(1600,1200), korrelation=-0.000`, 1.866.569
abweichende Pixel (97,2 %), `ausrichtung.txt=unsicher`. Der HD-Lauf traf trotz
`WAIT=30` nicht denselben Moment; das ist kein verwertbares sicht.sh-Paar.
Deshalb ist das committete Paar `reports/sicht/27/{8bit,hd,diff}.png` ein
Ersatzpaar, beide Bilder **1280x960** auf Kamera **x=344**: 8-Bit aus dem
sicht-Lauf (`8bit.raw.png`, Crop 640x480, auf 1280x960 skaliert), HD aus dem
reproduzierbaren Dump `reports/konform/issue27/after2_dumps/h00000.ppm`
(Lane-Build, `HD_FIXED_DELTA=20`, Kamera x=344). `messung.txt` nennt
`diff_pixel=1009923` (82,2 %) und passt zu genau diesen Bildern. Nur die
Figurenphase kann um wenige Frames abweichen; Hintergrund, Kamera und
Banjo-Koerper sind dieselbe Stelle. Details in
`reports/sicht/27/sicht_sh_note.txt`.

## 9. Dateien

```
Aenderung        scummvm/fork/engines/scumm/gfx.cpp (Kostuem-Guard; visX
                 bleibt vs->w - sdX)
Messung          reports/konform/issue27/measure_issue27.py
                 reports/konform/issue27/measure_issue27.txt
Logs/Belege      reports/konform/issue27/
  room25_state_before.txt, room25_state_after.txt
  before_run.log, after2_run.log, before_cam.txt, after_cam.txt
  before_frames.txt, after_frames.txt, build_after*.log
Bilder           reports/konform/issue27/
  before_h.png, after_h.png, before_after_diff.png
  body_before.png, body_after.png
  extract_0025_bg.png, hd_bg_0025.png, wrong_0025_banjo.png
  rawcel_0146_aframe_1.png, rawcel_0147_aframe_2.png,
  rawcel_0148_aframe_0.png, rawcel_0149_aframe_0.png
visX-Beleg       reports/konform/issue27/visx_check/
  results.txt, base/a/p/b je Raum 25 und 44 (*.png, *_cam.txt)
Sicht            reports/sicht/27/{8bit,hd,diff}.png, messung.txt,
                 meta.json, sicht_sh_note.txt, index.html
```

## 10. Grenzen

- Der 8bit.png des Sichtpaars stammt aus einem eigenen Lauf; die Banjo-Figuren
  koennen gegenueber dem HD-Dump eine andere Animationsphase zeigen.
- Der Fix zeichnet das HD-Kostuem 0146 so, wie es im Pack liegt. Die Textur ist
  gegen das Roh-Cel geprueft (MAD 7,55), aber nicht neu upscaled.
- Die rechte Fensterhaelfte wird in 8 Bit nicht verglichen. Das ist bewusst:
  eine Ringpuffer-Lesung ohne gewrappte Vergleichsvorlage malt sie fast
  vollstaendig als Vordergrund (Abschnitt 3). Eine Regressionsmessung ueber
  alle scrollenden Raeume war nicht Teil dieses Auftrags.
