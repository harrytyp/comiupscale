# Befund: gruener Rand am Rohr und an der Schatztuer, Schluessel vor dem Upscale

Lane `/opt/data/worktrees/comi-c`, Branch `test/ramrod-clean`, Basis `3d1f8657`.
Nur `0009_ramrod-object_0000.png` und `0009_cannon-treasure-door_0000.png`.
Produktionspack `hd/` wurde nur gelesen. Ergebnis:
`hd_test_ramrod2/objects/`.

## 1. Schluesselmaske auf dem 1x-Cel

Schluessel je Datei aus der haeufigsten Farbe der transparenten Randpunkte, beide
`(107, 199, 27)`. Maske: euklidischer RGB-Abstand `<= 20` zur Schluesselfarbe.

| Datei | Maske | exakt Schluessel | kleinster Abstand ausserhalb |
|---|---:|---:|---:|
| `0009_ramrod-object_0000.png` | 1699 | 1699 | 76,5 |
| `0009_cannon-treasure-door_0000.png` | 5193 | 5193 | 88,5 |

Die 1x-Cels enthalten also nur die exakte Schluesselfarbe, keine Mischfarbe
innerhalb 20. Die Mischfarben entstehen erst im 4x-Upscaler, deshalb wird die
Maske jetzt vor dem Skalieren gefuellt (`reports/konform/ramrod-clean/rebuild.py`).

## 2. Fuellung: Telea gegen Nachbarfuellung

Beide Fuellungen wurden auf dem 1x-Cel gerechnet und mit demselben Ablauf
skaliert. Telea (`cv2.inpaint`, `INPAINT_TELEA`, Maske 20) und Nachbarfuellung
(`setup_wizard/alpha_bleed.py:25`).

| Fuellung | Rohr, gruene Pixel sichtbar | Rohr, gruener 3-px-Ring | Tuer, gruener 3-px-Ring |
|---|---:|---:|---:|
| Telea | 1100 | 1 | 0 |
| Nachbarfuellung | 1089 | 0 | 0 |

Beispiel im 4x-Rohr: Telea liefert an `(238, 119)` die Farbe
`(183, 204, 109, 255)`, die Nachbarfuellung `(183, 203, 108, 255)`. Nur der
Telea-Wert faellt unter die Messregel `G > R + 20` und `G > B + 40`, deshalb der
eine Ringpunkt mehr. Der vorhandene Code beschreibt denselben Effekt fuer
duenne Maskenraender: `cv2.inpaint` mittelt die Nachbarschaft und erzeugt einen
fremden hellen Saum, die Nachbarfuellung ist dort richtig
(`scripts/upscale_esrgan.py:189-195`). Deshalb ist das Ergebnis mit
Nachbarfuellung gebaut.

## 3. Bleeding und Upscale

Danach Bleeding unter Alpha 0 wie in `setup_wizard/alpha_bleed.py`, dann
4x-Upscale mit `RealESRGAN_x4plus_anime_6B`. Alpha-Basis ist das ausgelieferte
4x-Alpha, auf 1x heruntergerechnet; Alpha bleibt bei der Fuellung unveraendert.
Lauf: 2 Dateien, 6867 gefuellte Punkte, 422 Alpha-Punkte verschieden
(`alpha_bleed.upscale_objects`, `setup_wizard/alpha_bleed.py:108`).

## 4. Zahlen vorher und nachher

Textur, sichtbar heisst Alpha > 0, Ring ist der sichtbare 3-px-Ring um die harte
Alphakante. Schluesselpixel sind RGB-Abstand `<= 20`.

| Objekt | Schluessel gesamt vorher | nachher | Schluessel sichtbar vorher | nachher | gruen sichtbar vorher | nachher | gruen im Ring vorher | nachher |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Rohr | 26442 | 0 | 0 | 0 | 1848 | 1089 | 662 | 0 |
| Schatztuer | 81852 | 0 | 0 | 0 | 703 | 0 | 703 | 0 |

Spielbild Raum 9, Frame 0, Kamera 0,0, 1280x960, Objektflaeche und 3-px-Ring
aus dem projizierten Objekt-Alpha:

| Objekt | gruen sichtbar vorher | nachher | gruen im Ring vorher | nachher | Schluessel im Ring vorher | nachher |
|---|---:|---:|---:|---:|---:|---:|
| Rohr | 413 | 257 | 138 | 0 | 0 | 0 |
| Schatztuer | 148 | 0 | 148 | 0 | 4 | 0 |

Ziel erreicht: Randring in der Textur 0 statt unter 20, im Spielbild 0 statt
unter 10. Kein Nachfilter noetig, weil im Ring weder Schluesselfarbe noch
gruene Pixel bleiben. Die 1089 sichtbaren gruenen Rohr-Pixel liegen nicht im
Ring; sie sind Objektfarbe und haben Abstand groesser 20 zur Schluesselfarbe.

## 5. Pfade

- Texturen: `hd_test_ramrod2/objects/0009_ramrod-object_0000.png` (sha256
  `22c4a606b8fdd1e084e65b934ad6d75edb12999404c55c7eaf5c8a96001c5ad8`),
  `hd_test_ramrod2/objects/0009_cannon-treasure-door_0000.png` (sha256
  `7ef069feee2ff882e957ee9dc5d9b871d799ec19b33b0805369da9722a7ecbc1`)
- Messung: `reports/konform/ramrod-clean/measure.py`, Rohwerte
  `reports/konform/ramrod-clean/messung.json`
- Fuellung: `reports/konform/ramrod-clean/rebuild.py`
- Seite: `reports/konform/ramrod-clean/index.html`
- Laeufe: `reports/konform/ramrod-clean/delivered.log`,
  `reports/konform/ramrod-clean/test.log`
