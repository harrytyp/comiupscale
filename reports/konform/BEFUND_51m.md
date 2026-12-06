# BEFUND 51m – Messlauf Kostuem 0063, alle 84 Frames

**Status:** Messstand im Lane-Verzeichnis, ohne Engine-Start, ohne Build, ohne
Schreibzugriff auf `hd/`. Die SD-Cels wurden neu aus dem Spiel extrahiert; die
Extraktion ist byte-identisch mit der frueheren Roh-Extraktion (`costume_raw25`).
Ergebnis: `reports/konform/issue51m/frames.csv` (84 Zeilen). Skripte:
`extract_0063.py`, `measure_frames.py`; Rohdaten: `sd/` (84 PNG, 1,6 MB).
Reproduzieren:

```
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue51m/extract_0063.py
python3 reports/konform/issue51m/measure_frames.py
```

## 0. Antwort in einem Satz

**82 der 84 Frames sind heute zu hell** (Differenz Produktion minus SD auf der
echten SD-Deckflaeche > +20 Luma); die Differenz reicht von **−4,81** bis
**+151,10 Luma**, Median **+41,74**. Nur Cel 8 (−4,81) und Cel 29 (+9,66) sind
unauffaellig. Auf allen grossen Nebel-Cels liegt die Aufhellung bei **+36,9 bis
+60,4 Luma**, und 21–37 % der SD-Deckflaeche sind in der Produktion nahezu weiss
(minRGB > 200).

## 1. Extraktion (Schritt 1)

`extract_0063.py` nutzt die unveraenderten Decoder und Alpha-Regeln aus
`scripts/extract_costumes_fixed.py`, laeuft aber gezielt nur durch
`LFLF_0013/AKOS_0063`. Laufzeit 3,4 s, 84 Frames geschrieben. Damit wurde die
volle 25.000-Frame-Extraktion vermieden (siehe Auftrag: gezielte Extraktion ist
zulaessig und hier dokumentiert).

Kontrolle gegen den frueheren Stand
`/opt/data/cache/scratch/opencode/costume_raw25/`: alle 84 Dateien sind
byte-identisch (`cmp`, 84/84 gleich). Die frische Extraktion ist damit derselbe
8-Bit-Stand wie in BEFUND_51i, nur reproduzierbar aus `game/COMI.LA0`.

## 2. Messvorschrift (Schritt 2)

Fuer jeden Frame `<cel>`:

- SD: `reports/konform/issue51m/sd/LFLF_0013_AKOS_0063_aframe_<cel>.png`
- Produktion: `hd/costumes/LFLF_0013_AKOS_0063_aframe_<cel>.png` (nur gelesen)
- **Messflaeche:** SD-Alpha == 255 (echte SD-Deckflaeche), per NEAREST auf die
  4x-Produktionsgroesse gebracht.
- `sd_luma` = Mittel von `0.299R+0.587G+0.114B` auf der SD-Deckflaeche (nativ).
- `prod_luma` = dasselbe Mittel auf derselben Flaeche in der Produktionsdatei.
- `delta` = `prod_luma - sd_luma`.
- `weiss_px` = Zahl der Produktionspixel in der Flaeche mit `min(R,G,B) > 200`.
- `kanten_px` = Randpixel der Flaeche (mind. ein 4-Nachbar ausserhalb), auf
  Produktionsaufloesung.

Wichtig fuer die Lesart: Die Produktionsdatei hat neben deckenden Pixeln
(Alpha 255) eine teildeckende Kontur (Alpha 1..254). Diese Kontur liegt
ueberwiegend **innerhalb** der SD-Deckflaeche und traegt das weisse RGB als
Saum. Deshalb ist `prod_luma` auf der SD-Flaeche groesser als der sichtbare
deckende Cel-Inhalt; beide Werte werden unten fuer Cel 67/57 getrennt genannt.

`frames_summary.json` enthaelt zusaetzlich je Frame SD-/Produktions-Deckflaeche,
Framegroessen und die Randpixel-Statistik.

## 3. Verteilung (Schritt 3)

Alle 84 Frames:

| Kennzahl | Wert |
|---|---:|
| min delta | **−4,81** (Cel 8) |
| Median delta | **+41,74** (Verteilungsmedian; naechster Frame Cel 44: +41,80) |
| max delta | **+151,10** (Cel 6) |
| Mittel delta | +45,30 |
| Frames > +20 Luma | **82 / 84** |
| Frames > +10 Luma | 82 / 84 |
| Frames < −5 Luma | 0 / 84 |
| Frames mit weissen Pixeln | 82 / 84 |
| weisse Pixel gesamt | 2.074.179 |

Nur zwei Frames bleiben unter +20: **Cel 8** (SD 58,55 / Produktion 53,74;
−4,81, 0 weisse Pixel) und **Cel 29** (35,34 / 45,00; +9,66, 0 weisse Pixel).

### Die drei schlimmsten Frames (gesamte Verteilung)

| Rang | Cel | sd_luma | prod_luma | delta | weiss_px | kanten_px | SD-deckend |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | **6** | 41,58 | 192,68 | **+151,10** | 87 | 146 | 14 |
| 2 | **12** | 135,54 | 232,58 | **+97,04** | 72 | 47 | 6 |
| 3 | **34** | 135,54 | 229,38 | **+93,84** | 138 | 99 | 12 |

Diese drei sind winzige Cels (11x6, 13x8, 21x8; nur 6–14 SD-deckende Pixel).
Bei so wenigen Pixeln verschiebt ein einzelner fast weisser Produktionspixel den
Mittelwert stark. Fuer die Nebel-/Randfrage sind die grossen Cels aussagekraeftiger:

### Grosse Cels (SD-Deckflaeche >= 3.000 px, n = 48)

| Kennzahl | Wert |
|---|---:|
| min delta | +36,89 (Cel 37) |
| Median delta | +45,54 |
| max delta | +60,41 (Cel 83) |
| Frames > +20 Luma | 48 / 48 |
| weisse Pixel je Frame | 21–37 % der Messflaeche |

Schlimmste grosse Cels: **Cel 83** (+60,41; 55.331 weisse px), **Cel 82**
(+58,40; 53.534), **Cel 63** (+58,39; 54.748). Beste grosse Cels: Cel 37
(+36,89), Cel 36 (+36,94), Cel 38 (+37,00).

## 4. Vergleich mit der 8-Bit-Referenz

Die frische SD-Extraktion ist die 8-Bit-Wahrheit. Fuer Cel 67/57 liegt aus
BEFUND_51h zusaetzlich eine pixelgenaue 8-Bit-Referenz vor (113,42 / 112,52):

| Cel | SD-Extraktion | 8-Bit-Ref 51h | SD − 8Bit | Prod (SD-Flaeche) | Prod − 8Bit | Prod (eigenes Alpha 255) | Prod-eigen − 8Bit |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 67 | 110,41 | 113,42 | −3,01 | 160,27 | **+46,85** | 138,46 | **+25,04** |
| 57 | 109,32 | 112,52 | −3,21 | 158,35 | **+45,83** | 136,47 | **+23,95** |

Der Produktionswert auf dem **eigenen** Alpha (138,46 / 136,47) reproduziert den
Produktionswert aus BEFUND_51i; die Aufhellung gegen die 8-Bit-Referenz
(+25,04 / +23,95) entspricht der in BEFUND_51h genannten +25,3 / +24,7 Luma. Der hoehere Wert
auf der SD-Flaeche (160,27 / 158,35) kommt von der teildeckenden weissen
Kontur, die in der SD-Flaeche liegt, aber nicht zum deckenden Cel-Inhalt zaehlt.
Genau diese Kontur ist der weisse Saum; `weiss_px` erfasst sie mit
(67: 49.248 weisse px = 30,3 % der Messflaeche; 57: 46.156 = 26,9 %).

Der maskenbewusste Kandidat aus BEFUND_51i liegt auf dem Produktions-Alpha bei
112,06 (67) / 111,20 (57), also **−1,36 / −1,32 Luma gegen die 8-Bit-Referenz**
und −26,40 / −25,27 gegen die Produktion.

## 5. Stichprobe (Schritt 4)

Drei Frames nach der Verteilung aus Abschnitt 3: **Cel 8** (bester, −4,81),
**Cel 44** (Median, +41,80; Cel 0 waere gleich weit vom Median, hat aber nur
55 SD-deckende Pixel, deshalb die grosse Cel 44) und **Cel 6** (schlechtester,
+151,10). Die Stichprobe folgt damit strikt der Gesamtverteilung; mit Cel 44 ist
ein grosser Nebel-Frame enthalten, die bekannten grossen Cels 67/57 sind in
BEFUND_51i belegt. Upscale exakt wie in BEFUND_51i:

```
COMI_MODELS_DIR=/opt/data/local/comi-hd-repo/models COMI_UPSCALE_DEVICE=cpu \
OMP_NUM_THREADS=2 nice -n 10 /opt/data/local/comi-hd-repo/.venv-upscale/bin/python \
  scripts/upscale_esrgan.py --input reports/konform/issue51m/sd/<sd.png> \
  --output reports/konform/issue51m/work/up<cel>.png \
  --manifest reports/konform/issue51m/work/manifest<cel>.json
```

Modell `RealESRGAN_x4plus_anime_6B` (CPU), Herkunft/Hash in den Manifesten.
Der Kandidat uebernimmt RGB aus dem maskenbewussten Lauf und Alpha aus der
Produktion (`build_sample.py`). `kandidat_luma` ist auf derselben SD-Flaeche
gemessen wie `prod_luma`; zusaetzlich steht der Wert auf dem Produktions-Alpha.

| Cel | Rolle | sd_luma | prod_luma (SD-Flaeche) | Kandidat (SD-Flaeche) | Kand − Prod | Kand − SD | Prod (eigenes Alpha) | Kandidat (eigenes Alpha) |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 8 | bester | 58,55 | 53,74 | **48,80** | −4,94 | −9,75 | 53,74 | 48,80 |
| 44 | mittlerer | 108,73 | 150,53 | **107,93** | **−42,60** | −0,80 | 130,60 | 110,84 |
| 6 | schlechtester | 41,58 | 192,68 | **40,44** | **−152,25** | −1,14 | 176,09 | 40,46 |

**Ergebnis:** Der maskenbewusste Export schliesst die Differenz. Beim mittleren
Frame sinkt die Aufhellung von +41,80 auf −0,80 Luma gegen die SD-Wahrheit, beim
schlechtesten von +151,10 auf −1,14. Beim bereits unauffaelligen Cel 8 bleibt es
bei −4,94 gegen die Produktion (Kandidat 9,75 unter SD); dieser Frame hat nur
8 SD-Pixel, alle deckend, also keine Maske zum Auffuellen – der reine
Upscale-Pfad ohne Maskenfarbe. Fuer Cel 44/6 liegt der Kandidat auf der
SD-Flaeche innerhalb von 0,8–1,1 Luma am 8-Bit-Stand.

`frames.csv` traegt fuer diese drei Zeilen die Spalten `kandidat_luma`,
`kandidat_minus_prod` und `kandidat_minus_sd` nach; die uebrigen Zeilen bleiben
leer. `kandidat_minus_sd` ist die Abweichung zur 8-Bit-Referenz (frische
SD-Extraktion); fuer 67/57 steht die separate 8-Bit-Referenz in Abschnitt 4. Kandidaten: `kandidat/LFLF_0013_AKOS_0063_aframe_{8,44,6}.png`.

## 6. Grenzen

- Kein Engine-Start: die 8-Bit-Referenz stammt aus BEFUND_51h, nicht aus einem
  neuen Dump. Fuer alle uebrigen Frames dient die frische SD-Extraktion als
  8-Bit-Wahrheit.
- `kanten_px` ist die Randlinie der SD-Flaeche auf Produktionsaufloesung, keine
  Sobel-Kante; sie ist ein Mass fuer die Silhouettenlaenge, nicht fuer die
  Weissintensitaet.
- Die winzigen Cels 6/12/34 dominieren die Gesamt-Extremwerte wegen ihrer
  geringen Pixelzahl. Die grosse-Cels-Auswertung ist fuer die Nebelfrage
  belastbarer.
