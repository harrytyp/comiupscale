# Issue #25f, Raum 79: die 2 px waagerechte Verschiebung ab Bild 72

## Ergebnis

Die 640er-SAD ohne Umlauf zeigt auf der vollen Flaeche in 14 von 15 Bildern das
Minimum bei dx = -1, in Bild 66 praktisch gleichauf mit dx = 0 (2.8792 gegen
2.8779, Unterschied 0.0013). Das ist keine Verschiebung der Bildebene, sondern
die schwarze rechte Scan-Randspalte: HD-Spalte 1279 ist vollstaendig schwarz,
HD-Spalte 1278 halb dunkel; nach BOX/2 ist Scan-Spalte 639 entsprechend dunkel
(Mittel 15.5/22.8/24.6 statt 60.7/91.3/99.9 in der Vorlage, SAD 62.9875 bei
Bild 74). dx = -1 schneidet diese Spalte als ungueltigen Ueberlapp ab, dx = 0
und dx > 0 nicht. Ohne Spalte 639 liegt dx = 0 in allen 15 Bildern vorn (Bild
74: dx0 2.7232, dx-1 2.7692; Bild 66 schon mit Spalte dx0 2.8779, dx-1 2.8792).

Die HD-SAD hat in allen 15 Bildern das Minimum bei dx = 0; bei Bild 74 ist dx 2
um 2.2 Prozent schlechter als dx 0 (2.8178 gegen 2.7572). Der FFT-Best-Shift
springt bei einer sehr flachen Korrelationsspitze (Bild 74: dx 1 und dx 2 auf
vier Stellen gleich, 2.4939e+08) von 0 auf 1 und 2. Die 2 px bleiben damit ein
Artefakt der Best-Shift-Auswertung und keine waagerechte Verschiebung der
HD-Ebene. Die scheinbare dx = -1 ist ein Randartefakt des Scans, kein zweiter
Befund.

## Messaufbau

Daten: `stage25f/scan/s0NN_raum79_cam320.ppm` (1280x960) und
`stage25f/ref/r0NN_raum79_cam320.ppm` (640x480), NN = 066..080. md5 von r074:
`501e582d87ef4c4dbf88de98d1558892`.

Der Scan wird mit Faktor 2 und BOX auf 640x480 verkleinert. SAD ist der mittlere
Betrag je RGB-Kanal, dy ist immer 0. Die Verschiebung rechnet ohne `np.roll`
nur auf dem gueltigen Ueberlappungsbereich: dx > 0 vergleicht `ref[:, :W-dx]`
mit `scan[:, dx:]`, dx < 0 umgekehrt. Dieselbe Rechnung laeuft zusaetzlich in
HD-Aufloesung gegen die mit NEAREST auf 1280x960 gezogene Vorlage, mit 6 Pixel
Rand an allen Seiten. Der FFT-Vergleich ist der unveraenderte `best_shift` aus
`harness/ab_compare.py`.

```
python3 reports/konform/issue25f/analyse_25f.py > reports/konform/issue25f/messung_25f.txt
```

Kontaktbild: `reports/konform/issue25f/uebersicht_25f.png`. Die vollstaendigen
Tabellen stehen in `messung_25f.txt`.

## 1. Best-Shift je Paar, SAD statt FFT

640x480, Scan per BOX/2, SAD (RGB-Mittel), dy = 0. Auszug:

| Bild | dx -1 | dx 0 | dx 1 | dx 2 | Minimum |
|---|---|---|---|---|---|
| 66 | 2.8792 | 2.8779 | 3.0003 | 3.1915 | 0 |
| 71 | 2.8088 | 2.8365 | 2.9292 | 3.0903 | -1 |
| 72 | 2.7964 | 2.8315 | 2.9158 | 3.0701 | -1 |
| 73 | 2.7848 | 2.8263 | 2.9038 | 3.0512 | -1 |
| 74 | 2.7692 | 2.8174 | 2.8879 | 3.0290 | -1 |
| 80 | 2.7165 | 2.7736 | 2.8321 | 2.9641 | -1 |

In 14 von 15 Bildern liegt das Minimum bei dx = -1, in Bild 66 praktisch
gleichauf bei dx = 0. dx 0 < dx 1 < dx 2 gilt weiterhin durchgehend, auch
zwischen Bild 71 und 74 gibt es bei 640 Pixeln keinen Sprung.

### Woher dx = -1 kommt

Der Rest des Bildes zerlegt, Mittel ueber alle 15 Bilder fuer
SAD(dx -1) minus SAD(dx 0):

| Bereich | Box (x0,y0,x1,y1) | Mittel dx-1 minus dx0 |
|---|---|---|
| oben | 0,0,640,40 | +0.2060 |
| unten | 0,441,640,480 | -0.0633 |
| links | 0,0,40,480 | +0.0109 |
| rechts ohne Randspalte | 601,0,639,480 | +0.0511 |
| Randspalte | 639,0,640,480 | -60.1170 |
| alles ohne Randspalte | 0,0,639,480 | +0.0584 |

Nur die Randspalte x = 639 zieht dx = -1. Direkt an der Spalte gemessen ist
der SAD bei Bild 74 im dx-0-Vergleich 62.9875, waehrend die Nachbarspalten
x 630..638 im Mittel nur 2.7380 liefern; bei dx = -1 wird ref-Spalte 639
gegen scan-Spalte 638 verglichen und die dunkle Spalte faellt aus dem
gueltigen Ueberlapp. Ohne Spalte 639 ist dx = 0 in allen 15 Bildern das
Minimum (Bild 74: 2.7232 gegen 2.7692 bei dx -1; Bild 66: 2.7847 gegen 2.8795).
Die oberen Zeilen 0..40 ziehen dx = -1 im Mittel sogar ins Schlechtere
(+0.2060), der rechte Rand ohne die letzte Spalte ebenfalls (+0.0511). Die
scheinbare systematische dx = -1 ist damit weder Figur noch Kamerabewegung,
sondern die schwarze Scan-Kante.

Dieselbe Rechnung in HD-Aufloesung, ebenfalls dy = 0:

| Bild | SAD dx 0 | SAD dx 1 | SAD dx 2 | SAD-Minimum | FFT dx | FFT Guete |
|---|---|---|---|---|---|---|
| 66 | 2.8254 | 2.8664 | 2.9405 | 0 | 0 | 7.42 |
| 71 | 2.7792 | 2.8073 | 2.8618 | 0 | 0 | 6.56 |
| 72 | 2.7743 | 2.7996 | 2.8492 | 0 | 1 | 6.40 |
| 73 | 2.7669 | 2.7895 | 2.8353 | 0 | 1 | 6.28 |
| 74 | 2.7572 | 2.7759 | 2.8178 | 0 | 2 | 6.18 |
| 80 | 2.7148 | 2.7311 | 2.7690 | 0 | 2 | 5.82 |

Die SAD-Spitze bleibt in HD in jedem Bild bei dx = 0. Der FFT-Wert springt erst
bei Bild 72 auf 1 und ab Bild 74 auf 2. Die Rohwerte der Kreuzkorrelation
zeigen, warum: bei Bild 71 liegt dx 0 (2.4917e+08) nur 0.09 Prozent vor dx 1
(2.4895e+08); bei Bild 74 sind dx 1 und dx 2 beide 2.4939e+08. Der Argmax
wechselt also innerhalb eines praktisch flachen Plateaus, nicht wegen einer
messbaren Verschiebung. In HD ist dx 2 bei Bild 74 um 2.2 Prozent schlechter
als dx 0 (2.8178 gegen 2.7572).

## 2. Flaechen

640x480, SAD in der Reihenfolge dx -2 / -1 / 0 / +1 / +2. Die drei Bereiche
liegen im Referenzbild:

| Bereich | Box (x0,y0,x1,y1) | Bild 71 | Bild 74 | Minimum 66..80 |
|---|---|---|---|---|
| ohne Figur | 420,160,620,440 | 2.9723 / 2.8305 / 2.7878 / 2.8439 / 2.9886 | 2.9811 / 2.8411 / 2.7994 / 2.8548 / 2.9979 | dx 0 in allen 15 |
| Figur/Objekt | 88,38,122,72 | 17.0591 / 16.9285 / 16.9328 / 17.0450 / 17.0839 | 17.0848 / 17.0366 / 17.0288 / 17.0603 / 17.1041 | wechselt -1 bis +2 |
| Detail, zwei Streben | 126,0,196,48 | 13.5834 / 11.0758 / 8.3688 / 11.4218 / 14.0048 | 8.1188 / 7.4002 / 6.5453 / 7.6456 / 8.5054 | dx 0 in allen 15 |

Der flaechige Hintergrund und das statische Detail haben in jedem Bild das
Minimum bei dx = 0; die Nachbarshifts sind dort deutlich schlechter, im Detail
bei Bild 71 um 2.7 (dx -1) beziehungsweise 5.2 Punkte (dx -2). Nur im kleinen
bewegten Bereich wandert das Minimum zwischen -1 und +2 (Bild 71, 76 und 77:
-1, Bild 80: +2), nie stabil auf +2. Das ist Animation eines Objekts, keine
gleichgerichtete Verschiebung der ganzen Ebene.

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

* Gemessen sind die 15 gestagten Bilder 066..080, nicht die ganze Folge. Die
  Aussage gilt fuer diesen Abschnitt; die Bilder davor und danach wurden nicht
  nachgerechnet.
* Die Trennung "Figur/Objekt" und "Streben" stuetzt sich auf die Geometrie und
  die Komponenten vor dem sauberen HD-Hintergrund. Eine biologische oder
  spielinterne Objektbezeichnung wird daraus nicht abgeleitet.
* Die HD-Hintergrundprobe benutzt `hd/backgrounds/0079_clifface.png`. Ohne diese
  Datei bleiben die Kernzahlen aus `stage25f` unveraendert; nur die Objekt-
  komponenten in Abschnitt 2 und 3 entfallen.
* Der dx = -1-Wert der vollen 640er-Flaeche ist nicht als Verschiebung zu lesen.
  Er entsteht durch das Abschneiden der schwarzen Scan-Randspalte x = 639 im
  gueltigen Ueberlapp. Ohne diese Spalte ist dx = 0 in allen 15 Bildern das
  Minimum.
* Eine 1:1-Verkleinerung per NEAREST macht dx 0 und dx 1 fast gleich. Das ist
  eine Alias-Probe, keine Verschiebung; die flaechentreue BOX-Verkleinerung und
  die HD-Rechnung sind eindeutig.
