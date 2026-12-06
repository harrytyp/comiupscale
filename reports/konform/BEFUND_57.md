# BEFUND 57 – Absturz, wenn der Cursor an den oberen Bildrand kommt

Lane: `/opt/data/worktrees/comi-c`, Branch `fix/lane-c57a`, Basis `a40b9c96`.
Kein Push, kein Merge, kein Issue-Kommentar. Nur dieser Lauf: #57, nicht #58.

## Status

Geruest angelegt. Messung und Fix folgen im selben Lauf.

## Vorlaeufige Messung (Linux/X11, Raum 87)

`HD_MOUSE_AT=320,0`, `HD_TRACE_CURSOR_RGB=1`; Linux stuerzt **nicht** ab, aber
die Rechnung ist belegt out-of-bounds:

| Feld | Wert |
|---|---|
| `mpos` | (2,0) / (80,0) je nach Warp |
| `hotspot` | (34,25) |
| `imgPos` | (46,-25) |
| `hdPos` | (184,-100) |
| `sz` (Zielrechteck) | 320x224 |

Details, Schreibstelle und Fix folgen.
