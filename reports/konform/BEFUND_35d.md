# BEFUND 35d - Cursor-Asset aus der Pipeline, nicht aus dem Renderer

**Ergebnis:** Objekt 105 in Raum 3 ist ein BOMP-Objekt mit zwei Bildern zu je 80x56. Beide
Bilder enthalten dieselbe Cursorgrafik und dieselbe Magenta-Maske (Palettenindex 255,
(227,0,195)). Die Pipeline hat die Maske frueher als deckenden Bildinhalt geschrieben; der
installierte Stand ist nach dem Alpha-Fix in `d4084491` bereits sauber (0 Magenta-Pixel).
Zusaetzlich war die Extraktion noch defekt: `room_mask_index()` prueft die Palettenfarbe,
bevor `read_objects()` die Raum-Palette an das P-Bild haengt. Deshalb lieferte Raum 3 trotz
365 von 366 Stimmen fuer Index 255 ein `None`, und die Roh-PNGs bekamen kein tRNS. Der Fix
ist im Palettenzugriff der Extraktion, nicht im Renderer.

## 1. Objekt 105 direkt aus den Spieldaten

Quelle: `/opt/data/local/comi-hd-final/COMI.LA0`, `LECF/LFLF_0003/ROOM/OBIM_0105`.
Skript: `reports/konform/issue35d/extract_obj105.py`.

- IMHD: Name `system-cursor-icon`, Version 801, image_count 2, Position (0,0), Groesse 80x56.
- IMAG/WRAP/OFFS: Offsets `[16, 482]`, zwei BOMP-Chunks zu je 458 Byte.
- BOMP-Kopf je Frame: width 80, height 56. Es gibt hier keinen IM01-Pfad und keinen
  8-fachen Massstab; das Objekt wird im Spiel ueber `useBompCursor` mit IMHD 80/8 * 8 = 80
  und 56/8 * 8 = 56 gezeichnet.
- Frame 0 (Bildindex 1 im Spiel, Datei `_0000`): Indizes `{0: 101, 15: 72, 255: 4307}`.
- Frame 1 (Bildindex 2 im Spiel, Datei `_0001`): Indizes `{0: 101, 9: 72, 255: 4307}`.
- Palettenfarben Raum 3: 255 = (227,0,195) Magenta, 0 = (0,0,0) Schwarz,
  15 = (251,251,251) Weiss, 9 = (255,59,15) Rot.
- Die deckende Cursorgrafik liegt in beiden Frames bei x=27..42, y=16..34 (173 Pixel).
  Die 4307 Magenta-Pixel sind die Maske. Ein separates Gold-Muenzbild gibt es in Objekt 105
  nicht; das Motiv ist die Cursor-Grafik selbst.

Ausgabe: `reports/konform/issue35d/frames/0003_system-cursor-icon_000{0,1}_orig.png`
(80x56, tRNS=255) und dieselben Bilder als `_80x56.png`. Originalgroesse und 80x56 sind
hier identisch, weil BOMP bereits 80x56 liefert.

## 2. Vergleich: Maske, Motiv und bisher gespeichertes Bild

| Bild | Groesse | deckend | Magenta gesamt | Magenta deckend | Bbox deckend |
|---|---:|---:|---:|---:|---|
| altes Rohbild `.pipeline/reupscale/raw/0000_...png` | 80x56 | 4480 (100,00 %) | 4307 (96,14 %) | 4307 | (0,79,0,55) |
| neues Rohbild `frames/..._orig.png` | 80x56 | 173 (3,86 %) | 4307 (96,14 %) | 0 | (27,42,16,34) |
| alter Fehllauf `out_falsches_alpha_153910` | 320x224 | 70048 (97,72 %) | 67310 (93,90 %) | 67310 | (0,316,0,220) |
| neues 4x-Asset `upscaled/..._orig.png` | 320x224 | 2768 (3,86 %) | 0 (0,00 %) | 0 | (108,171,64,139) |
| installiertes `hd/objects/0003_..._0000.png` | 320x224 | 2768 (3,86 %) | 0 (0,00 %) | 0 | (108,171,64,139) |

Das alte Rohbild ist pixelgleich mit dem Motiv aus den Spieldaten, hat aber kein tRNS. Das
neue Rohbild hat dieselben Indizes und zusaetzlich `transparency=255`. Das neu erzeugte
4x-Asset ist **bytegleich** mit dem installierten HD-Asset:

```
a648d7346af87cbd2a9f3b8a362560749f4cf5ca10667e62350495f2e81c931f  0000
62302fdf3cdba16903b556f164cc7ec82dbe1c2244939e5c7e6d6e977dab6369  0001
```

Damit ist der in der Aufgabe genannte Zustand "Asset haelt die Magenta-Maske" der alte
Fehllauf `out_falsches_alpha_153910`, nicht der aktuelle Stand.

## 3. Ursache in der Pipeline, nicht im Renderer

1. Der Alpha-Schritt in `scripts/upscale_esrgan.py` setzte die Maske frueher mit
   `mask_binary * 255` deckend. Das ist in `d4084491` invertiert worden
   (`np.where(mask_binary > 0, 0, 255)`), deshalb ist der installierte Stand sauber.
2. Beim Nachvollziehen der Extraktion blieb ein echter Palettenfehler:
   `room_mask_index()` in `scripts/mask_detect.py` las `images[0].getpalette()`, aber die
   Bilder aus `read_objects()` tragen die Raum-Palette noch nicht. Fuer Raum 3 ergab die
   Randmehrheit 365 von 366 Stimmen fuer Index 255, die Farbpruefung verwarf den Treffer
   wegen der Ersatzpalette und lieferte `None`. `save_with_mask()` schrieb dadurch kein
   tRNS, das Rohbild enthielt die Maske als deckende Farbe. Das ist die Stelle, die aus
   der Maske Bildinhalt macht.

## 4. Fix in der Pipeline

- `scripts/mask_detect.py`: `room_mask_index(..., palette=None)` nimmt die Raum-Palette
  explizit entgegen und prueft die Maskenfarbe dagegen. Rueckwaertskompatibel, weil ohne
  Argument weiterhin die Bildpalette benutzt wird.
- `scripts/extract_all_raw.py`: uebergibt die bereits gelesene Raum-Palette
  (`palette=palette`). Damit bekommen alle Objektbilder des Raums, also auch jedes
  Cursorobjekt, ihr tRNS bereits in der Extraktion und nicht erst ueber die Farbrate im
  Upscaler. Kein Objektindex, kein Raum und kein Cursorname ist hartkodiert.

## 5. Beweis vorher/nachher

Bild: `reports/konform/issue35d/vorher_nachher.png` (links alter Fehllauf mit deckendem
Magenta, rechts das neu aus den Spieldaten erzeugte Asset auf Schachbrett).
Zahlen: `reports/konform/issue35d/messung35d.txt`.

- Vorher (Fehllauf): 67310 von 71680 Pixeln Magenta, davon 67310 deckend (93,90 %).
- Nachher (Pipeline): 0 von 71680 Pixeln Magenta; 2768 deckende Pixel (3,86 %).
- Rohbild vorher: 4307 deckende Magenta-Pixel (96,14 %), Rohbild nachher: 0 deckende
  Magenta-Pixel, 4307 transparente Magenta-Pixel aus dem tRNS.

## 6. Spielpruefung

Das neu erzeugte Asset ist bytegleich mit dem installierten Asset. Genau dieser Hash
`a648d734...` wurde bereits in `0d07ce02` (`sicht(#35): obj 105 draws the HD hand,
four-glyph strip gone, corr 0.943, MAD 1.7`) im Spiel geprueft. Es wurde in diesem Lauf
kein neuer ScummVM-Start gemacht, weil die Datei identisch ist und Lane C den Slot haelt.

Wichtig fuer die Abgrenzung: Die vier Symbole auf dem weissen Band sind **nicht** in diesem
HD-Asset. Der 80x56-Cursor-Dump `reports/konform/issue35/cursor_000001_d44230a2.bmp` hat
1098 deckende Pixel in bbox (0,79,0,13); Objekt 105 hat 173 deckende Pixel in bbox
(27,42,16,34). Die vier Zellen sind also eine separate SD-Cursor-Surface. Wenn sie trotz
dieses Assets noch erscheint, liegt die Ursache in der Cursor-Auswahl oder im Renderer,
nicht in der Texturpipeline. Dieser Auftrag erlaubt dort keine Aenderung.

## Nachrechnen

```
cd /opt/data/worktrees/comi-b
COMI_GAME=/opt/data/local/comi-hd-final \
  /opt/data/local/comi-hd-repo/.venv-upscale/bin/python reports/konform/issue35d/extract_obj105.py
COMI_MODELS_DIR=/opt/data/local/comi-hd-repo/models COMI_UPSCALE_DEVICE=cpu \
  /opt/data/local/comi-hd-repo/.venv-upscale/bin/python scripts/upscale_esrgan.py \
  --input reports/konform/issue35d/frames \
  --output reports/konform/issue35d/upscaled \
  --pattern '0003_system-cursor-icon_*_orig.png'
/opt/data/local/comi-hd-repo/.venv-upscale/bin/python reports/konform/issue35d/measure35d.py
sha256sum reports/konform/issue35d/upscaled/*.png \
  /opt/data/local/comi-hd-final/hd/objects/0003_system-cursor-icon_0000.png \
  /opt/data/local/comi-hd-final/hd/objects/0003_system-cursor-icon_0001.png
```

## Dateien

- `scripts/mask_detect.py`, `scripts/extract_all_raw.py` (Pipeline-Fix)
- `reports/konform/issue35d/extract_obj105.py`
- `reports/konform/issue35d/frames/` (beide Bildindizes, Original und 80x56, tRNS)
- `reports/konform/issue35d/upscaled/` (neu erzeugte 4x-Assets plus Manifest)
- `reports/konform/issue35d/measure35d.py`, `messung35d.txt`, `vorher_nachher.png`
