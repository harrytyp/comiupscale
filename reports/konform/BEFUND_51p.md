# BEFUND 51p – Raum 13: Ist der Luma-Sprung an Cel 67/57 mit dem heutigen Pack noch da?

**Status:** Auswertung der vorhandenen Dumps aus Lauf 51p
(`reports/konform/issue51p/dumps/`, 200 `h`/`r`-Paare) und
`run/hd_state.log`. Kein neuer Dump, kein Build, kein ScummVM-Start,
keine Asset-Aenderung. Die Dumps sind untracked und werden nicht
committet; committet werden nur Messskript, `fenster.csv` und dieser
Befund. Luma wie in 51h/51o: `0.299R + 0.587G + 0.114B`.

Reproduktion (Lane-Wurzel; Laufzeit der Messung < 1 min):

```
python3 reports/konform/issue51p/measure_fenster.py
grep -E "costume=0063 cel=(67|57|19) " run/hd_state.log
grep -E "^(57|67)," reports/konform/issue51o/frames.csv
```

## 0. Antwort in einem Satz

**Der +25-Luma-Sprung ist mit dem heutigen Pack im Fenster nicht mehr
messbar.** Die HD-minus-8-Bit-Fensterdifferenz ist ueber alle 200 Paare
nur **−2,108 bis −1,031 (Median −2,021, 0 Paare mit |Diff|>25)**; an
Cel 67/57 betraegt sie **−2,062 / −2,025** statt der alten
Fensterwerte **+24,477 / +25,638** (dieselbe Methode auf den
51f-Dumps, s. Abschnitt 4). Beim Cel-Wechsel bleibt ein HD-Schritt von
nur **+1,043 (67→19) bzw. −0,874 (19→57)** statt 25,50 / 26,79 in
BEFUND_51f.

## 1. Masse: tatsaechlich verwendete Rechtecke

Alle 200 `h`-Dateien sind `1280x960`, alle 200 `r`-Dateien `640x480`
(wird im Skript je Datei geprueft). Das Verhaeltnis ist daher exakt
**2 in beiden Achsen** – keine geschaetzte Skalierung. Dazu ist die
Kamera in allen 200 Zeilen von `cam.txt` `0 0 640x480` (Skript prueft
jeden Eintrag), also kein Kamera-Offset zwischen HD- und 8-Bit-Bild.

Das Zielfenster aus BEFUND_51h ist `(608,455)–(736,591)` im
1280x960-Dump, dort als 128x136 halboffen umgesetzt. Verwendet:

| Bild | Rechteck (x, y, halboffen) | Groesse |
|---|---|---|
| HD-Dump `h*.ppm` | x [608,736), y [455,591) | 128x136 |
| 8-Bit `r*.ppm`, kontinuierlich (= HD/2) | x [304,368), y [227,5, 295,5) | 64x68 |
| 8-Bit, primaer verwendet | flaechengewichtet ueber exakt dieses Rechteck: Zeilen 227 und 295 mit Gewicht 0,5, Zeilen 228–294 und Spalten 304–367 mit Gewicht 1 (Gewichtssumme 64·68 = 4352) | – |
| 8-Bit, Empfindlichkeit | abdeckend y [227,296) (69 Zeilen); innen y [228,295) (67 Zeilen), je x [304,368) | – |

Die y-Grenzen sind im 8-Bit-Bild nicht ganzzahlig teilbar
(455/2 = 227,5; 591/2 = 295,5), die x-Grenzen schon (608/2 = 304;
736/2 = 368). Darum ist die gewichtete Variante die primaere; die
beiden ganzzahligen Varianten weichen in der Differenz um hoechstens
**0,276 (abdeckend) bzw. 0,284 (innen)** ab (Skriptausgabe) – die
Rundung kann das Ergebnis nicht um ~25 Luma verschieben.

## 2. Zuordnung Dump <-> Log-Frame und Cel 67/57

`frames.txt` meldet Dump `d` als `frame=d+1, arm=0`. Der Inhalt gehoert
zur Log-Zeile `F=d`: Die DRAW-Zeile wird vor dem Frame-Inkrement
geschrieben (`gfx.cpp:4478`, Prefix aus `_hdFrameCount` in
`gfx.cpp:6122`), dann `_hdFrameCount++` (`gfx.cpp:5627`), erst danach
wird der Dump geschrieben (`gfx.cpp:5829`, `gfx.cpp:5897`) – wie in
BEFUND_51f fuer denselben Treiber gemessen. Gegenproben im Skript:
genau eine DRAW-Zeile (Actor 17, Kostuem 0063) je Log-Frame F=0…399;
die Cel-Folge im Log ist periodisch mit Periode 48 (F gegen F+48);
die Dump-Dateien sind **byte-identisch periodisch mit Periode 48**
(h: 152/152 Paare bei +48, r: 152/152; bei +24: h 0/176) – also
1 Dump = 1 Log-Frame, Schritt 1.

Aus den Dumps messbar sind nur die ersten 200 Log-Frames
(F=0…199; Dump-Cap `hdSeqNo<200`, `gfx.cpp:5829`). Darin kommen vor:

| Cel (Kostuem 0063) | Log-Zeile (erste, Wiederholungen identisch) | Dump-Indizes mit Paar |
|---|---|---|
| 67 | `F=5 ... cel=67 hd=(44,548) 8bit=(11,137) blit=2516x1288` | 5, 53, 101, 149, 197 (n=5) |
| 57 | `F=9 ... cel=57 hd=(32,520) 8bit=(8,130) blit=2528x1396` | 9, 57, 105, 153 (n=4) |
| 19 (Kontrolle) | `F=6 ... cel=19 hd=(568,1884) 8bit=(142,471) blit=40x32` | 6, 7, 8, 54, 55, 56, 102, 103, 104, 150, 151, 152, 198, 199 (n=14) |

Das Log enthaelt Cel 67/57 auch bei F≥200 (Wiederholungen im
48er-Zyklus); dafuer gibt es kein Dump-Paar, also wird dafuer hier
keine Luma-Zahl behauptet.

## 3. Ergebnis ueber alle 200 Paare (`fenster.csv`, nach Differenz aufsteigend sortiert)

| Kennzahl (Differenz HD − 8-Bit, gewichtet) | Wert |
|---|---:|
| Paare | 200 |
| min | −2,108 (Index 34, Cel 65) |
| max | −1,031 (Index 8, Cel 19) |
| Median | −2,021 |
| Paare mit \|Diff\| > 25 | **0** |

Cel 67/57 getrennt (Wiederholungen sind byte-identische Dateien und
liefern identische Zahlen):

| Cel | n | HD-Fenster | 8-Bit-Fenster | Differenz |
|---|---:|---:|---:|---:|
| 67 | 5 | 92,790 | 94,852 | **−2,062** |
| 57 | 4 | 93,218 | 95,244 | **−2,025** |
| 19 (Kontrolle) | 14 | 93,833–94,092 | 94,906–95,123 | −1,074 bis −1,031 |

Die Kontrolle zeigt die Baseline dieser Metrik: Selbst ohne grosses
Cel auf dem Fenster liegt die Differenz bei etwa −1,05. Der zeitliche
HD-Fenster-Sprung beim Cel-Wechsel ist jetzt +1,043 (Dump 5→6,
67→19) und −0,874 (Dump 8→9, 19→57) – ein ~1-Luma-Inhaltswechsel
statt des alten Fehlersprungs.

## 4. Vergleich mit 51h und 51o – kein Widerspruch

**51h** (BEFUND_51h, Abschnitt 2): Auf den deckenden Cel-Pixeln war
das alte HD-Cel um **+25,324 (Cel 67) / +24,744 (Cel 57)** heller als
das 8-Bit-Original; das alte HD-Fenster an der Sprungstelle hatte
119,329 / 120,881 Luma (Abschnitt 0b/3). Dieselbe Fenster-Methode wie
hier, auf die 51f-Dumps angewandt (Skript-Abschnitt
„Altvergleich“), gibt fuer die alten Fensterwerte Differenzen von
**+24,477 (Cel 67) / +25,638 (Cel 57)**, Kontrolle Cel 19 −1,074.
Das ist eine andere Pixelpopulation als 51h (ganzes Fenster inkl.
Hintergrund/Teilalpha statt nur deckende Cel-Pixel), aber dieselbe
Groessenordnung ~+25. Heute: −2,062 / −2,025. Die 8-Bit-Fensterwerte
sind an den Indizes 5/6/9 zwischen alt und heute identisch
(94,852 / 94,906 / 95,244), das Cel-19-HD-Fenster ebenfalls (93,833,
Diff −1,074 in beiden Laeufen): Animationsseite und Hintergrund sind
gleich, gefallen ist nur der HD-Cel-Anteil (HD-Fenster Cel 67
119,329→92,790, Cel 57 120,881→93,218).

**51o** (`issue51o/frames.csv`, grep oben): Produktions-PNGs heute,
Cel 67: 112,057 gegen 8-Bit 110,414, Delta **+1,643** (eigenes Alpha;
SD-Maske −0,710); Cel 57: 111,201 gegen 109,316, Delta **+1,885**
(SD-Maske −0,616); insgesamt **0/84 auffaellig** (Schwelle +10).

Die beiden heutigen Messungen widersprechen sich **nicht**: Beide
liegen im einstelligen Bereich, ~25/50 Luma unter den alten
Fehlerwerten. Die kleinen Vorzeichen-/Betragsunterschiede
(51o eigenes Alpha +1,6/+1,9 auf deckenden Asset-Pixeln gegen hier
−2,1/−2,0 im Komposit-Fenster) sind Metrik-Effekte: verschiedene
Pixelpopulationen (nur Alpha==255 im Asset gegen ganzes Fenster mit
Hintergrund, Teilalpha und 2x2-Dump-Mittel) plus die oben gemessene
Baseline von −1,07…−1,03 schon bei Cel 19. Eine Zerlegung der
heutigen Fensterwerte in deckend/transparent wie in 51h wurde in
diesem Lauf nicht gemacht; fuer die Asset-Ebene bleibt 51o die
Messung, fuer das gerendete Fenster diese hier.

## 5. Grenzen

- Nur F=0…199 haben Dump-Paare; F≥200 ist aus den Dumps nicht
  messbar (Abschnitt 2). Keine Extrapolation.
- Diese Messung ist die Fenster-Metrik des Auftrags; sie zerlegt
  nicht in Cel-Alpha-Klassen (das war 51h am alten Pack).
- Die Sensitivitaet gegen die y-Rundung im 8-Bit-Rechteck ist mit
  ≤0,284 Luma gemessen und aendert die Aussage nicht.
- Ergebnis ist der Befund, kein Fix: kein Code, kein Asset, kein
  Pack wurde in diesem Lauf geaendert.

Neue Dateien: `reports/konform/issue51p/measure_fenster.py`,
`reports/konform/issue51p/fenster.csv` (200 Zeilen, nach `differenz`
aufsteigend sortiert; Spalten u. a. `luma_hd`, `luma_r_gewicht`,
`differenz`, `cel_0063`) und dieser Befund. Die 200 Dump-Paare in
`issue51p/dumps/` bleiben unveraendert und untracked.
