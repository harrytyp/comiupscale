# Befund 48b - Cursor ueber Hotspot wird nicht rot (HD-Pfad)

Stand 2026-12-06, Branch `fix/lane-b48b` von `origin/main` (`60b01f3a`).
Auftrag: belegen, welche Cursor-Oberflaeche ueber einem Hotspot gezeichnet
wird und warum die 8-Bit-Rotfaerbung im HD-Pfad verloren geht. Kein Fix.

## Zwischenstand (wird ergaenzt)

- Assetcodes: Objekt 105 `system-cursor-icon` hat in `hd/object_map.json`
  zwei Zustaende: `0003_system-cursor-icon_0000.png` (weiss) und
  `0003_system-cursor-icon_0001.png` (rot).
- Erster Lauf Raum 9 (Log `issue48/issue48b/sweep_hd_state.log`):
  `CURSOR_SET img=105 ... idx=1` neben dem Hotspot, `idx=2` auf dem Hotspot.
  Der HD-Zweig in `gfx.cpp` waehlt die Flaeche dagegen ueber
  `getState(obj)`/`hdPackState`, nicht ueber den von `setCursorFromImg`
  gemerkten `idx` (`_hdCursorImage`).
- Messung (Rohzeilen) und Codebeleg folgen unten.

## Offene Punkte

- Trace der tatsaechlich gezeichneten Cursorflaeche (RGB/Rotanteil) je Frame.
- Gegenprobe 8-Bit-Bild an derselben Stelle.
