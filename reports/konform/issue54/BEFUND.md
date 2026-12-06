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

Geruest fuer Lauf 54c: Slot 99 laden, Inventar schliessen, per FIFO `room 22`
wechseln, Dump vorher, ein `i` zum Oeffnen, Dump nachher. Skript
`reports/konform/issue54/run_54c.sh`. Messwerte folgen nach dem Lauf.
