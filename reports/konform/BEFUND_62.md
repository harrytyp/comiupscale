# BEFUND 62 – Quit-Rueckfrage: Cursor nach "Quit" unsichtbar

Lane: `/opt/data/worktrees/comi-c`, Branch `fix/lane-c62a`, Basis `origin/main` = `200029a9`.
Kein Push, kein Merge, kein Issue-Kommentar, kein Schliessen.

## Ergebnis in einem Satz

Die Ja/Nein-Rueckfrage nimmt den Mausklick technisch an, aber waehrend sie offen ist,
blankt das aktive HD-Cursorobjekt den Backend-Cursor in `updateCursor()` auf 1x1; da in
der Rueckfrage kein HD-Komposit laeuft, ist gar kein Cursor sichtbar (vorher
`CURSORBLIT ... w=1 h=1`, nachher `w=20 h=20`). Der Fix suspendiert das HD-Cursorobjekt
fuer die Dauer des Original-Menues und der Quit-Rueckfrage.

## Reproduktion (Raum 9, Save-Slot 3)

Harness-Instrumente: echter X-Event-Pfad ueber XTest auf einem eigenen Xvfb
(`:101`, 2560x1920, Fenster auf 0,0), dazu die Engine-Logs `run.log` (mit
`CURSORBLIT <n> t=<ms> w= h=`) und `hd_state.log` (`F=<frame>`, `FRAMESTATE t=`).
Skript: `reports/konform/issue62/measure_final2.sh`, Rohlogs in
`reports/konform/issue62/{before_final2,after_final4}/`.

Eingabefolge: Spielstand 3 laden -> Raum 9 -> Original-Menue oeffnen -> Klick auf
"Quit" (Spielkoord 262,283) -> Maus ohne Klick auf 400,300 bewegen -> Klick auf
"Yes" (Spielkoord 220,255).

F5 selbst wird als Taste geliefert (`kc=286 ascii=319 flags=0`), oeffnet in diesem
Spielstand aber nicht das Menue, weil das geladene Save `VAR_MAINMENU_KEY` (Var 65)
auf 0 gesetzt hat. Deshalb wird dasselbe Original-Menue ueber den Spielweg geoeffnet:
`setvar 65 109` + Taste `m`; das ist derselbe `showMainMenu()`-Pfad.

Vor dem Fix, `before_final2/markers.txt`:

```text
MENU_LAST=WARNING: CURSORBLIT 345 t=14959 w=20 h=20 hash=df25d63f!
QUIT_LAST=WARNING: CURSORBLIT 469 t=16568 w=1  h=1  hash=4b95f515!
MOVED_LAST=WARNING: CURSORBLIT 470 t=19362 w=1  h=1  hash=4b95f515!
EXITED=1 RC=139
```

Also: im Menue noch 20x20 sichtbar, direkt nach dem Quit-Klick und nach der
Mausbewegung nur noch 1x1 (unsichtbar). Der Klick auf "Yes" kommt trotzdem an:
`F=89 MOUSE LCLICK pos=(220,255)` und der Prozess beendet sich.

## Belegte Ursache

`ScummEngine_v7::queryQuit()` (`scummvm/fork/engines/scumm/gfx_gui.cpp:880`) baut die
Rueckfrage mit einem eigenen Cursor auf (`setDefaultCursor()`), waehrend
`_hdCursorObject` aus dem Spiel (105 = Systemcursor) weiter gesetzt bleibt. In
`ScummEngine::updateCursor()` (`scummvm/fork/engines/scumm/cursor.cpp:426`, Guard aus
Issue #58) wird bei `_hdCursorObject > 0` der Backend-Cursor auf 1x1 blankt. Waehrend
der Rueckfrage laeuft kein HD-Komposit (belegt: `FRAMESTATE` bleibt waehrend des
Prompts stehen, neue Zeilen erst nach dem Schliessen), also zeichnet niemand den
HD-Cursor. Ergebnis: unsichtbarer Cursor.

Der Klickpfad selbst ist nicht defekt. Mit einer temporaeren, env-guarded Spur
(`trace62b`, vor dem Fix) liest die Rueckfrage den Klick korrekt:

```text
ISSUE62: prompt loop ks=0 ascii=0 left=1 right=0 mouse=(220,255) ctrl0=(160,240)-(280,270)
ISSUE62: prompt decision ctrlId=0 left=1 ascii=0 yesFirst=0
ISSUE62: after decision shouldQuit=1 quitByGUI=1 rtl=0
```

Und eine reine Mausbewegung im Prompt aktualisiert `_mouse` (`probe_move`:
`mouse=(400,300)` nach Bewegung auf 400,300). Die Aussage "Klick wird nicht
angenommen" ist damit so nicht reproduzierbar; der Nutzer kann nur nicht sehen,
wohin er klickt.

## Fix

Nur `scummvm/fork/engines/scumm/gfx_gui.cpp`: in `showMainMenu()` und im
COMI-Zweig von `ScummEngine_v7::queryQuit()` wird `_hdCursorObject` gesichert, auf 0
gesetzt (damit `updateCursor()` den sichtbaren SD-Cursor zeichnet) und am Ende
wiederhergestellt. Kein Eingriff in den HD-Renderer, keine Aenderung an `_hdScale`,
keine Assets.

## Messung vorher/nachher (gleiches Skript, gleiche Eingaben)

| Lauf | Menue `CURSORBLIT` | Prompt `CURSORBLIT` | nach Mausbewegung | Klick Yes | Exit |
|---|---|---|---|---|---|
| VORHER (`before_final2`) | 20x20 | **1x1** | **1x1** | angenommen (`MOUSE LCLICK pos=(220,255)`, `shouldQuit=1`) | `RC=139` |
| NACHHER (`after_final4`) | 20x20 | **20x20** | **20x20** | angenommen (`MOUSE LCLICK pos=(220,255)`) | `RC=139` |

Der Cursor in der Rueckfrage ist damit sichtbar und folgt der Maus. Der Klick auf
"Yes" beendet den Prozess in beiden Laeufen; der Exit-Status ist ein separater
Shutdown-Absturz (siehe Grenze).

## Grenze

- F5 wurde in diesem Spielstand zwar als `kc=286 ascii=319` geliefert, aber vom Spiel
  ignoriert (`VAR_MAINMENU_KEY == 0` im geladenen Save). Reproduziert wurde derselbe
  Menue-/Prompt-Pfad ueber `setvar 65 109` + `m`; das F5-Verhalten in einem Save mit
  aktivem Menue-Taste wurde nicht separat gemessen.
- Nach angenommenem "Yes" endet der Prozess mit `SIGSEGV` (`RC=139`) im
  Shutdown/Teardown, nicht im hier geaenderten Prompt-Pfad. Dieser Absturz war schon
  vor dem Fix da (`before_final2` ebenfalls `RC=139`) und wurde nicht repariert.
- Die Cursor-Sichtbarkeit wurde ueber die `CURSORBLIT`-Groesse im Log gemessen, nicht
  per Bildvergleich (der X-Cursor erscheint nicht zuverlaessig im Frame-Grab).
- Der No-Button teilt sich (wie Yes) den internen Control-Index 0; jeder Klick
  schliesst die Rueckfrage, deshalb wurde dieser Altpfad nicht angefasst.
