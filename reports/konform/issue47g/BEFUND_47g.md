# Befund #47g – passt die im HD-Bild gezeichnete Huhn-Zelle zum 8-Bit-Cel?

**Antwort: Ja – fuer die dichte Huhn-Zelle (Akteur 26, Kostuem 0068, cel=0) ist die im
HD-Bild gezeichnete Zelle dieselbe wie im 8-Bit-Cel: gleiche Silhouette, gleiche
Ausdehnung, gleicher Bezugspunkt.** Gemessen an Frame **F=175** (Raum-14-Wiedereintritt,
Lauf `run_spy`, ROOM9_F=82 / ROOM14_F=112). Die Zellindizes sind ohnehin bauartbedingt
gleich (siehe unten); hier ist zusaetzlich der Inhalt an der Box gemessen.

Fuer die schuere Zelle **0070/cel 6** (Akteur 30) ist der Cel-Index ebenfalls gleich, die
HD-Maske ist aber deutlich voller als die 1x-Cel (IoU 0.30). Diesen Einzelfall bewerte ich
als **nicht entscheidbar** (HD-Textur vs. unsichere Alpha-Maske der duennen Cel), nicht als
Widerspruch zur Zellidentitaet.

## Lauf und Frame

- Harnisch: `reports/konform/issue47f/run_capture_match.sh`
- RUN: `reports/konform/issue47g/run_spy`, `ROOM9_F=82 ROOM14_F=112`, zusaetzlich `HD_SPY=1`.
- Frame aus dem Trace: **F=175** (Dump-Index 16, `frames.txt`), nach der Rueckkehr werden
  dort sieben Huhn-Akteure (Kostuem 0067..0070) in **beiden** Pfaden gezeichnet
  (`DRAW8 skip=-` und `DRAWHC skip=-`): Akteure 19, 21, 24, 26, 27, 28, 30.
- Die Kostuemzuordnung von Skript 88 ist pro Lauf nicht stabil (ein früherer Lauf hatte
  andere Slots); alle Zahlen hier gehören zu `run_spy`.

Der 8-Bit-Dump `r*.ppm` ist 457x480: `seqW = MIN(_screenWidth, vs->w - sdX)` mit
`sdX=183` (`cam.txt`). Deshalb haben Akteure mit Anker-x >= 457 keinen r-Crop; ihre
HD-Messung steht trotzdem in der Tabelle.

## Tabelle (F=175, Box = blit/4 in Anzeigekoordinaten)

`HD-BBox` ist die freigestellte HD-Figur global; `Ref` = HD-BBox-Ursprung minus
Anker-Ursprung (0,0 heisst: sitzt exakt am getrackten Bezugspunkt). `IoU HD/Cel` =
HD-Figur gegen Alphamaske der 8-Bit-Cel. `r-Treffer` = r-Pixel unter der Cel-Maske, die
exakt eine Cel-Palettenfarbe tragen (Palette kann zyklisch verschoben sein).

| Akteur | Kost | cel | Anker | Box | gespiegelt | HD-Px | Cel-Px | IoU HD/Cel | HD-BBox | Ref | r-Treffer |
|---:|---:|---:|---:|---:|:---:|---:|---:|---:|---|---:|---:|
| 26 | 0068 | 0 | (159,57) | 58x52 | ja | 1833 | 1656 | **0.778** | (101,57)-(158,108) | (0,0) | **1297/1656 (78%)** |
| 30 | 0070 | 6 | (234,119) | 76x68 | ja | 2227 | 710 | 0.299 | (158,119)-(233,186) | (0,0) | 296/710 (42%) |
| 24 | 0067 | 2 | (423,70) | 8x9 | ja | 43 | 36 | 0.681 | (421,71)-(428,78) | (6,1) | 22/36 |
| 19 | 0067 | 2 | (469,111) | 12x13 | nein | 93 | 74 | 0.740 | (470,110)-(481,122) | (1,-1) | kein r-Crop |
| 21 | 0067 | 6 | (502,149) | 10x11 | nein | 63 | 51 | 0.810 | (502,149)-(511,159) | (0,0) | kein r-Crop |
| 27 | 0067 | 6 | (538,147) | 10x11 | nein | 76 | 51 | 0.671 | (538,147)-(547,157) | (0,0) | kein r-Crop |
| 28 | 0068 | 10 | (569,302) | 21x17 | ja | 83 | 64 | 0.652 | (548,302)-(568,318) | (0,0) | kein r-Crop |

HD-Mittelwerte RGB der Figur (nur zur Kontrolle, Form ist das Kriterium), z. B. Akteur 26:
HD `211,191,147`, r unter derselben Maske `187,182,149` – gleiche helle Huhn-Farbe.
Akteur 30: HD `99,64,48`, r `116,106,88`.

Kleine/spaerliche Zellen (8x9 bis 21x17) sind wegen Quantisierung und Nachbarfiguren
weniger belastbar; beim 8x9-Fall 24 sitzt die HD-BBox 6 px neben dem Anker. Das ist in
der Tabelle als `Ref=(6,1)` sichtbar und wird nicht als Beleg verwendet.

## Warum derselbe Cel-Index?

Der HD-Pfad uebernimmt den Cel-Index direkt aus dem 8-Bit-AKOS-Zeichenbefehl:
`_hdLimbCel[limb] = (code & AKC_CelMask)` in `scummvm/fork/engines/scumm/akos.cpp:394`
(Einzelcel) bzw. `:458` (DrawMany). `renderHDComposite` laedt genau diesen Index:
`loadCostume(a->_costume, cel, ...)` in `scummvm/fork/engines/scumm/gfx.cpp:3848-3849`,
der Trace `DRAW kostuem ... cel=...` wird in `gfx.cpp:4025` aus derselben Variable
geschrieben. Es gibt keine separate HD-Cel-Tabelle, die den Index verschieben koennte.

## Zusatzprobe: Cel direkt aus dem Kostuem-Pack

1x-Referenz (aus `game/COMI.LA0` mit `scripts/extract_costumes_fixed.py` extrahiert,
committet): `reports/konform/issue47g/cel/LFLF_0014_AKOS_0068_aframe_0.png`.
HD-Textur derselben Zelle:
`/opt/data/local/comi-hd-repo/hd/costumes/LFLF_0014_AKOS_0068_aframe_0.png`.

Vergleich der Alphamasken auf die getrackte Box skaliert (Form, nicht Farbe):

| Akteur | Kost/cel | IoU (1x-Cel, HD-Textur) | 1x-Px | HD-Textur-Px |
|---:|---:|---:|---:|---:|
| 26 | 0068/0 | **0.936** | 1656 | 1770 |
| 19 | 0067/2 | 0.949 | 74 | 78 |
| 21 | 0067/6 | 0.895 | 51 | 57 |
| 24 | 0067/2 | 0.878 | 36 | 41 |
| 27 | 0067/6 | 0.895 | 51 | 57 |
| 28 | 0068/10 | 0.703 | 64 | 91 |
| 30 | 0070/6 | 0.628 | 710 | 1130 |

Fuer die dichten Huhn-Cels (0067/0068) ist die installierte HD-Textur also fast deckungsgleich
mit der 1x-Cel (IoU 0.88-0.95). Die Abweichung bei 0070/6 und 0068/10 erklaert den niedrigen
HD/Cel-Wert dort: die 1x-Cel ist sehr duenn (0070/6: 1385 deckende Punkte von 107x96), die
HD-Maske ist voller. Ob das HD-Kunst oder eine ungenaue Alpha-Extraktion der 1x-Cel ist,
ist mit dieser Messung **nicht entscheidbar**.

## Urteil

- **Zellidentitaet:** ja, gleicher `cel`-Index fuer HD und 8-Bit (Code oben), fuer alle
  sieben Akteure.
- **Silhouette/Ausdehnung/Bezugspunkt (dichte Huhn-Zelle):** ja. Akteur 26: HD-Figur
  1833 px vs. Cel 1656 px (+11%), HD-BBox deckt die 58x52-Box exakt, `Ref=(0,0)`,
  78% der Cel-Maske liegt im 8-Bit-r auf exakten Cel-Palettenfarben. HD-Textur vs. 1x-Cel
  IoU 0.936.
- **Sonderfall 0070/6:** Zellindex gleich, Form nicht identisch (IoU 0.30 bzw. Textur/Cel
  0.63) – **unklar**, kein Beleg fuer einen falschen Cel-Index.
- **Kein Fix** noetig/belegt; keine Code- oder Asset-Aenderung.

## Nachrechnen

Die Zahlen stehen in den committeten Crops/Cels; die beiden Befehle:

```
python3 reports/konform/issue47g/analyse_47g.py
python3 reports/konform/issue47g/hdtex_probe_47g.py
```

Rohdaten/Crops neu erzeugen (braucht den globalen Dump und die Spur aus `run_spy`):

```
RUN=$PWD/reports/konform/issue47g/run_spy ROOM9_F=82 ROOM14_F=112 HD_SPY=1 \
  reports/konform/issue47f/run_capture_match.sh
python3 reports/konform/issue47g/make_crops_47g.py
```

Crops: `reports/konform/issue47g/crops/`, Cel: `reports/konform/issue47g/cel/`,
Spurauszug: `reports/konform/issue47g/trace_F175.txt`.
