# Gegenpruefung Kandidatenpack 44 (Orchestrator)

Geprueft am 2026-12-04 gegen `hd_candidate44/` und `hd/`. Eigene Skripte, nicht
`measure.py` wiederverwendet, damit die Zahlen unabhaengig sind.

## Nachgerechnet

| Behauptung | Nachgerechnet | Ergebnis |
|---|---|---|
| Ring exakt Schluesselfarbe, 1216 Dateien | 1 vorher, 0 nachher | deckungsgleich |
| Ring Abstand <= 20, Objekte | 45428 -> 161 | deckungsgleich, Dateiliste identisch (132 in 0022_clring-a-guybrush-caber) |
| Ring Abstand <= 20, Ebenen | 200 -> 0 | deckungsgleich |
| Farbabstand deckender Pixel, Objekte | Mittel 3,6374, Max 95,96, 70 Dateien > 15 | deckungsgleich |
| Farbabstand deckender Pixel, Ebenen | Mittel 0,0244 (Bericht 0,0236), Max 4,2299 (Bericht 4,0662) | Abweichung aus der Rasterstichprobe jedes 2. Pixels |
| Alpha-Abweichung Objekte | 176120 Pixel in 956 Dateien | deckungsgleich |
| Ebenen neu gebaut | 2 Dateien mit Farbaenderung, Alpha nur in 0013_plndrboat (991 Pixel) | deckungsgleich |
| Release-ZIP | 184276640 Bytes, 1216 Eintraege (982 + 234), SHA-256 681532af... | deckungsgleich |

## Zusaetzlich gemessen

- Richtung der Alpha-Aenderung: 70556 deckende Pixel werden transparent, 105564
  werden deckend, ueber 945 Dateien. Kein Muster, das auf Loecher hindeutet, aber
  die Randkante ist nach dem Neuaufbau nicht pixelgleich.
- Die 70 Dateien ueber Farbabstand 15 tragen die Aenderung fast vollstaendig: die
  fuenf groessten (Hotel-Saeule, zwei Saerge, Bett, Gummibaum) haben zusammen
  1,59 Mio. geaenderte deckende Pixel, davon 85 bis 99 Prozent vorher
  Schluesselgruen. Vorher/Nachher-Crops: `vergleich_<datei>.png` in diesem Ordner.
- Spielprobe Raum 60 mit getauschtem `hd/objects` (sonst identisches Verzeichnis,
  gleicher Frame-Takt): 182 von 200 Aufnahmen pixelgleich, die uebrigen 18
  unterscheiden sich in hoechstens 2312 Pixeln, zusammen 11815. Das 8-Bit-Bild ist
  in beiden Laeufen identisch. Die Aenderung ist in diesem Raum nicht sichtbar.
- Sichtpaar: `reports/sicht/43/` (8bit.png gegen Kandidaten-Komposit, Korrelation
  0,886; `hd_shipped.png` ist derselbe Frame mit dem ausgelieferten Pack).

## Merge

`feature/keyfill-pipeline` kollidierte in `setup_wizard/pipeline.py` mit #45
(Kaggle-Backend). Aufgeloest: Backend-Weiche bleibt, `keyfill` und `key_distance`
gehen durch `upscale_backend.upscale_dir` an den lokalen Worker; der Kaggle-Kernel
kennt kein Keyfill, die Pipeline warnt davor. Probe mit den zwei Raum-9-Cels durch
den neuen Pfad: 6867 gefuellte Punkte, 422 Alpha-Pixel, beide SHA-256 wie im
Befund. Merge `5ef6ea71`, gebaut mit `make -j1` (rc=0, kein Relink, kein C++
geaendert), gepusht.

## Offen

Kandidatenpack nicht in `hd/` uebernommen. Entscheidung bei Kolja: die 70 Dateien
ueber Farbabstand 15 vor der Veroeffentlichung ansehen oder den Vorlauf auf die
Randnaehe begrenzen.
