# BEFUND 58 – Cursor flimmert in Dialogoptionen und im Schwierigkeits-Screen

Lane: `/opt/data/worktrees/comi-c`, Branch `fix/lane-c58a`, Basis `origin/main` = `8cc7504e`.
Kein Push, kein Merge, kein Issue-Kommentar, kein Schliessen.

## Status

Geruest. Fix und Messung folgen in diesem Lauf.

## Aufgabenliste

- [ ] Fix-Stelle lokalisieren (erwartet: Systemcursor wird nach dem HD-Komposit
  durch `setCursorFromImg`/`updateCursor`/`updateScreen` erneut sichtbar gesetzt).
- [ ] Fix: solange `_hdCursorObject != 0`, darf der System-/Backend-Cursor nicht
  sichtbar geblittet werden; nur der HD-Cursor bleibt sichtbar.
- [ ] Vorher-Lauf `run_58.sh before 240 140 80` und Nachher-Lauf mit denselben
  Parametern.
- [ ] Systemblitze 80x56 und Blankblitze 1x1 in `run.log` zaehlen (`measure.sh`).
- [ ] Vorher/Nachher-Bild des Cursor-Bereichs (NEAREST-Zoom, VORHER/NACHHER).
- [ ] Szenario A (Dialog): gemeinsamer Codepfad, wenn nicht separat messbar
  ausdruecklich vermerken.

## Messskript

`reports/konform/issue58/run_58.sh <tag> <x> <y> <frames>` startet den Harness
`reports/konform/issue57/run_edge.sh` (Raum 87, Maus festgehalten) und kopiert
`run.log`/`hd_state.log` nach `reports/konform/issue58/<tag>/`.
`reports/konform/issue58/measure.sh <run-dir>` zaehlt mit plain grep die
`CURSORBLIT`-Zeilen (`w=80 h=56` = sichtbarer Systemcursor, `w=1 h=1` = Blank).

## Messung

| Lauf | `HD_MOUSE_AT` | Systemblit 80x56 | Blankblit 1x1 | HD-Cursor-Rechteck |
|---|---|---:|---:|---|
| VORHER | 240,140 | offen | offen | offen |
| NACHHER | 240,140 | offen | offen | offen |

## Fix

Noch nicht eingetragen.
