# BEFUND 56c – Item am Cursor kommt jetzt aus dem HD-Asset

Lane: `/opt/data/worktrees/comi-b`, Branch `fix/lane-b56c`, Basis `origin/main` = `e0bf7b3e`.
Kein Push, kein Merge, kein Schliessen von #56, keine Aenderung unter `hd/`, keine
Assets getauscht oder geloescht. Geaendert wurde nur
`scummvm/fork/engines/scumm/cursor.cpp` (plus Messberichte/Skripte).

Vorlauf: `reports/konform/BEFUND_56.md` (nur Messung). Der dort vermessene
Fallback (`h00083`, F=255, `CURSOR_SET img=118 room=3 idx=1`,
`CURSOR_TRACE obj=0 hd=0`) ist der Vorher-Zustand. Die neuen Vorher-Zahlen
unten reproduzieren ihn exakt.

## Ergebnis in einem Satz

`img=118` ist die **Objektnummer des Inventar-Icon-Objekts**
`skeleton-arm-icon-object` in Raum 3, nicht der Inventarplatz und nicht das
Inventarobjekt selbst. `setCursorFromImg(118, 3, 1)` lehnte es bisher ab, weil
`istCursor` nur 105, 257, 106..113 und echte Inventarobjekte akzeptierte; der
Fix akzeptiert es, wenn fuer `(img, room)` ein HD-Asset existiert, und der
Cursor wird im **selben Frame F=283** pixelgenau aus
`0003_skeleton-arm-icon-object_0000.png` gezeichnet (0,9984 exakt, MAE 0,37).

## 1. Was ist `img=118`, und wie kommt es in `setCursorFromImg`?

`118` ist ein **Objekt (obj)**, kein Inventarplatz-Index und kein separater
Bildindex:

- `config/object_map.json`: `118` = `skeleton-arm-icon-object`, Raum 3,
  Zustaende 0/1, Assets `0003_skeleton-arm-icon-object_0000.png` und
  `_0001.png` (320x224).
- Der Inventarlauf enthaelt die echten Objekte `100,283,336,343`
  (`F=180 JEV INVTICK: count=4 objs=100,283,336,343`). `118` ist **nicht**
  darunter.
- `118` steht aber als Leisten-Icon im Inventar: `F=180 JEV INVPOS: obj=118
  x=280 y=180` (neben 114 Hintergrund, 120, 124, 231). Es ist also das
  Icon-Objekt, ueber das der Gegenstand in der Leiste/cursor dargestellt wird.
  Namensbezug: Icon `118 skeleton-arm-icon-object` gehoert zum Inventarobjekt
  `336 skeleton-arm-object` (Raum 11) aus der INVTICK-Liste.

Aufrufweg (Code, `scummvm/fork/engines/scumm/script_v8.cpp:640-645`):

```cpp
case SO_CURSOR_IMAGE:              // Set cursor image
    int idx = pop();
    int room, obj;
    obj = popRoomAndObj(&room);
    setCursorFromImg(obj, room, idx);
```

Der Stack liefert `obj=118`, `room=3`, `idx=1`; genau das steht als
`CURSOR_SET img=118 room=3 idx=1` im Log. `img` ist hier also die aus dem
Skript gepoppte **Objektnummer**; der separate Bildindex ist `idx=1`.

Bisherige Auswahl in `cursor.cpp:811-817`: `istCursor = (img==105 ||
img==257 || (img>=106 && img<=113))` plus echte Inventarobjekte ueber
`getInventoryCount(0)`/`findInventory(0,inv)`. `118` ist keins davon, daher
`_hdCursorObject=0` und der bilineare 8-Bit-Rueckfall (`gfx.cpp:5209-5210`,
`hdDrawCursorInto`).

## 2. Fix (nur `cursor.cpp`)

Nach der bisherigen Auswahl, `cursor.cpp` in `ScummEngine_v7::setCursorFromImg`:

```cpp
if (!istCursor && _hdObjectManager && _hdObjectManager->isEnabled()) {
    const int hdRoom = (room != (uint) - 1) ? (int)room : getObjectRoom(img);
    if (hdRoom >= 0 && (_hdObjectManager->hasObject(img, hdRoom, 0) ||
                        _hdObjectManager->hasObject(img, hdRoom, 1)))
        istCursor = true;
}
```

Damit wird ein Cursor-Objekt (z.B. das Inventar-Icon 118 in Raum 3) nur dann
als HD-Cursor akzeptiert, wenn fuer genau dieses `(obj, room)` ein HD-Asset
gemappt ist. Fehlt das Asset, bleibt `istCursor` falsch und der bisherige
8-Bit-Rueckfall greift. `gfx.cpp` musste nicht angefasst werden; der
bestehende `CURSOR_HD_DROP`-Probe-/Zeichenpfad (`gfx.cpp:5213-5260`) nutzt das
Objekt dann unveraendert.

`_hdObjectManager` ist bereits Member von `ScummEngine`
(`scumm.h:559`); hinzugekommen ist nur
`#include "scumm/hd_object_manager.h"`.

## 3. Vorher/Nachher im selben Frame desselben Spielstands

Beide Laeufe: Slot 99, geladener Raum 14, Inventar-Icon `118` per Klick auf
`(320,208)` aufgenommen, Cursor danach auf `(320,260)`. Verglichen wird
**Dump 97, Frame 283** aus beiden Laeufen – gleicher Spielstand, gleiche
Frame-Nummer, gleiche Cursorposition `mpos=(320,260)`, gleiches
Cursor-Rechteck.

| Groesse (F=283, Dump 97) | Vorher (ohne Fix) | Nachher (mit Fix) |
|---|---:|---:|
| `CURSOR_SET` | `img=118 room=3 idx=1` | `img=118 room=3 idx=1` |
| `CURSOR_HD` | – (kein HD-Objekt) | `obj=118 ... hdPos=(1124,944) sz=(320x224)` |
| `CURSOR_TRACE` | `obj=0 ... hd=0` | `obj=118 state=0 pack=0 hd=1` |
| Cursor-Rechteck PPM | (562,472) 160x112 | (562,472) 160x112 |
| opake Pixel exakt gegen obj-118-Asset | **0,0000** | **0,9984** |
| MAE gegen obj-118-Asset | 81,60 | **0,37** |
| opake Pixel exakt gegen obj-105-Asset | 0,0000 | 0,0173 |
| MAE gegen obj-105-Asset | 104,06 | 111,76 |
| Blockigkeit 2x2 Pixel / voll | 0,708 / **0,482** | 0,591 / **0,316** |
| Blockigkeit 4x4 Pixel / voll | 0,524 / **0,254** | 0,365 / **0,125** |
| Kantenenergie gx / gy | 1,79 / 5,03 | 4,86 / 10,85 |

Die Vorher-Zeile entspricht exakt `BEFUND_56.md` (dort `h00083`, F=255:
0,482/0,254, 0,0000 mit MAE 81,60 gegen obj 118, MAE 104,06 gegen obj 105).
Nachher liegt der Cursor mit 99,84 % exakten opaken Pixeln und MAE 0,37 auf
dem HD-Asset; die Blockigkeit sinkt und die Kantenenergie steigt deutlich –
kein bilinearer 8-Bit-Upscale mehr.

## 4. Reproduktion

```
cd /opt/data/worktrees/comi-b/scummvm/fork/build-x11
flock /opt/data/projects/comi-hd/autopilot/build.lock make -j1
cd /opt/data/worktrees/comi-b
reports/konform/issue56c/run_56c_measure.sh before 99 14   # mit ungefixtem Stand
reports/konform/issue56c/run_56c_measure.sh after  99 14   # mit Fix
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue56c/messung_56c.py \
    reports/konform/issue56c/proof/before 97
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue56c/messung_56c.py \
    reports/konform/issue56c/proof/after 97
```

Die Messung liest nur `proof/<tag>/` (kompakter Dump 97, `frames.txt`,
`log.txt`), nicht die grossen Laufverzeichnisse. Die Zahlen oben sind die
Ausgabe dieser beiden Befehle.

## 5. Artefakte

- `reports/konform/issue56c/proof/before/` und `.../after/`:
  `h00097.ppm`, `r00097.ppm`, `frames.txt`, `log.txt` (F=283-Zeilen),
  `summary.txt`.
- `reports/konform/issue56c/messung_before.txt`,
  `messung_after.txt`: Rohausgabe der Messung.
- `reports/konform/issue56c/cursor_before_h00097.png`,
  `cursor_after_h00097.png`: Cursor-Rechteck 160x112 als Bild.
- `reports/konform/issue56c/full_before_h00097.png`,
  `full_after_h00097.png`: volles HD-Komposit.
- `reports/konform/issue56c/beleg_ident.txt`: object_map-Auszug + Aufrufstelle.
- `reports/konform/issue56c/beleg_before.txt`,
  `beleg_after.txt`: Logzeilen F=283.
- Vollstaendige Laeufe (nicht eingecheckt, nur zur Nachsicht):
  `reports/konform/issue56c/before/`, `reports/konform/issue56c/after/`.

## 6. Randbedingungen eingehalten

- Nur `cursor.cpp` als Engine-Code geaendert, `gfx.cpp` unangetastet.
- Keine Assets getauscht, nichts geloescht, nichts unter `hd/` geaendert.
- Slot 99 / Raum 14 (der Slot laedt dort; `HD_CAPTURE_ROOM` war im Vorlauf
  irrtuemlich 22, daher dort keine Dumps – der Zielraum des Saves ist 14).
- Ein ScummVM-Prozess pro Lauf, Display `:99` vorher geprueft.
