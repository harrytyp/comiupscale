# Befund 49e - Sind die Ausgangspfeile im HD?

Stand 2026-12-05, Lane `comi-b`, Build
`scummvm/fork/build-x11/scummvm` (Fix aus diesem Lauf). Issue #49 bleibt offen.

## Frage

(1) Wird der Ausgangspfeil (roter Pfeil) aus dem HD-Pack gezeichnet, oder nur als
hochskalierter 8-Bit-Cursor? (2) Kann ein Spieler den Cursor ueber ein anderes Bild
im Pack ersetzen, und welche Datei/Regeln gelten dabei?

## Ergebnis in einem Satz

Die acht Ausgangspfeile liegen als 4x-Assets (`320x224` RGBA) in `hd/objects/`, wurden
aber nie als Cursorobjekt behandelt; sie fielen auf `hdDrawCursorInto` mit der 80x56-SD-
Flaeche zurueck. Mit der erweiterten Bedingung in `cursor.cpp:811` zeichnet Raum 28
(Zustand 0, Maus 104,56) jetzt nachweislich das Asset `0003_north-arrow-icon_0000.png`
(`CURSOR_HD obj=108 ... sz=(320x224)`), vorher gab es keine `CURSOR_HD`-Zeile fuer 108.

## Aufbau

Gleicher Raum, gleiche Mausposition, gleicher Frame, je ein Lauf vor und nach dem Fix:

```
# vorher: Binary vor der Aenderung
bash reports/konform/issue49e/run_49e.sh before2 28 416,224
# nachher: Binary mit dem Fix
bash reports/konform/issue49e/run_49e.sh after   28 416,224
```

`run_49e.sh` startet `scummvm --boot-param=28`, setzt die Maus per `HD_MOUSE_AT=416,224`
(Window-Pixel; das sind Spielkoordinaten 104,56), schliesst das Inventar per FIFO,
nimmt mit `HD_DUMP_SEQ=1`, `HD_CAPTURE_FRAME=1`, `HD_CAPTURE_STEP=30`,
`HD_FIXED_DELTA=20` auf und beendet nach 40 Aufnahmen. Logs liegen als
`reports/konform/issue49e/vorher_*.log` und `nachher_*.log`, der Frame als
`vorher_h00005.png` / `nachher_h00005.png` (h00005 = Frame 180 in beiden Laeufen).

## Rohzeilen

Vorher (`reports/konform/issue49e/vorher_hd_state.log`):

```
12:F=0 CURSOR_SET img=108 room=3 idx=1 mouse=(104,56)
```

`grep -c "CURSOR_ITEM obj=108"` = 0, `grep -c "CURSOR_HD obj=108"` = 0. Der Pfeil wurde
also ueber den Rueckfall gezeichnet; der 8-Bit-Cursor ist 80x56, hochskaliert mit
Faktor 4 (`vorher_run.log:19`):

```
WARNING: CURSORDUMP: da w=80 h=56 bpp=4 pal=0 vis=0!
```

Nachher (`reports/konform/issue49e/nachher_hd_state.log`):

```
12:F=0 CURSOR_SET img=108 room=3 idx=1 mouse=(104,56)
13:F=0 CURSOR_ITEM obj=108 room=3 img=1 pos=(104,56)
101:F=0 CURSOR_HD obj=108 mpos=(104,56) hotspot=(39,24) imgPos=(65,32) hdPos=(260,128) sz=(320x224)
```

`grep -c "CURSOR_HD obj=108"` = 1200. Geladen wird Zustand 0
(`nachher_run.log`): `hdperf: lade objekt obj=108 room=3 state=0 ... w=320 h=224`.
Das ist `hd/objects/0003_north-arrow-icon_0000.png`.

## Vorher/Nachher-Zahlen

Flaeche: deckende BBox des Nordpfeils im Asset, `(124,48)-(212,164)`, im Dump
(HD/2) `192,88-237,147`; gleiche Flaeche in beiden Laeufen. Quelle:
`reports/konform/issue49e/messung_49e.txt`.

| Messgroesse | vorher (SD-Rueckfall) | nachher (HD-Asset) |
|---|---:|---:|
| gezeichnetes Objekt im Log | keins (`CURSOR_HD` fehlt) | `obj=108`, `sz=(320x224)` |
| Farben in der Pfeilflaeche | 2145 | 1433 |
| Kanten mit Sprung >128 | 76 | 307 |
| mittlerer Gradient | 31,56 | 45,23 |
| MAD vorher/nachher | - | 49,76 |

Mehr Kanten und hoeherer Gradient sind hier das erwartete Zeichen fuer das scharfe
4x-Asset gegenueber dem bilinear skalierten 8-Bit-Cursor; weniger Farben entstehen,
weil die HD-Textur weniger Mischfarben an den Kanten hat.

## Code

| Aufgabe | Datei:Zeile |
|---|---|
| Pfeile 106..113 als Cursorobjekt | `engines/scumm/cursor.cpp:811` |
| `CURSOR_ITEM` / `_hdCursorObject` | `engines/scumm/cursor.cpp:818` |
| SD-Rueckfall (vorher) | `engines/scumm/gfx.cpp:5047` (`hdDrawCursorInto`) |
| HD-Objekt zeichnen, Alpha >=128 | `engines/scumm/gfx.cpp:5089-5095` |
| Dateiname `%04d_%s_%04d.png` | `engines/scumm/hd_object_manager.cpp:68` |
| Raum eines Objekts | `engines/scumm/hd_object_manager.cpp:448` |
| Oberflaeche laden | `engines/scumm/hd_object_manager.cpp:379` |

`object_map.json` fuehrt 106..113 als `west/east/north/south/northwest/northeast/
southeast/southwest-arrow-icon`, jeweils Raum `3` und Zustaende `[0,1]`.

## Antwort auf Frage 2 (Cursor im Pack ersetzen)

Ja. Fuer den Nordpfeil ersetzt ein Spieler genau diese zwei Dateien:

```
hd/objects/0003_north-arrow-icon_0000.png   (Zustand 0, 320x224 RGBA)
hd/objects/0003_north-arrow-icon_0001.png   (Zustand 1, 320x224 RGBA)
```

Analog `0003_{west,east,south,northwest,northeast,southeast,southwest}-arrow-icon_{0000,0001}.png`.
Der Lader baut den Namen aus `object_map.json` (Eintrag `"108"`, Name
`north-arrow-icon`, Raum `3`) und dem gezeichneten Zustand
(`hd_object_manager.cpp:68`). Gleich bleiben muessen:

- Dateiname und `object_map`-Eintrag (Nummer 108, Name, Raum 3, Zustand 0/1),
- Format `320x224` RGBA, transparent = Alpha < 128 (darunter wird nicht gezeichnet,
  `gfx.cpp:5091`),
- die Lage der Pfeilspitze im `320x224`-Bild, weil der Hotspot aus dem SD-Cursor
  kommt (`hotspot=(39,24)` im Log) und nicht aus dem Asset.

Getestet wurde das Ersetzen nicht mit einer echten Fremddatei; die Aussage stuetzt
sich auf `object_map.json` und den zitierten Lade-/Zeichencode.

## Grenze der Aussage

- Gemessen ist der Nordpfeil (Objekt 108) in Raum 28. Die anderen sieben Richtungen
  laufen durch dieselbe Bedingung `106..113`, wurden aber nicht einzeln angefahren.
- Vorher/Nachher vergleicht zwei Laeufe (alter Build / neuer Build) bei gleichem
  Raum, Frame und Mausposition, nicht zwei Zweige in einem Prozess.
- Die Positionsaussage gilt fuer diesen Raum und diese Mausposition; ein falscher
  Hotspot bei einer anderen Richtung ist damit nicht ausgeschlossen und waere ein
  eigener Befund.
