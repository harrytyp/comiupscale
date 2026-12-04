# Issue #25f, Raum 79: die 2 px waagerechte Verschiebung ab Bild 72

## Ergebnis

Bei der SAD-Rechnung liegt das Minimum in allen 15 Bildern bei dx = 0 (Bild 74 im
640er-Bild: 2.8174 bei dx 0, 2.8325 bei dx 1, 2.9872 bei dx 2; in HD: 2.7590,
2.7686, 2.8038), waehrend der FFT-Best-Shift aus `harness/ab_scroll.py` bei einer
sehr flachen Korrelationsspitze (Bild 74: dx 1 und dx 2 auf vier Stellen gleich)
von 0 auf 1 und 2 umspringt; die 2 px sind damit ein Artefakt der
Best-Shift-Auswertung und keine waagerechte Verschiebung der HD-Ebene.

## Messaufbau

Daten: `stage25f/scan/s0NN_raum79_cam320.ppm` (1280x960) und
`stage25f/ref/r0NN_raum79_cam320.ppm` (640x480), NN = 066..080. md5 von r074:
`501e582d87ef4c4dbf88de98d1558892`.

Der Scan wird mit Faktor 2 und BOX auf 640x480 verkleinert. SAD ist der mittlere
Betrag je RGB-Kanal, dy ist immer 0. Dieselbe Rechnung laeuft zusaetzlich in
HD-Aufloesung gegen die mit NEAREST auf 1280x960 gezogene Vorlage, also mit
denselben Pixeln wie `analyze_pair` in `harness/ab_scroll.py`. Der FFT-Vergleich
ist der unveraenderte `best_shift` aus `harness/ab_compare.py`.

```
python3 reports/konform/issue25f/analyse_25f.py > reports/konform/issue25f/messung_25f.txt
```

Kontaktbild: `reports/konform/issue25f/uebersicht_25f.png`. Die vollstaendigen
Tabellen stehen in `messung_25f.txt`.

## 1. Best-Shift je Paar, SAD statt FFT

640x480, Scan per BOX/2, SAD (RGB-Mittel), dy = 0. Auszug:

| Bild | dx 0 | dx 1 | dx 2 | Minimum |
|---|---|---|---|---|
| 66 | 2.8779 | 2.9449 | 3.1439 | 0 |
| 71 | 2.8365 | 2.8729 | 3.0463 | 0 |
| 72 | 2.8315 | 2.8603 | 3.0271 | 0 |
| 73 | 2.8263 | 2.8483 | 3.0088 | 0 |
| 74 | 2.8174 | 2.8325 | 2.9872 | 0 |
| 80 | 2.7736 | 2.7783 | 2.9282 | 0 |

In allen 15 Bildern ist dx = 0 das Minimum, und dx 0 < dx 1 < dx 2 gilt
durchgehend. Bei 640 Pixeln gibt es keinen Sprung zwischen Bild 71 und 74.

Dieselbe Rechnung in HD-Aufloesung, ebenfalls dy = 0:

| Bild | SAD dx 0 | SAD dx 1 | SAD dx 2 | SAD-Minimum | FFT dx | FFT Guete |
|---|---|---|---|---|---|---|
| 66 | 2.8277 | 2.8573 | 2.9209 | 0 | 0 | 7.42 |
| 71 | 2.7804 | 2.7993 | 2.8453 | 0 | 0 | 6.56 |
| 72 | 2.7759 | 2.7916 | 2.8336 | 0 | 1 | 6.40 |
| 73 | 2.7687 | 2.7822 | 2.8208 | 0 | 1 | 6.28 |
| 74 | 2.7590 | 2.7686 | 2.8038 | 0 | 2 | 6.18 |
| 80 | 2.7149 | 2.7233 | 2.7553 | 0 | 2 | 5.82 |

Die SAD-Spitze bleibt in HD in jedem Bild bei dx = 0. Der FFT-Wert springt erst
bei Bild 72 auf 1 und ab Bild 74 auf 2. Die Rohwerte der Kreuzkorrelation
zeigen, warum: bei Bild 71 liegt dx 0 (2.4917e+08) nur 0.09 Prozent vor dx 1
(2.4895e+08); bei Bild 74 sind dx 1 und dx 2 beide 2.4939e+08. Der Argmax
wechselt also innerhalb eines praktisch flachen Plateaus, nicht wegen einer
messbaren Verschiebung.

## 2. Flaechen

640x480, SAD dx 0 / dx 1 / dx 2. Die drei Bereiche liegen im Referenzbild:

| Bereich | Box (x0,y0,x1,y1) | Bild 71 | Bild 74 | Minimum 66..80 |
|---|---|---|---|---|
| ohne Figur | 420,160,620,440 | 2.7878 / 2.8305 / 2.9723 | 2.7994 / 2.8411 / 2.9811 | dx 0 in allen 15 |
| Figur/Objekt | 88,38,122,72 | 16.9328 / 16.9285 / 17.0591 | 17.0288 / 17.0366 / 17.0848 | wechselt -2 bis +1 |
| Detail, zwei Streben | 126,0,196,48 | 8.3688 / 11.0758 / 13.5834 | 6.5453 / 7.4002 / 8.1188 | dx 0 in allen 15 |

Der flaechige Hintergrund und das statische Detail haben in jedem Bild das
Minimum bei dx = 0; dx 1 und dx 2 sind dort deutlich schlechter, im Detail
bereits um 2.7 beziehungsweise 5.2 Punkte (Bild 71). Nur im kleinen bewegten
Bereich wandert das Minimum zwischen -2 und +1 (Bild 72 und 73: -1, Bild 80:
-2), nie stabil auf +2. Das ist Animation eines Objekts, keine gleichgerichtete
Verschiebung der ganzen Ebene.

Der Bereich "Figur/Objekt" ist das einzige Element, das nach Ausrichtung der
Vorlage uebrig bleibt: Bild 71 gegen 74, senkrecht um dy = +12 verschoben,
ergibt in der Vorlage 0 geaenderte Pixel, im Scan 363 Pixel ueber 16 (0.121
Prozent, Box x 97..112, y 35..65). Vor dem sauberen HD-Hintergrund
(`hd/backgrounds/0079_clifface.png`, Crop HD y 280) hat dieses Objekt die
Komponente 693 Pixel, HD x 194..226, y 94..132.

## 3. Was zwischen Bild 71 und 74 dazukommt

Differenz der Vorlagen 71 und 74, Schwelle auf dem groessten RGB-Kanal:

| Schwelle | Pixel | Anteil | Bounding-Box |
|---|---|---|---|
| > 8 | 8234 | 2.68 % | 0,0,639,479 |
| > 16 | 855 | 0.28 % | 124,0,639,395 |
| > 32 | 305 | 0.10 % | 130,0,191,24 |

Es kommt kein neues Objekt hinzu. Die Vorlage laeuft zwischen 71 und 74
senkrecht um 12 Pixel nach oben (71->72, 72->73, 73->74 jeweils dy = +4, SAD
0.0000; 66->80 dy = +56, SAD 0.0000). Nach dieser Ausrichtung ist die Vorlage
pixelgleich, Rest ueber 16: 0 Pixel. Die Bounding-Box der grossen Einzel-
aenderung x 130..191, y 0..24 ist der untere Teil von zwei hellen senkrechten
Streben am oberen Rand. Dieselben Streben stehen schon in Bild 66 im Bild und
wandern durch den senkrechten Lauf oben hinaus. Vor dem sauberen HD-Hintergrund
sind es die Komponenten HD x 281..291, y 0..31 (184 Pixel) und HD x 350..384,
y 0..50 (508 Pixel). Das ist die Stelle, die im direkten Differenzbild 71/74
auffaellt; sie ist nicht Ursache der 2 px, sondern Folge der senkrechten
Kamerabewegung.

## Grenzen

* Gemessen sind 15 Bilder 066..080 aus den 117 Paaren des Laufs, nicht die ganze
  Folge. Die Aussage gilt fuer diesen Abschnitt; die Bilder davor und danach
  wurden nicht nachgerechnet.
* Die Trennung "Figur/Objekt" und "Streben" stuetzt sich auf die Geometrie und
  die Komponenten vor dem sauberen HD-Hintergrund. Eine biologische oder
  spielinterne Objektbezeichnung wird daraus nicht abgeleitet.
* Die HD-Hintergrundprobe benutzt `hd/backgrounds/0079_clifface.png`. Ohne diese
  Datei bleiben die Kernzahlen aus `stage25f` unveraendert; nur die Objekt-
  komponenten in Abschnitt 2 und 3 entfallen.
* Eine 1:1-Verkleinerung per NEAREST macht dx 0 und dx 1 fast gleich und kippt
  in Bild 73 um 0.0011. Das ist eine Alias-Probe, keine Verschiebung; die
  flaechentreue BOX-Verkleinerung und die HD-Rechnung sind eindeutig.
