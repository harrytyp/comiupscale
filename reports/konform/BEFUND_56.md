# BEFUND 56 – Item am Cursor ist niedrig aufgeloest (nur Messung)

Lane: `/opt/data/worktrees/comi-b`, Branch `fix/lane-b56b`.
Kein Fix, kein Push, keine Aenderung unter `hd/`. Ausgewertet wurden die
bereits vorhandenen Dumps aus `reports/konform/issue56/dumps/`; es war **kein
neuer Engine-Lauf** noetig (Item-Frame lag vor).

## Ergebnis in einem Satz

Das im abgebrochenen Lauf vermessene Item am Cursor (h00083, F=255, `img=118`,
`CURSOR_TRACE obj=0 hd=0`) wird **nicht** aus seinem HD-Asset gezeichnet,
sondern als bilinearer 4x-Upscale des 8-Bit-Cursor-Bildes; dagegen wird
`obj=105` dann, wenn es als HD-Cursorobjekt aktiv ist (h00045, F=179, `hd=1`),
pixelgenau aus `0003_system-cursor-icon_0000.png` gezeichnet. Die Ursache ist
die Auswahl in `scummvm/fork/engines/scumm/cursor.cpp:811-824`: nur
105, 257, 106..113 und echte Inventar-Objekte gelten als HD-Cursor; das
Inventar-Icon `img=118` (Objektname `skeleton-arm-icon-object`, HD-Asset
vorhanden) faellt durch und setzt `_hdCursorObject=0`.

## Zwei Faelle, sauber getrennt

`summary.txt` hatte `CURSOR_HD obj=105 mpos=(320,208) hdPos=(1144,732)` mit
`dump2 idx=00083` zusammengezogen. Das ist falsch: die Zeile mit
`mpos=(320,208)` gehoert zu F=179..186 (= `h00045`), waehrend `h00083` zu
F=255 mit `mpos=(320,260)` und `CURSOR_TRACE obj=0 hd=0` gehoert.

| Fall | Dump | Frame | Cursor-Objekt | Pfad |
|---|---|---:|---|---|
| A | `h00045` | 179 | `obj=105`, `CURSOR_HD ... sz=(320x224)` | HD-Asset |
| B | `h00083` | 255 | `obj=0`, `CURSOR_TRACE ... hd=0` | 8-Bit-Fallback |

Alle Zahlen erzeugt mit:

```
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue56/messung_56.py
```

Rohausgabe: `reports/konform/issue56/messung_raw.txt`; Skript:
`reports/konform/issue56/messung_56.py`; Zusammenfassung:
`reports/konform/issue56/messung.txt`.

## Belegzahlen

Geometrie (derselbe Befehl, Abschnitt 1): `r00083 = h00083/2 ab SD-Spalte
sdX=0`, mittlere |Diff| je Kanal **5,193**; daraus PPM = 2x SD und
HD-Cursor-Rechteck = 2x SD-Rechteck.

Fall A (HD-Asset, `h00045`, F=179):

| Groesse | Wert |
|---|---:|
| Hand-Bbox (aus h45-h40) | (626,398)-(657,435) = 32x38 PPM |
| opake Pixel exakt gegen `0003_system-cursor-icon_0000.png` | **1,0000** |
| MAE gegen Asset | **0,24** |
| Blockigkeit 2x2 (Pixel / volle Bloecke) | 0,409 / 0,141 |
| Blockigkeit 4x4 (Pixel / volle Bloecke) | 0,197 / **0,000** |
| Kantenenergie Hand gx/gy | 37,12 / 41,16 |

Fall B (8-Bit-Fallback, `h00083`, F=255):

| Groesse | Wert |
|---|---:|
| Cursor-Rechteck PPM | (562,472)-(722,584) = 160x112 = SD 80x56 * 4 |
| opake Pixel exakt gegen obj-105-Asset | **0,0000** (MAE 104,06) |
| opake Pixel exakt gegen obj-118-Asset (`skeleton-arm-icon-object`) | **0,0000** (MAE 81,60) |
| Blockigkeit 2x2 (Pixel / volle Bloecke) | 0,708 / 0,482 |
| Blockigkeit 4x4 (Pixel / volle Bloecke) | 0,524 / 0,254 |
| Kantenenergie Rechteck gx/gy | 1,79 / 5,03 |

Kontrollen mit der 8-Bit-Referenz `r00083` (enthaelt **keinen** Mauszeiger,
nur Hintergrund) im selben Rechteck: nearest-2x-Upscale hat Blockigkeit
2x2 voll = **1,000**, bilinear-2x = 0,604, rohes r = 0,690. Fall A
(HD-Hand voll = 0,141) ist damit eindeutig kein Nearest-Upscale; Fall B
(voll = 0,482) ist ein weicher, bilinearer Upscale und trifft keines der
HD-Assets.

## Zeichnende Codestelle

- **Fall B (niedrig aufgeloest, der eigentliche Befund):**
  `scummvm/fork/engines/scumm/gfx.cpp:5209-5210` –
  `if (_hdCursorObject == 0 && _hdComposite.getPixels())
  hdDrawCursorInto(&_hdComposite, _hdScale, _mouse.x, _mouse.y);`
  Die Skalierung ist bilinear (kein nearest) in
  `scummvm/fork/engines/scumm/gfx.cpp:1428` (`hdBuildScaledCursor`),
  Kommentar/Formel bei `gfx.cpp:1481-1545`.
  `_hdCursorObject` wird fuer `img=118` in
  `scummvm/fork/engines/scumm/cursor.cpp:824` auf 0 gesetzt, weil die
  `istCursor`-Pruefung in `cursor.cpp:811-817` 118 nicht akzeptiert.
- **Fall A (HD-Asset, korrekt):**
  `scummvm/fork/engines/scumm/gfx.cpp:5239`
  `_hdObjectManager->getObjectSurface(cursorObj, objRoom, objState)`,
  Zeichenschleife `gfx.cpp:5247-5255`, Log `gfx.cpp:5258-5260`. Fuer `obj=105`
  liefert der Lookup die Flaeche **320x224** aus
  `0003_system-cursor-icon_0000.png` (Quelle `object_map.json`, Raum 3); die
  32x38-Hand stimmt zu 100 % mit dem Asset ueberein.

## Einordnung / kein Fix

`img=118` ist laut `object_map.json` das Objekt `skeleton-arm-icon-object`
(Raum 3) und besitzt ein HD-Asset
`0003_skeleton-arm-icon-object_0000.png` (320x224). Es wird nur deshalb nicht
benutzt, weil `istCursor` in `cursor.cpp:811` den Bereich der Inventar-Icons
nicht abdeckt (nur 106..113). Das Erklaert die niedrige Aufloesung genau fuer
aufgenommene Inventar-Icons und passt zu Issue #56. Eine Korrektur wurde in
diesem Lauf bewusst **nicht** vorgenommen.
