# Befund Issue #54d – Verschwinden Raumobjekte beim Inventar-Oeffnen noch?

Lane B, Branch `fix/lane-b54d`, Basis `origin/main` = `b58a3a63` (Heilfix #53).
Ein ScummVM-Prozess, Slot 99, Raum 14 (Ladezustand) und per FIFO Raum 22.
Nur Messung, kein Fix, keine Code-Aenderung.

## Urteil

**(a) Das Inventarbrett verdeckt die Raumobjekte in beiden Ebenen wie bisher –
kein HD-only-Verlust, kein echter Objektzustandsverlust, und die Zahlen sind
gegenueber #54 (Raum 14) und #54c (Raum 22) unveraendert; `b58a3a63` aendert
dieses Verhalten nicht.**

## Ablauf (reproduzierbar)

`run_54d.sh`, Build ueber den Wrapper (`build.log`). Slot 99 laden (Inventar ggf.
per `i` schliessen), dann in Raum 14 Dump vorher (`h00050`/`r00050`, Engine-Frame
151), eine Taste `i`, warten bis `inv=1`, Dump nachher (`h00063`/`r00063`, Frame
190). Inventar schliessen, per FIFO `room 22`, ~15 Frames warten, Dump vorher
(`h00087`/`r00087`, Frame 262), eine Taste `i`, warten bis `inv=1`, Dump nachher
(`h00102`/`r00102`, Frame 307). Kamera `sdX=262`, `sdTop=0` in allen vier Dumps
(`dumps/cam.txt`). HD-Rechteck = 2x Bildschirm, 8-Bit-Rechteck = 1x.

## Tabelle Messpunkt / Wert / Quelle

| Messpunkt | Wert | Quelle |
|---|---|---|
| Build | rc=0, nur `gfx.o` neu | `run_54d/build.log` |
| Laden | `room=14`, Inventar geschlossen, `inv=0` | `run_54d/summary.txt`, `FRAMESTATE t=26454` |
| Raum 14 vor Oeffnen | `inv=0`, Dump `h00050`/`r00050`, Frame 151 | `summary.txt`, `dumps/frames.txt` |
| Raum 14 nach Oeffnen | `inv=1`, Dump `h00063`/`r00063`, Frame 190 | `FRAMESTATE t=26632`, `summary.txt` |
| Raum 22 vor Oeffnen | `inv=0`, Dump `h00087`/`r00087`, Frame 262 | `summary.txt`, `dumps/frames.txt` |
| Raum 22 nach Oeffnen | `inv=1`, Dump `h00102`/`r00102`, Frame 307 | `FRAMESTATE t=43750`, `summary.txt` |
| Plaque Zustand vor/nach | `where=1` bei F=137 und F=183 | `run_54d/hd_state.log` |
| Fass Zustand vor/nach | `where=1` bei F=244 und F=297 | `run_54d/hd_state.log` |
| Fass HD-Spur | DRAW bis F=263, dann `SKIP obj=587 verdeckt (Treffer 53 von 681)` ab F=264 | `run_54d/hd_state.log` |
| Plaque HD-Spur | keine DRAW/SKIP-Overlay-Zeile fuer obj=383; nur `hdperf: lade objekt obj=383` F=87 | `run_54d/hd_state.log` |
| HD Raum 14 vor-vs-nach | mean_abs 79.26, pct>40 99.80 % | `analysis_54d.txt` |
| HD Raum 14 nach-vs-Hintergrund | mean_abs 88.57, pct>40 100.00 % | `analysis_54d.txt` |
| 8 Bit Raum 14 vor-vs-nach | mean_abs 86.08, pct>40 98.65 % | `analysis_54d.txt` |
| 8 Bit Raum 14 nach-vs-Hintergrund | mean_abs 84.59, pct>40 98.65 % | `analysis_54d.txt` |
| HD Raum 22 vor-vs-nach | mean_abs 80.94, pct>40 97.50 % | `analysis_54d.txt` |
| HD Raum 22 nach-vs-Hintergrund | mean_abs 89.79, pct>40 99.43 % | `analysis_54d.txt` |
| 8 Bit Raum 22 vor-vs-nach | mean_abs 78.35, pct>40 97.06 % | `analysis_54d.txt` |
| 8 Bit Raum 22 nach-vs-Hintergrund | mean_abs 76.99, pct>40 97.31 % | `analysis_54d.txt` |

Vergleich zum Vorlauf (unveraendert): Raum 14 #54 HD 79.28/99.80, 8 Bit
86.08/98.65 (`analysis.txt`); Raum 22 #54c HD 80.94/97.50, 8 Bit 78.35/97.06
(`analysis_54c.txt`).

## Objektbelege aus `hd_state.log`

Raum 14, Plaque (vor Oeffnen F=137, nach Oeffnen F=183):

```
F=87  ROOM OBJ: oi=9 obj=383 fl=0 state=0 pos=(512,376) sz=(48x40) name=fortbase-elaine-plaque
F=87  hdperf: lade objekt obj=383 room=14 state=0 ms=2 w=192 h=160 call=intern cache=kalt
F=120 INVOBJ: oi=9 obj=383 fl=0 state=0 parent=0 pos=(512,376) sz=(48x40)
F=137 JEV OBJSTATE: obj=383 name=fortbase-elaine-plaque pos=(512,376) sz=(48x40) where=1 untouch=1
F=183 JEV OBJSTATE: obj=383 name=fortbase-elaine-plaque pos=(512,376) sz=(48x40) where=1 untouch=1
```

Raum 22, Fass (vor Oeffnen F=244, nach Oeffnen F=297):

```
F=200 ROOM OBJ: oi=44 obj=587 fl=0 state=1 pos=(472,176) sz=(160x96) name=clring-a-keg-gone
F=244 JEV OBJSTATE: obj=587 name=clring-a-keg-gone pos=(472,176) sz=(160x96) where=1 untouch=1
F=263 DRAW raumobj obj=587 room=22 state=0 hd=(840,704) 8bit=(210,176) sz=640x384 surf=640x384 fl=0
F=264 SKIP obj=587 verdeckt (Treffer 53 von 681)
F=297 JEV OBJSTATE: obj=587 name=clring-a-keg-gone pos=(472,176) sz=(160x96) where=1 untouch=1
```

Inventar-Umschaltung (Framestate):

```
FRAMESTATE t=26454 ... inv=0   (vor Raum 14)
FRAMESTATE t=26632 ... inv=1   (nach Raum 14)
FRAMESTATE t=34633 ... inv=0   (vor Raum 22)
FRAMESTATE t=43750 ... inv=1   (nach Raum 22)
```

Die Plaque ist als `fl=0 state=0` gelistet; fuer obj=383 gibt es in diesem Lauf
weder `DRAW raumobj` noch `SKIP obj=383` (nur die Ladezeile). Ihre Sichtbarkeit
vor dem Oeffnen und die Brettfarbe danach belegt der Pixelvergleich, nicht die
Overlay-Spur. Das Fass dagegen wird bis F=263 als HD-Overlay gezeichnet und ab
F=264 als verdeckt uebersprungen.

## Pixelzahlen (Rechteck, Kanalmaximum, Schwelle 40)

Raum 14, Plaque-Rechteck (HD 7680 px, 8 Bit 1920 px):

| Ebene | Objektpixel vor-vs-Bg>40 | davon nach-vs-vor>40 | nach noch Bg | Rechteck nach-vs-Bg>40 |
|---|---:|---:|---:|---:|
| HD | 1104 | 1090 | 0 | 7680 |
| 8 Bit | 204 | 204 | 0 | 1894 |

Objektpixel in beiden Ebenen: 204; davon nach-vs-vor>40 in HD 204, in 8 Bit 204,
in beiden 204. Mittlere RGB im Rechteck: HD vor (94.3,134.4,115.4) -> nach
(113.6,58.4,19.7); 8 Bit vor (92.7,140.5,142.4) -> nach (114.5,62.7,24.8).

Raum 22, Fass-Rechteck (HD 61440 px, 8 Bit 15360 px):

| Ebene | Objektpixel vor-vs-Bg>40 | davon nach-vs-vor>40 | nach noch Bg | Rechteck nach-vs-Bg>40 |
|---|---:|---:|---:|---:|
| HD | 15812 | 14552 | 11 | 61090 |
| 8 Bit | 578 | 541 | 0 | 14947 |

Objektpixel in beiden Ebenen: 578; davon nach-vs-vor>40 in HD 577, in 8 Bit 541,
in beiden 541. Mittlere RGB im Rechteck: HD vor (56.7,103.6,112.6) -> nach
(127.1,66.5,41.6); 8 Bit vor (59.2,106.2,113.0) -> nach (127.8,67.7,42.8).

Nach dem Oeffnen ist das jeweilige Rechteck in beiden Ebenen braun (Brettfarbe),
vorher traegt es das Objekt/den Raumhintergrund. Der Objektzustand bleibt in
beiden Raeumen `where=1`. Damit verdeckt das Brett das jeweilige Raumobjekt in
HD und 8 Bit gleichermassen; es verschwindet nicht aus dem Raumzustand.

## Logpfade

- `reports/konform/issue54/run_54d/build.log`
- `reports/konform/issue54/run_54d/run.log`
- `reports/konform/issue54/run_54d/hd_state.log`
- `reports/konform/issue54/run_54d/summary.txt`
- `reports/konform/issue54/run_54d/dumps/` (`cam.txt`, `frames.txt`, `h*.ppm`, `r*.ppm`)
- `reports/konform/issue54/run_54d/hd_clean_room14.ppm`, `hd_clean_room22.ppm`
- `reports/konform/issue54/analysis_54d.txt`
- Auswerteskript: `reports/konform/issue54/run_54d_analyse.py`
- Laufskript: `reports/konform/issue54/run_54d.sh`

Nicht gemessen: ob die Objekte nach dem *Schliessen* des Inventars wieder
erscheinen (nicht Teil dieses Auftrags).
