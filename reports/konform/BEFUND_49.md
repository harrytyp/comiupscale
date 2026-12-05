# Befund 49 - Cursorflaeche im HD-Komposit glaetten

Stand 2026-12-05, Branch `fix/lane-c49`, Build
`scummvm/fork/build-x11/scummvm`.

## Ergebnis

`hdDrawCursorInto` skaliert die Cursorflaeche aus `CursorMan` bei jedem neuen
Cursorbild einmal bilinear mit Alpha und setzt sie danach nur noch an der
unveraenderten Hotspot-Position ein. Auf derselben Szene (Raum 9), demselben
Frame und derselben Mausposition (Spielkoordinate 320,240, Hotspot 34,25) gehen
die harten Kanten der 4-fach-Vergroesserung von **448 auf 0** zurueck
(Kantenschwelle >128 im 8-Bit-Kanal), der Anteil identischer Nachbarpixel faellt
von **94,79 % auf 83,50 %**, die mittlere Gradientenstaerke von **12,61 auf
8,43**. Mausposition, Hotspot und Klicklogik sind unveraendert.

Wichtig fuer die Einordnung: In `origin/main` zeichnet der normale
Systemcursor 105 bereits den HD-Gegenstand aus `CURSOR_HD` (Commit `a5f24ded`,
BEFUND 35b). `hdDrawCursorInto` ist damit der Rueckfallpfad, wenn kein
HD-Cursorobjekt aktiv ist. Mit dem vorhandenen Messschalter
`HD_SD_CURSOR_ONLY` wird dieser Pfad fuer die Messung erzwungen; der Schalter
aendert nur die Darstellungswahl, nicht Maus, Hotspot oder Klick.

## Messaufbau

Szene und Position werden ueber die bestehenden Harness-Schalter gesetzt:

```
cd /opt/data/worktrees/comi-c/run
DISPLAY=:99 HD_SD_CURSOR_ONLY=1 HD_TRACE_CURSOR=1 HD_CAPTURE_ROOM=9 \
  HD_LOAD_SLOT=3 HD_DUMP_SEQ=1 HD_DUMP_DIR=<ziel> HD_MOUSE_AT=1280,960 \
  HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=60 HD_FIXED_DELTA=20 \
  HD_EXIT_AFTER_SHOTS=3 HD_EXIT_AFTER=600 \
  /opt/data/worktrees/comi-c/scummvm/fork/build-x11/scummvm \
  --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini \
  --path=game --boot-param=9 comi
```

Vier Laeufe liefern das Paar fuer den Hintergrund: mit Cursor und mit
`HD_SUPPRESS_CURSOR=1`, jeweils vorher (`HD_CURSOR_NEAREST=1`, alter
Naechster-Nachbar-Pfad) und nachher (bilinear). Der Vergleichsrahmen kommt aus
`CURSORTRACE`:

```
CURSORTRACE mx=320 my=240 hs=(34,25) ox=1144 oy=860 cw=80 ch=56 k=4 ...
```

Die Dumps sind mit Faktor 2 verkleinert, die Cursorbox liegt deshalb bei
x=572..731, y=430..541. Fuer die Zahlen wird nur die sichtbare Cursorzeile
y=430..458 (14 Quellzeilen mal Faktor 4, halbiert) und dieselbe Flaeche in
beiden Laeufen gemessen.

## Zahlen vorher/nachher

Frame `h00002` (Frame 180, `HD_FIXED_DELTA=20`), Cursor ueber Hintergrund:

| Messgroesse | vorher | nachher |
|---|---:|---:|
| Cursorpixel in der sichtbaren Flaeche | 4640 | 4626 |
| identische Nachbarpixel | 94,79 % | 83,50 % |
| Kanten mit Sprung >128 | 448 | 0 |
| mittlere Gradientenstaerke | 12,61 | 8,43 |

Die Cursorflaeche hat in beiden Laeufen dieselbe Groesse und denselben Hotspot.
Vorher wiederholt der Naechster-Nachbar-Pfad jeden Quellpixel als 4x4-Block und
erzeugt harte 255er-Spruenge. Nachher liegen zwischen den Bloecken kurze
Rampen, die harten Spruenge verschwinden.

Zweite Szene mit dem Cursor ueber einem Objekt (Spielkoordinate 250,300,
Hotspot und Bildgroesse gleich): `cursor_vorher_nachher_obj.png`.

## Code

| Aufgabe | Datei:Zeile |
|---|---|
| Skalencache, einmal je Inhalt und Faktor | `engines/scumm/gfx.cpp:1374` |
| Inhaltsfingerabdruck | `engines/scumm/gfx.cpp:1386` |
| bilineare Skalierung mit Alpha | `engines/scumm/gfx.cpp:1414` |
| Zeichnen, alter Pfad per Messschalter | `engines/scumm/gfx.cpp:1520` |
| Cache-Aufbau nur bei neuer Flaeche | `engines/scumm/gfx.cpp:1610` |
| Rueckfallpfad erzwingen | `engines/scumm/gfx.cpp:5020` |
| Einsetzen ins Komposit | `engines/scumm/gfx.cpp:5034` |

Der Cache haengt an einem FNV-Fingerabdruck aus Pixeln, Maske und Palette. Er
wird nur neu gebaut, wenn sich Cursorinhalt, Groesse oder Faktor `k` aendern.
Die Zielposition geht nicht in den Cache ein. Alpha wird premultipliziert
interpoliert und beim Einsetzen ueber den Hintergrund geblendet; deckende Pixel
bleiben voll deckend.

`HD_CURSOR_NEAREST` und `HD_SD_CURSOR_ONLY` sind reine Messschalter. Ohne sie
laeuft der neue bilineare Pfad und die normale HD-Cursorwahl.

## Nachrechnen

Beide Befehle arbeiten auf den Dateien im Commit:

```
/opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue49/measure_cursor49.py 00002
grep CURSORTRACE reports/konform/issue49/logs/after_bg.log | tail -1
```

Der erste Befehl gibt die Tabelle aus, der zweite belegt Mausposition,
Hotspot und Blit-Offset des Nachher-Laufs.

## Dateien

- `reports/konform/issue49/measure_cursor49.py`
- `reports/konform/issue49/messung_49.txt`
- `reports/konform/issue49/data/bg_before.png`, `bg_before_noc.png`,
  `bg_after.png`, `bg_after_noc.png`
- `reports/konform/issue49/data/obj_before.png`, `obj_after.png`
- `reports/konform/issue49/cursor_vorher_nachher_bg.png`
- `reports/konform/issue49/cursor_vorher_nachher_obj.png`
- `reports/konform/issue49/logs/before_bg.log`, `before_bg_noc.log`,
  `after_bg.log`, `after_bg_noc.log`, `before_obj.log`, `after_obj.log`
