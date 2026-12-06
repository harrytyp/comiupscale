# BEFUND 58 – Cursor flimmert in Dialogoptionen und im Schwierigkeits-Screen

Lane: `/opt/data/worktrees/comi-c`, Branch `fix/lane-c58a`, Basis `origin/main` = `8cc7504e`.
Kein Push, kein Merge, kein Issue-Kommentar, kein Schliessen.

## Ergebnis in einem Satz

Solange `_hdCursorObject > 0` ist, wird der Backend-Cursor jetzt in `updateCursor()`
und nach dem `setCursorFromImg`-Wrapper geblankt; der erzwungene `updateScreen` nach
dem HD-Komposit zeichnet nur noch den 1x1-Blank. Messung Raum 87, Maus fest bei
`HD_MOUSE_AT=240,140`, 80 Bilder: **79 sichtbare Systemblitze (80x56) -> 0**,
HD-Cursor-Rechteck unveraendert `hdPos=(104,40) sz=320x224`.

## Fix-Stelle

Der Fehler war die Reihenfolge aus #48f: `setCursorFromImg` -> `useBompCursor` ->
`updateCursor` setzt die SD-Flaeche 80x56 in `CursorMan`; danach setzt der v7-Wrapper
`_hdCursorObject` und ruft fuer `img=105` `_system->updateScreen()` auf
(`cursor.cpp:852-853`). Dieser Aufruf blittet den 80x56-Systemcursor **nach** dem
HD-Komposit sichtbar.

Zwei minimale Stellen in `scummvm/fork/engines/scumm/cursor.cpp`:

1. `ScummEngine::updateCursor()` blankt bei aktivem HD-Cursor, statt die SD-Flaeche
   zu setzen. Das deckt alle Aufrufer ab (Inventar, Pfeile, Sanduhr, Dialog).
   Guard: `_hdCursorObject > 0 && _hdScale > 1 && _hdBackgroundSurface.getPixels()`.
2. Im `ScummEngine_v7::setCursorFromImg`-Zweig `istCursor` wird direkt nach dem
   Setzen von `_hdCursorObject` erneut geblankt. Das faengt das erste Bild ab, in
   dem der Basisaufruf `updateCursor()` noch `_hdCursorObject == 0` sah, bevor der
   v7-Wrapper das Objekt eingetragen hat.

Kein Umbau des Cursorsystems, keine neuen Optionen, keine Aenderung an `_hdScale`.

## Messung (gleiche Methode wie 48f)

Harness `reports/konform/issue57/run_edge.sh`, Raum 87, kein Klick, Maus per
`HD_MOUSE_AT=240,140` festgehalten, 80 Bilder, `HD_TRACE_CURSOR_RGB=1`.
Logs: `reports/konform/issue58/{before,after}/`, Zaehlung mit
`reports/konform/issue58/measure.sh` (plain grep, kein rtk-grep).

| Lauf | `HD_MOUSE_AT` | Systemblit 80x56 | Blankblit 1x1 | `CURSORBLIT` gesamt | `CURSOR_SET img=105` | `CURSOR_HD obj=105` |
|---|---|---:|---:|---:|---:|---:|
| VORHER | 240,140 | **79** | 80 | 159 | 82 | 80 |
| NACHHER | 240,140 | **0** | 159 | 159 | 82 | 80 |

HD-Cursor-Rechteck in beiden Laeufen identisch:

```
F=79 CURSOR_HD obj=105 mpos=(60,35) hotspot=(34,25) imgPos=(26,10) \
     hdPos=(104,40) sz=(320x224) src=(0,0) dst=(104,40)
```

Die Gesamtzahl der `CURSORBLIT`-Zeilen bleibt 159; jeder zuvor sichtbare
80x56-Blit ist jetzt ein 1x1-Blank. Beide Laeufe `rc=0`, kein Signal, keine
Abweichung bei `CURSOR_SET`/`CURSOR_HD`.

## Vorher/Nachher-Bild

`reports/konform/issue58/BILD_58_vorher_nachher.png` (NEAREST-Zoom 5x, beschriftet
VORHER/NACHHER, Ausschnitt um den Cursor). Quelle:
`cap_before/w02.ppm` gegen `cap_after/w02.ppm`, direkt per XGetImage aus dem
ScummVM-Fenster (nicht aus dem HD-Komposit, damit der Backend-Blitz sichtbar ist).

- VORHER: in 1 von 12 kurz hintereinander aufgenommenen Fensterbildern liegt der
  zusaetzliche 80x56-Systemblitz ueber dem HD-Cursor; 812 Pixel unterscheiden sich
  in einem 80 Pixel breiten Bereich (`bbox=(166,115,246,129)`).
- NACHHER: alle 12 Fensterbilder sind pixelgleich; kein 80x56-Systemblitz.

## Szenario A (Dialog)

Der Fix sitzt im gemeinsamen Pfad `setCursorFromImg` -> `useBompCursor` ->
`updateCursor`, den Dialogoptionen genauso benutzen wie der Schwierigkeits-Screen.
Szenario A wurde **nicht separat gemessen** (Zeitbudget); es ist nur ueber diesen
gemeinsamen Codepfad abgedeckt. Der gemessene 80x56-Systemblitz haengt nicht am
konkreten UI-Zustand, sondern daran, dass `updateCursor` nach dem HD-Komposit
wieder die SD-Flaeche setzt.

## Reproduktion

```
bash reports/konform/issue58/run_58.sh before 240 140 80
# Fix bauen, dann
bash reports/konform/issue58/run_58.sh after  240 140 80
bash reports/konform/issue58/measure.sh reports/konform/issue58/before
bash reports/konform/issue58/measure.sh reports/konform/issue58/after
```

`run_58.sh` ruft `reports/konform/issue57/run_edge.sh` auf und kopiert
`run.log`/`hd_state.log` nach `reports/konform/issue58/<tag>/`.
