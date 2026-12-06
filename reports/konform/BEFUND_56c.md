# BEFUND 56c – Item am Cursor: Icon-Objekt und HD-Pfad (Geruest)

Lane: `/opt/data/worktrees/comi-b`, Branch `fix/lane-b56c`, Basis `origin/main` = `e0bf7b3e`.
Kein Push, kein Merge, kein Schliessen von #56, keine Aenderung unter `hd/`.

Vorlauf: `reports/konform/BEFUND_56.md` (nur Messung) belegt bereits, dass das
Cursor-Rechteck in `h00083` (F=255, `CURSOR_SET img=118 room=3 idx=1`) ein
weicher bilinearer Upscale der 8-Bit-Grafik ist (2x2-voll 0,482, 4x4-voll
0,254; 0,0 % exakt gegen obj-105- und obj-118-Asset) und `obj=105` dagegen
pixelgenau aus `0003_system-cursor-icon_0000.png` kommt (1,0000 exakt,
MAE 0,24). Dieser Befund wird hier nicht neu bewiesen, sondern als
Vorher-Referenz benutzt.

## Aufgabenliste

1. [ ] Belegen, was `img=118` ist (Cursor-Bildindex vs. Objektnummer) und
       ueber welchen Aufruf es in `setCursorFromImg` landet.
2. [ ] Reproduktion mit `reports/konform/issue56c/run_56c_measure.sh before`
       (Slot 99, Raum 22): Item per Klick auf das Inventar-Icon an den Cursor,
       dann `CURSOR_SET`/`CURSOR_TRACE` + Dump desselben Frames sichern.
3. [ ] Minimaler Fix in `scummvm/fork/engines/scumm/cursor.cpp`: Cursorobjekt
       mit vorhandenem HD-Asset im selben Raum als HD-Cursor akzeptieren,
       sonst bisheriges Verhalten.
4. [ ] Build und Wiederholung mit `... after`; im selben Frame (gleicher
       Spielstand/Slot, gleiche Frame-Nummer) `CURSOR_HD`/`CURSOR_SET` plus
       Pixelvergleich des Cursor-Rechtecks gegen das HD-Asset (Anteil exakter
       opaker Pixel, MAE, Blockigkeit) messen.
5. [ ] Nachher-Zahlen in `reports/konform/BEFUND_56c.md` und
       `reports/konform/issue56c/` ablegen; Vorher-Zahlen aus `BEFUND_56.md`
       als Referenz danebenstellen.
6. [ ] Falls der Fix nicht sauber belegbar ist: zuruecknehmen und gepruefte
       Kandidaten mit Messwerten auflisten.

## Laufskript

`reports/konform/issue56c/run_56c_measure.sh <tag> [slot] [room]`

Legt Logs/Dumps unter `reports/konform/issue56c/<tag>/` ab und benutzt
denselben Ablauf wie `reports/konform/issue56/run_56_measure4.sh`
(Inventar oeffnen, Icon anklicken, auf `CURSOR_SET img!=105` warten,
Cursor auf freie Stelle, zweimal dumpen).

## Status

Geruest angelegt; Messung/Fix folgen in den naechsten Commits.
