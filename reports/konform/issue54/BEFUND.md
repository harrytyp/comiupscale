# Befund Issue #54 – Raumobjekte verschwinden beim Oeffnen des Inventars

Lane B, Branch `fix/lane-b54`, Basis `origin/main` = `cea56e15`.
Zielraum: Raum 14 / Slot 99, Objekt `fortbase-elaine-plaque` (obj=383,
`pos=(512,376) sz=(48x40)`, aus `hd_state.log`). Nur Messung, kein Fix.

## Urteil

**(a) Das Objekt fehlt nach dem Oeffnen in beiden Ebenen, weil das geoeffnete
Inventar (Brett) darueber liegt.** Kein HD-only-Fehler: alle 204 in beiden
Ebenen uebereinstimmenden Objektpixel sind nachher in HD *und* in 8 Bit
veraendert. Der Raumzustand bleibt intakt (`where=1` vor und nach dem Oeffnen,
Inventar 4 Objekte).

## Ablauf (reproduzierbar)

`run_54.sh`, Build ueber den Wrapper. Slot 99 laden, 6 s setzen lassen, Inventar
per bis zu vier Tasten `i` schliessen (Slot laedt mit offenem Inventar), 15
Frames warten, Dump vorher (`h00090`/`r00090`, F=256), dann **eine Taste `i`**
zum Oeffnen, 20 Frames warten, Dump nachher (`h00103`/`r00103`, F=299).
Objektlage/-groesse aus `hd_state.log`; Kamera aus `dumps/cam.txt`
(`sdX=262`, `sdTop=0` fuer beide Dumps). HD-Rechteck = 2x Bildschirm,
8-Bit-Rechteck = 1x.

## Zahlen (Rechteck 48x40, Kanalmaximum, Schwelle 40)

| Flaeche | mean_abs | pct>40 |
|---|---:|---:|
| HD vor-vs-nach | 79.28 | 99.80 % |
| HD nach-vs-Hintergrund ohne Objekt | 88.57 | 100.00 % |
| HD vor-vs-Hintergrund ohne Objekt | 11.78 | 14.39 % |
| 8 Bit vor-vs-nach | 86.08 | 98.65 % |
| 8 Bit nach-vs-Hintergrund ohne Objekt | 84.59 | 98.65 % |
| 8 Bit vor-vs-Hintergrund ohne Objekt | 5.10 | 10.62 % |

Hintergrund ohne Objekt: HD-Asset `bg_0014.png` an der Kameraposition
(Composite liest `camX=sdX*4`, `h`-Dump ist 2x verkleinert), 8-Bit aus
`hd_clean_full.ppm` (Spalte `Raum-x - xstart=340`).

Getrennt gezaehlt:

| Ebene | Rechteck | Objektpixel vor-vs-Bg>40 | davon nach-vs-vor>40 | nach noch Bg | Rechteck nach-vs-Bg>40 |
|---|---:|---:|---:|---:|---:|
| HD | 7680 px | 1105 | 1091 | 0 | 7680 |
| 8 Bit | 1920 px | 204 | 204 | 0 | 1894 |

Objektpixel in **beiden** Ebenen: 204; davon nach-vs-vor>40 in HD 204, in
8 Bit 204, in beiden 204. Also 0 Objektpixel bleiben in nur einer Ebene stehen,
d. h. kein Hinweis auf einen reinen HD-Zeichenfehler.

## Beleg, dass es das Inventarbrett ist

Nach dem Oeffnen ist das Rechteck in beiden Ebenen braun (HD Mittel
RGB ≈ (114,58,20), 8 Bit ≈ (114,63,25)); vorher (HD ≈ (94,134,116),
8 Bit ≈ (93,141,142)). Die Bildraender sind vor/nach unveraendert
(z. B. oben links beide `(75,151,239)`, unten rechts beide `(124,91,39)`),
nur die mittlere Brettflaeche aendert sich. Der Objektzustand bleibt
`obj=383 ... where=1` (F=256 und F=299). Damit verdeckt das Inventar das
Raumobjekt; das Objekt verschwindet nicht aus dem Raumzustand.

Nicht gemessen: ob das Objekt nach dem *Schliessen* des Inventars wieder
erscheint. Das war nicht Teil dieses Auftrags.

## Raum 22 / Fass

Lane B, Branch `fix/lane-b54c`, Basis `origin/main` = `bc9c9d18`. Nur Messung,
kein Fix. Lauf `reports/konform/issue54/run_54c.sh`, Auswertung
`reports/konform/issue54/run_54c_analyse.py 65 80` (Rohausgabe in
`reports/konform/issue54/analysis_54c.txt`).

### Ablauf

Slot 99 laden, Inventar per `i` schliessen, per FIFO `room 22` wechseln und
~15 Frames warten. Im Log: `ROOM CHANGE: entering room 22` und
`curRoom=22`. Dump vorher `h00065`/`r00065` (Engine-Frame 196), dann **eine
Taste `i`**, 20 Frames warten, Dump nachher `h00080`/`r00080` (Frame 241).
Inventar 0 -> 1. Kamera `sdX=262`, `sdTop=0` in beiden Dumps.

### Fass aus dem Log

`ROOM OBJ: obj=587 name=clring-a-keg-gone pos=(472,176) sz=(160x96)` (State 1),
`DRAW raumobj obj=587 room=22 state=0 hd=(840,704) 8bit=(210,176) sz=640x384`.
Das ist das einzige Fass/Keg-Objekt in Raum 22. HD-Asset aus
`object_map.json`: `0022_clring-a-keg-gone_0000.png` (State 0, wie gezeichnet);
ein `art=`-Feld schreibt der Log nur im Blast-Pfad (`OBJTRACE ... art=`), der
Raumobjekt-Pfad schreibt `DRAW raumobj`. Rechteck: HD 320x192 im `h`-Dump,
8 Bit 160x96 im `r`-Dump.

### Zahlen (Fass-Rechteck, Kanalmaximum, Schwelle 40)

| Flaeche | mean_abs | pct>40 |
|---|---:|---:|
| HD vor-vs-nach | 80.94 | 97.50 % |
| HD nach-vs-Hintergrund ohne Objekt | 89.79 | 99.43 % |
| HD vor-vs-Hintergrund ohne Objekt | 26.51 | 25.74 % |
| 8 Bit vor-vs-nach | 78.35 | 97.06 % |
| 8 Bit nach-vs-Hintergrund ohne Objekt | 76.99 | 97.31 % |
| 8 Bit vor-vs-Hintergrund ohne Objekt | 4.23 | 3.76 % |

Hintergrund ohne Objekt: HD `bg_0022.png` (4x, `camX=sdX*4`), 8 Bit
`hd_clean_full.ppm` (in diesem Lauf per `HD_DUMP_CLEAN=1` fuer Raum 22 neu
abgelegt, `xstart=262`).

Getrennt gezaehlt (Objektpixel = vor-vs-Hintergrund > 40):

| Ebene | Rechteck | Objektpixel | davon nach-vs-vor>40 | nach noch Bg | Rechteck nach-vs-Bg>40 |
|---|---:|---:|---:|---:|---:|
| HD | 61440 px | 15812 | 14552 | 11 | 61090 |
| 8 Bit | 15360 px | 578 | 541 | 0 | 14947 |

Objektpixel in beiden Ebenen: 578; davon nach-vs-vor>40 in HD 577, in 8 Bit
541, in beiden 541. Es bleiben also keine Fasspixel in nur einer Ebene stehen.

### Urteil

**(a) Beide Ebenen: das Inventarbrett liegt nach dem Oeffnen ueber dem Fass.**
Das Fass-Rechteck ist vorher in HD das gezeichnete Keg (HD vor-vs-Bg 26.51 /
25.74 %, 8 Bit vor-vs-Clean 4.23 / 3.76 %, weil die 8-Bit-Vorlage das
Raumobjekt enthaelt), nachher in **beiden** Ebenen braun
(HD Mittel RGB ≈ (127,67,42), 8 Bit ≈ (128,68,43)), also das Brett. Die
HD-Zeichenspur bestaetigt das: ab dem Oeffnen (F=199) steht
`SKIP obj=587 verdeckt (Treffer 53 von 681)`, also HD zeichnet das Fass gar
nicht mehr, weil es verdeckt ist; 8 Bit zeigt an derselben Stelle ebenfalls
das Brett. Der Raumzustand bleibt intakt: `obj=587 ... where=1` vor (F=181)
und nach (F=231) dem Oeffnen. Kein HD-only-Fehler, keine Codestelle noetig.

Nicht gemessen: ob das Fass nach dem *Schliessen* des Inventars wieder
erscheint.
