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

Grundlage: zwei bereits gelaufene Raum-13-Dumps derselben Lane mit identischer
Kostuemfolge (`HD_DUMP_SEQ=1`, je 134 `h*.ppm` + 134 `r*.ppm`). Vorher-Baum
`.variants/dumps_vorher` (Produktion), Nachher-Baum `.variants/dumps_nachher_b`
(Symlink-Farm, in der nur die 84 Dateien `LFLF_0013_AKOS_0063_aframe_*.png`
Kandidat B sind). `frames.txt` und `cam.txt` sind in beiden Laeufen zeilengleich
(134/134, selbst verglichen), der Unterschied kommt also aus dem Asset-RGB.

`python3 reports/konform/issue51/kandidatenpack_b/measure_engine_b.py`
-> `messung_engine_b.json`.

| Flaeche | Luma-Mittel V -> N | Luma-Std V -> N | mittlerer Framesprung V -> N | weiss V -> N | diff>25 |
|---|---:|---:|---:|---:|---:|
| Nebel (608,455)-(736,591) | 117,4 -> 73,1 | 6,71 -> 5,76 | 4,77 -> 4,16 | 2,75 % -> 0,87 % | 59,18 % |
| Schiffe rechts (992,336)-(1184,440) | 90,1 -> 89,1 | 0,29 -> 0,88 | 0,24 -> **1,08** | 0,018 % -> 0,005 % | 2,23 % |
| Unten links (384,616)-(608,896) | 79,1 -> 78,1 | 0,31 -> 0,32 | 0,11 -> 0,21 | 0,074 % -> 0,045 % | 1,40 % |
| Ganzbild | - | - | - | - | 3,84 % (max. 4,77 %, h00003) |

**Urteil (ehrlich):** Kandidat B ist **kein Fix**. Er laesst zwar jedes deckende
Pixel unveraendert, macht aber den Nebel deutlich dunkler (Luma 117,4 -> 73,1,
weiss 2,75 -> 0,87 %), weil alle low-Alpha-Pixel jetzt RGB 0 tragen statt Weiss:
aus dem weissen Schleier wird ein dunkler Rand. Das Flickern im Nebelkern sinkt
leicht (4,77 -> 4,16), dafuer entstehen an den gesunkenen Schiffen rechts
periodische Spruenge von 2,6 Luma (Frames 66/82/130, vorher 0,24 mittlerer
Sprung), und unten links verdoppelt sich der mittlere Framesprung (0,11 -> 0,21).
Damit ist auch die letzte offene Variante "deckende Pixel unangetastet" gemessen:
die Farbkontamination ist nicht die Ursache des Flickerns. Kandidat A entfernt
das Weiss sauberer (weiss 0,00 %), hellt aber die deckenden Pixel auf; B dunkelt
ab und erzeugt neue Spruenge. Das Produktionspack `hd/` bleibt unveraendert.

Grenzen: ein Lauf, ein Raum, ein Spielstand; die Flaeche "Schiffe rechts" ist
eine Naeherung aus der Blob-Analyse des HD-Hintergrunds (siehe BEFUND_51 §8.1).
