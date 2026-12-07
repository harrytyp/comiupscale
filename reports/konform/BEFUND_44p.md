# BEFUND 44p – Pirat Kostuem 0089, Cel 2 als echtes HD-Artwork

**Ergebnis in einem Satz:** Die 8-Bit-Quelle ist der AKOS-Cel 2 aus Raum 16
(`LFLF_0016`, Kostuem `0089`, 101x120); der Kandidat ist RGB-seitig mit
**RealESRGAN_x4plus_anime_6B** auf 404x480 hochskaliert, sein Alpha ist
**bitgleich** zur 8-Bit-Maske (nur 0/255, 4x NEAREST). Das Produktionspack
`hd/` wurde nicht angefasst.

## 1. Quelle

**Weg:** nutcracker-AKOS-Parser (`tools/nutcracker/sputm/costume/akos.py`) auf
`run/game/COMI.LA0`, nicht der Virtual-Screen-Dump. Der Parser liefert den Cel
indexgenau mit Raum-Palette, ohne das Spiel zu starten.

Erkannt an vier Merkmalen:

| Merkmal | Wert |
|---|---|
| Raum / Kostuem | `LECF_0001/LFLF_0016` / `AKOS_0089` |
| Cel | AKOF-Eintrag 2 (AFrame 2) |
| Groesse vor x4 | **101x120** (= 404/4 x 480/4) |
| Codec / Palette | Codec 1, Raum-APAL (nur ein APAL in `PALS`) |

Der Cel hat 12120 Pixel, davon **7642 deckend** und **4478** Palettenindex 0.
Der Maskentest gegen die Produktionsdatei: Index-0-Maske gegen
`Produktion Alpha >= 128`, auf 101x120 heruntergerechnet, ergibt
**IoU 0.9923** (Pixel-Uebereinstimmung 99.51 %). Damit ist die Quelle eindeutig
Cel 2 von Kostuem 0089 und nicht ein anderer Rahmen.

Quelldatei fuer den Upscale:
`reports/konform/issue44p/work/LFLF_0016_AKOS_0089_aframe_2.png` (101x120 RGBA,
RGB aus der Raum-Palette, Alpha 0/255 aus Index 0). Erzeugt mit
`reports/konform/issue44p/make_candidate.py`.

## 2. Kandidat

| Punkt | Wert |
|---|---|
| Datei | `reports/konform/issue44p/candidate/LFLF_0016_AKOS_0089_aframe_2.png` |
| Modell | `RealESRGAN_x4plus_anime_6B` (6 Bloecke) |
| Gewichte | `/opt/data/local/comi-hd-repo/models/RealESRGAN_x4plus_anime_6B.pth` |
| Aufruf | `scripts/upscale_esrgan.py --input ... --output ...` |
| Groesse | 404x480 (x4), 119348 Byte |
| Alpha | 0/255, 4x NEAREST aus der Quellmaske; keine Kantenglaettung |
| RGB | nur RGB durch das Netz; Maskenfarbe vorher aus der Nachbarschaft gefuellt |

Herkunft/Modell-Hash stehen zusaetzlich in
`reports/konform/issue44p/candidate/upscale_manifest.json`.

## 3. Zahlen

| Messung | Wert |
|---|---|
| Alpha bitgleich zur 8-Bit-Quelle | **ja** (Kandidaten-Alpha == 4x-NEAREST-Quellalpha, exakt) |
| Alphawerte im Kandidaten | nur `0` und `255` |
| Deckende Pixel vorher (Produktion) | **117556** (`alpha == 255`) |
| Deckende Pixel nachher (Kandidat) | **122272** (= 7642 x 16, `alpha == 255`) |
| Mittlere RGB-Differenz Kandidat vs. Produktion, deckende Pixel beider | **1.83** |
| Mittlere RGB-Differenz Kandidat vs. 4x-NEAREST-Quelle, deckende Pixel | **7.58** |
| Mittlere RGB-Differenz Produktion vs. 4x-NEAREST-Quelle, deckende Pixel | **8.35** |
| Blockuniformitaet Kandidat (4x4-Blöcke, RGBA) | **6456 / 12120 uniform = 53.27 %** |
| Blockuniformitaet Produktion (4x4-Blöcke, RGBA) | **5112 / 12120 uniform = 42.18 %** |

Zur Einordnung: Eine reine 4x-NEAREST-Datei haette **12120 / 12120** uniforme
Bloecke. Der Kandidat hat 5664 nicht-uniforme Bloecke (46.73 %), ist also keine
NEAREST-Kopie; flaechige Innenbereiche bleiben erwartungsgemaess erhalten.
Die Produktionsdatei hat 7008 nicht-uniforme Bloecke (57.82 %), passend zur
frueheren Zaehlung aus BEFUND 44.

## 4. Vergleichsbild

`reports/konform/issue44p/vergleich.png`: zwei Zeilen, jeweils **2x NEAREST**
auf HD-Koordinaten.

- Kopf: HD `y=0..280` (Quelle `y=0..70`)
- Bart: HD `y=220..480` (Quelle `y=55..120`)

Links jeweils **Vorher: Produktion** (404x480), rechts **Nachher: Kandidat
RealESRGAN anime_6B** (404x480), auf Schachbrett fuer die Transparenz.
Erzeugt mit `reports/konform/issue44p/measure_44p.py`.

## 5. Reproduktion

```
cd /opt/data/worktrees/comi-b
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue44p/make_candidate.py
COMI_MODELS_DIR=/opt/data/local/comi-hd-repo/models \
COMI_UPSCALE_MODEL=RealESRGAN_x4plus_anime_6B \
  /opt/data/local/comi-hd-repo/venv/bin/python scripts/upscale_esrgan.py \
  --input reports/konform/issue44p/work/LFLF_0016_AKOS_0089_aframe_2.png \
  --output reports/konform/issue44p/candidate/
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue44p/measure_44p.py
```

## 6. Grenze

- Ein In-Game-A/B des Kandidaten ist in diesem Lauf nicht gemessen. Die Aussage
  gilt fuer die Textur-Ebene: Quelle, Alpha-Maske, RGB-Upscale und
  Blockuniformitaet. Der Kandidat liegt nur unter `candidate/`, nicht im
  Produktionspack.
- Die Palette stammt aus dem einzigen Raum-APAL von `LFLF_0016`. Die
  Produktionsdatei weicht davon im Mittel um 8.35 RGB-Stufen ab; der Kandidat
  folgt bewusst der 8-Bit-Quelle.
- Alpha ist gegen die aus dem Cel abgeleitete Maske bitgleich, nicht gegen die
  163 Zwischenwerte der alten Produktionsdatei. Genau diese weiche Alpha-Kante
  sollte ersetzt werden.
