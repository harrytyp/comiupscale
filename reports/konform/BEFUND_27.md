# BEFUND 27 – Banjo-Szene (Raum 25) ist falsch zusammengesetzt

**Ergebnis:** Die Szene besteht aus dem HD-Hintergrund `bg_0025.png` und den
Akteurs-Kostuemen **0146** (Koerper), **0147** (Saiten), **0148** und **0149**
(Hals/Teile). Raum 25 hat **keine** Banjo-Raumobjekte. Zwei belegte Code-Fehler
verhinderten die Montage:

1. Der HD-Koerper **AKOS 0146** wurde nie gezeichnet. Die Pruefung
   `if (hdCX <= 0 && hdCY <= 0)` verwarf den sichtbaren Akteur, weil sein Anker
   `hdCX=-1376, hdCY=0` ist (0 ist ebenfalls `<= 0`).
2. Schritt 2 composite den 8-Bit-Vordergrund nur bis `vs->w - sdX`. Bei
   `xstart=344` waren das **296 statt 640** Spalten; rechts blieb reiner
   HD-Hintergrund stehen.

Beides ist in `scummvm/fork/engines/scumm/gfx.cpp` behoben. Der weisse Hals ist
dagegen **keine** Maske und kein 8-Bit-Rest, sondern die HD-Textur 0149, die ein
treues Upscale des Roh-Cels ist. Der Hintergrund ist richtig; `0025_banjo.png`
ist Raum 60. Es wurde kein Asset getauscht.

## 1. Reproduktion

Build (Lane):

```
bash /opt/data/projects/comi-hd/autopilot/build-lane.sh \
  /opt/data/worktrees/comi-c/scummvm/fork/build-x11
```

Aufnahme (vor und nach dem Fix identisch, nur der Build unterscheidet sich):

```
FIFO=/opt/data/tmp/jev_cmd_comi-c.fifo
rm -f $FIFO && mkfifo $FIFO
cd /opt/data/worktrees/comi-c/run
DISPLAY=:99 JEV_CMD_FIFO=$FIFO \
  HD_CAPTURE_ROOM=25 HD_DUMP_SEQ=1 HD_EXIT_AFTER=400 HD_EXIT_AFTER_SHOTS=14 \
  HD_DUMP_DIR=<ziel> HD_DUMP_STEPS=1 HD_DUMP_CLEAN=1 HD_DUMP_BG=1 \
  HD_FIXED_DELTA=20 \
  /opt/data/worktrees/comi-c/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini \
  --path=game --boot-param=25 comi
```

Beide Laeufe liefern dieselben 14 Bilder (frames.txt: 1, 4, 7, ... 40; t=20..800).
Kamera in allen Bildern `xstart=344, y=0`, `camX=1376`, `camY=0`,
`bg=5120x1920`, `room=1280x480`, `comp=2560x1920`.

Messung (venv mit Pillow/numpy):

```
/opt/data/local/comi-hd-repo/venv/bin/python \
  reports/konform/issue27/measure_issue27.py
```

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

## 3. Kandidat 2 – Kamera: vertikal 0 px, horizontal 296/640

Vertikal: `hdgeom: scale=4 camX=1376 camY=0 ... room=1280x480`. Raumhoehe
(480) = Bildschirmhoehe (480), also **0 px** vertikaler Versatz; der
Schiffsdefekt tritt in Raum 25 vertikal nicht auf.

Horizontal war der Vordergrunddeckel messbar falsch:

```
vorher  cam.txt: 00000 344 0 640 480 fg=45.6 ... cw=296x480
nachher cam.txt: 00000 344 0 640 480 fg=49.0 ... cw=296x480
```

`cw` ist nur die Fensterbreite der Heilungspruefung und bleibt 296; die
tatsaechlich composite Spaltenzahl ist jetzt 640. Der h-Dump zeigt die alte
Grenze bei Bildschirmspalte 296:

| Fenster | vorher gegen bg_0025 | vorher gegen 0025_banjo | nachher gegen bg_0025 |
|---|---|---|---|
| links 0..295 | MAD 95,21 (>10: 79,7 %) | 101,66 | 57,60 |
| rechts 296..639 | MAD **6,96** (>10: 6,9 %) | **150,58** | **7,03** |

Links stand also die 8-Bit-Buehne (mit Banjo), rechts reiner HD-Hintergrund.
Nach dem Fix werden alle 640 Spalten gegen die Vorlage geprueft; der
Vordergrundanteil steigt von 45,6 auf 49,0 %. Bei sonst gleichem Stand aendern
sich 1.385 h-Pixel; der grosse Unterschied kommt vom zweiten Fix (0146).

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

### 6.2 8-Bit-Vordergrund nur bis zum Pufferrand

`gfx.cpp:1921`: `visX = MIN(visW, vs->w - sdX)` las bei `xstart=344` nur
296 der 640 sichtbaren Spalten. Der Virt-Screen ist ein Ringpuffer; die
Engine selbst liest in `drawStripToScreen` ab `xstart` ueber die Zeilengrenze
hinaus (die 8 Extrazeilen in `initVirtScreen` sind dieser Ueberlauf). Jetzt ist
`visX = visW` (volle Bildschirmbreite). Die Vergleichsvorlage ist bereits
640 Spalten breit (`HD CLEAN ... gueltig=307200 von 307200`).

## 7. Messung vorher/nachher

Aus `measure_issue27.py`:

```
Kamera/vorher: fg=45.6 %   Kamera/nachher: fg=49.0 %
Hintergrund:   bg_0025 gegen Extraktion MAD  20.95
               0025_banjo gegen Extraktion MAD 149.92
h-Dump rechts (296..639) vorher gegen bg_0025 MAD   6.96
h-Dump rechts (296..639) vorher gegen 0025_banjo MAD 150.58

Banjo-Koerper 0146, sichtbare HD-Flaeche:
  vorher : MAD 121.05
  nachher: MAD  22.95   (355.504 h-Pixel)
Vorher/Nachher gesamt: 269.646 h-Pixel (>10) geaendert

step2.6 vorher : loaded=9  px=1.072.122  kein DRAW kostuem fuer 0146
step2.6 nachher: loaded=10 px=2.635.509  DRAW kostuem actor=5 costume=0146
                 cel=1 hd=(-1376,0) blit=1184x1920
```

Der Koerper wird nach dem Fix also aus der richtigen HD-Textur gezeichnet; die
verbleibende Abweichung von 22,95 kommt aus Figuren-/Kantenmischung, nicht aus
einer fehlenden Flaeche.

## 8. Sichtpruefung

`sicht.sh 27 25` wurde ausgefuehrt. Die beiden Laeufe des Skripts zeigen wegen
der unterschiedlichen HD-Rechenlast nicht denselben Moment (Kamera im HD-Lauf
x~101, im 8-Bit-Lauf x=344; Korrelation 0,012 bzw. -0,000, `ausrichtung.txt` =
unsicher). Deshalb ist das committete Paar `reports/sicht/27/{8bit,hd,diff}.png`
auf Kamera x=344 normalisiert: 8-Bit aus `8bit.raw.png` des sicht-Laufs
(Crop 640x480), HD aus dem reproduzierbaren Dump `after2_dumps/h00000.ppm`
(`HD_FIXED_DELTA=20`). Der Hintergrund, die Kamera und der Banjo-Koerper sind
dieselbe Stelle; nur die Figurenphase kann um wenige Frames abweichen. Die
Abweichung des Skriptpaars steht in `reports/sicht/27/sicht_sh_note.txt`.

## 9. Dateien

```
Aenderung        scummvm/fork/engines/scumm/gfx.cpp (visX, Kostuem-Guard)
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
Sicht            reports/sicht/27/{8bit,hd,diff}.png, meta.json, index.html
```

## 10. Grenzen

- Der 8bit.png des Sichtpaars stammt aus einem eigenen Lauf; die Banjo-Figuren
  koennen gegenueber dem HD-Dump eine andere Animationsphase zeigen.
- Der Fix zeichnet das HD-Kostuem 0146 so, wie es im Pack liegt. Die Textur ist
  gegen das Roh-Cel geprueft (MAD 7,55), aber nicht neu upscaled.
- Die horizontale Ringpuffer-Breite ist fuer alle scrollenden Raeume aktiv. In
  Raum 25 aendert sie bei gleichem Stand nur 1.385 h-Pixel; eine eigene
  Regressionsmessung ueber alle Raeume war nicht Teil dieses Auftrags.
