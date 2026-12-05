# BEFUND 51b – Kandidat B: deckende Pixel bitgleich, nur transparente RGB gesaeubert

**Ziel:** Zweiter Kandidat fuer Kostuem `0013_AKOS_0063` (Nebel Raum 13, Actor 17):
Alpha 1:1, deckende Pixel (Alpha 255) RGB exakt aus der Produktion, nur Alpha < 255
auf RGB 0 setzen. Danach Engine-Lauf gegen Produktion und Kandidat A (0063) messen.

## 1. Rezept

`reports/konform/issue51/kandidatenpack_b/build_kandidat_b.py` (deterministisch, PIL/numpy):

- Quelle `hd/costumes/LFLF_0013_AKOS_0063_aframe_*.png` (84 Frames).
- Alpha-Kanal unveraendert uebernehmen.
- `alpha == 255`: RGB exakt aus der Quelle.
- `alpha < 255`: RGB = 0/0/0.
- Ziel `reports/konform/issue51/kandidatenpack_b/costumes/`.

```
cd /opt/data/worktrees/comi-c
python3 reports/konform/issue51/kandidatenpack_b/build_kandidat_b.py
```

Das Skript liest jede geschriebene Datei zurueck und bricht ab, wenn Alpha oder
deckende RGB nicht bitgleich sind. Ergebnis: `kandidatenpack_b/asset_check.json`.

## 2. Asset-Nachweis (alle 84 Frames)

| Pruefung | Ergebnis |
|---|---:|
| Frames | 84 |
| Alpha-Kanal bitgleich (SHA-256 je Frame) | 84 / 84 |
| Deckende Pixel RGB bitgleich (SHA-256 je Frame) | 84 / 84 |
| Nicht-deckende Pixel RGB = 0 | 84 / 84 |
| Alpha 0 / 255 / dazwischen (Mittel ueber 84) | 79,67 % / 5,40 % / 14,92 % |
| Alpha > 0 (Mittel ueber 84) | 20,33 % |

Schluessel-Frame 2 (identisch zu BEFUND_51 §3):

| Kennzahl Frame 2 | Produktion | Kandidat A | Kandidat B |
|---|---:|---:|---:|
| Alpha 0 / 255 / dazwischen | 91,86 % / 1,84 % / 6,30 % | gleich | gleich |
| Alpha > 0 | 8,14 % | 8,14 % | 8,14 % |
| Deckende Pixel Mittel RGB | 109,03 / 147,94 / 146,47 | 126,02 / 157,95 / 157,20 | **109,03 / 147,94 / 146,47** |
| Transparente Pixel "weiss" | 99,99 % | 0,00 % | **0,00 %** |

Aggregat ueber alle 84 Frames (Mittel der frameweisen deckenden RGB-Mittel):

| Kennzahl (84 Frames) | Produktion | Kandidat A | Kandidat B |
|---|---:|---:|---:|
| Deckende Pixel Mittel RGB | 100,76 / 140,85 / 154,04 | 113,67 / 149,22 / 161,62 | **100,76 / 140,85 / 154,04** |

Kandidat B veraendert also **kein** deckendes Pixel; anders als A (das deckende
Pixel um ca. +13/+9/+8 aufhellte) bleibt die Nebelfarbe erhalten. Die Alpha-Werte
und der Anteil Alpha>0 / dazwischen sind wie in BEFUND_51.

## 3. Engine-Lauf und Messung

_(wird nach dem Lauf ergaenzt)_
