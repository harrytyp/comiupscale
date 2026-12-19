# COMI #35 – Ursache und Fixvorschlag Cursor-Glitch

Stand 2026-12-19, Rolle coder, Branch `issue35-cursor-ursache` von `origin/main`
= `781348bb`. Kein Fix, kein Build, keine Sichtaufnahme, kein Vision-Gate; nur
Code gelesen und belegt. Issue #35 bleibt OPEN.

Arbeitsstand beim Start: `git status --short` zeigte fremde Aenderungen
`M scripts/setup_build_env.sh`, `?? opencode.json`, `?? run/`; diese wurden
nicht angefasst.

## Kurzantwort (ein Satz)

Der in der frischen Sicht 19.12. sichtbare weisse X-Cursor vor dem ersten
Klick und nach der Rueckkehr ist der regulaere HD-Systemcursor `obj=105`
(`0003_system-cursor-icon_0000.png`, 320x224), der jeden Frame aus dem
HD-Objektpfad gezeichnet wird; von den drei Kandidaten ist nur Kandidat 2 als
Mechanismus teilweise vorhanden (transparentes 1x1-Blank statt Verstecken),
aber durch das unbedingte `showMouse(false/true)` nach jedem HD-Komposit
bereits gedeckt, Kandidaten 1 und 3 treffen nicht zu. Der urspruengliche
Vier-Zeichen-Streifen aus dem Issue wurde durch die bestehende
`istCursor`-Bedingung fuer `img == 105` auf das HD-Asset umgelenkt.

## Code-Stellen des Cursorpfads

| Aufgabe | Stelle | Inhalt |
|---|---|---|
| Cursor-Befehl aus Skript | `scummvm/fork/engines/scumm/script_v8.cpp:641-647` | `SO_CURSOR_IMAGE` ruft `setCursorFromImg(obj, room, idx)` |
| Cursor an/aus | `scummvm/fork/engines/scumm/script_v8.cpp:613-628` | `SO_CURSOR_ON/OFF/SOFT_*` setzt `_cursor.state` |
| Anzeige-Zustand | `scummvm/fork/engines/scumm/scumm.cpp:4286` | `CursorMan.showMouse(_cursor.state > 0)` |
| HD-Cursor-Objekt waehlen | `scummvm/fork/engines/scumm/cursor.cpp:797-872` | v7-Wrapper; `CURSOR_SET`-Log `804`; `istCursor` `821-822` (105, 257, 106..113, Inventar, HD-Asset); Setzen `_hdCursorObject/_hdCursorImage/_hdLastCursorObject` `841-843`; Blank `849-852`; Rueckfall `_hdCursorObject=0` `855-858` |
| Felder | `scummvm/fork/engines/scumm/scumm.h:702-705` | `_hdCursorObject`, `_hdCursorImage`, `_hdCursorRoom`, `_hdLastCursorObject` |
| HD-Textur laden/cachen | `scummvm/fork/engines/scumm/hd_object_manager.cpp:67-69`, `405-465` | Dateiname `%04d_%s_%04d.png`; `getObjectSurface` prueft/faellt auf Cache zurueck und laedt sonst PNG aus `hd/objects` |
| HD-Cursor zeichnen | `scummvm/fork/engines/scumm/gfx.cpp:5984-6035` | `if (_hdCursorObject > 0)`, Zustand fuer 105 aus `_hdCursorImage` `5989-5992`, Flaeche `6000`, Position `hdX=(_mouse.x-hotspotX)*hdW/visW` `6002-6005`, Alpha>=128-Blitt `6023-6027`, Log `CURSOR_HD` `6029-6031` |
| Cursor-Bild pruefen/fallenlassen | `scummvm/fork/engines/scumm/gfx.cpp:5960-5982` | `getObjectSurface` in eigenem Raum (`findObjectRoom`), `CURSOR_HD_DROP` und `_hdCursorObject=0` bei fehlender Flaeche |
| 8-Bit-Fallback | `scummvm/fork/engines/scumm/gfx.cpp:5955-5956`, `1816-1829` | nur `_hdCursorObject == 0`: `hdDrawCursorInto(&_hdComposite, _hdScale, _mouse.x, _mouse.y)`; `ox=(mx-hsx)*k`, `oy=(my-hsy)*k` |
| Skalencache | `scummvm/fork/engines/scumm/gfx.cpp:1868-1871` | Neuaufbau nur bei Hash-/Groessen-/k-Aenderung, nicht beim Maus-Event |
| Backend-Cursor | `scummvm/fork/backends/graphics/surfacesdl/surfacesdl-graphics.cpp:2564-2619`, `2352-2382` | `drawMouse` loggt `CURSORBLIT w/h/hash` und blittet `_mouseSurface`; `blitCursor` setzt `rHotX/Y` und skaliert mit `scaleFactor` |
| SD-Cursor blanken | `scummvm/fork/engines/scumm/cursor.cpp:421-430`; `gfx.cpp:5985` | aktives HD-Cursorobjekt -> `CursorMan.replaceCursor(blank,1,1,0,0,0,true)` statt `showMouse(false)` |
| Redraw nach Komposit | `scummvm/fork/engines/scumm/gfx.cpp:886-894` | `CursorMan.showMouse(false); CursorMan.showMouse(true);` nach jedem `renderHDComposite` (Kommentar Issue #35) |
| Maus-Skalierung | `scummvm/fork/engines/scumm/input.cpp:242-252` | Maus-Event wird bei `_hdScale > 1` durch `_hdScale` geteilt (Spielkoordinaten) |
| Wartecursor Raumwechsel | `scummvm/fork/engines/scumm/gfx.cpp:3548-3563`, `3638-3649` | Sanduhr 257 (320x224) setzen/sofort ausgeben; danach `updateCursor()` bzw. `_hdCursorObject=0`, nicht erst beim naechsten Event |

## Bewertung der drei Kandidaten

### 1. HD-Cursor aus Textur, die erst beim naechsten Event aktualisiert wird

**nein.** Die Cursor-Textur ist nicht an das Maus-Event gebunden:
`setCursorFromImg` wird vom Skriptopcode `SO_CURSOR_IMAGE`
(`script_v8.cpp:641-647`) aufgerufen und setzt `_hdCursorObject` /
`_hdCursorImage` (`cursor.cpp:821-843`). Das HD-Bild wird beim Zeichnen ueber
`HdObjectManager::getObjectSurface` aus `hd/objects` geholt oder aus dem
inhaltlichen Cache geliefert (`hd_object_manager.cpp:405-465`), nicht erst
beim naechsten Eingabe-Event. Der Skalencache haengt am Inhalts-Hash
(`gfx.cpp:1868-1871`), nicht an Events. Die frische Sicht zeigt dasselbe
X-Asset schon in `h00000..h00010` ohne Klick; nach `gmove 140 208` wandert es
nur mit `_mouse` (`gfx.cpp:6002-6005`), das Skript setzt `img=105` bereits
(`cursor.cpp:804` loggt `CURSOR_SET`). Der frueher gemessene Wechsel des
Backend-Hashes `d44230a2` -> `77a0f246` war ein Sub-Schwellen-Farbunterschied
(max. Summe 24), keine Texturaktualisierung.

### 2. Cursor durch transparente Flaeche ersetzt statt versteckt, alter Frame bleibt bis Redraw

**teilweise.** Der Mechanismus ist im Code vorhanden: `updateCursor()`
(`cursor.cpp:426-430`), der v7-Wrapper (`cursor.cpp:849-852`) und
`renderHDComposite` (`gfx.cpp:5985`) ersetzen den Backend-Cursor durch ein
transparentes 1x1-Blank (`byte blank[4] = {0,0,0,0};
CursorMan.replaceCursor(blank, 1, 1, 0, 0, 0, true)`), und der Kommentar in
`gfx.cpp:5985` sagt ausdruecklich `// blank cursor instead of hiding`. Ohne
Redraw bliebe ein alter Backend-Frame stehen. Dieser Rest wird aber bereits
von `drawDirtyScreenParts` nach jedem `renderHDComposite` mit
`CursorMan.showMouse(false); CursorMan.showMouse(true);`
(`gfx.cpp:886-894`, Kommentar Issue #35) weggeraeumt; `showMouse` setzt
`_cursorNeedsRedraw` (`backends/graphics/windowed.h:418-427`) und der
SDL-Backend zeichnet die alten `_mouseLastRect`-Bereiche neu
(`surfacesdl-graphics.cpp:1317-1322`, `2352`, `2367`, `2522-2562`).
Deshalb ist der Mechanismus teilweise wahr, aber nicht die Ursache des
frischen X: das X wandert mit `gmove` und bleibt vor/nach Klick konstant
(`#60`, `CURSOR_HD obj=105` 69/118 Zeilen). Fuer Pfade ohne HD-Komposit
(Hauptmenue/Quit) wird `_hdCursorObject` separat auf 0 gesetzt
(`gfx_gui.cpp:911-915`, `2450-2451`, `1104`, `2723`).

### 3. Cursorposition mit `scale` skaliert, waehrend die Surface noch 8-Bit ist

**nein** fuer den beobachteten X-Pfad. Aktiv ist `_hdCursorObject == 105`; das
gezeichnete Bild ist die 320x224-HD-Flaeche (`gfx.cpp:6000`), die Position
wird mit `(_mouse.x - hotspotX) * hdW / visW` gerechnet (`gfx.cpp:6002-6005`),
waehrend `_mouse` bereits in Spielkoordinaten durch `_hdScale` geteilt wurde
(`input.cpp:242-252`). Die Cursorflaeche von `CursorMan` ist nicht 8-Bit,
sondern Screen-Format mit 32 Bit RGBA (`cursor.cpp:585-590`; alte Messung
`CURSORDATA w=80 h=56 bpp=4`). Der mit `k=_hdScale` skalierte Pfad
`hdDrawCursorInto` (`gfx.cpp:1816-1829`) laeuft nur als Rueckfall, wenn
`_hdCursorObject == 0` (`gfx.cpp:5955-5956`), und skaliert dort bewusst die
SD-Flaeche in den HD-Komposit. Die frische X-Flaeche entspricht dem
HD-Asset `0003_system-cursor-icon_0000.png`, nicht einem 4x-Upscale der
80x56-SD-Surface.

## Was stattdessen die Ursache ist / fehlende Beobachtung

Das X ist kein Fehlerrest, sondern der beabsichtigte HD-Systemcursor obj 105:
`istCursor` akzeptiert 105 (`cursor.cpp:821-822`) und laedt das 320x224-Asset
(`hd_object_manager.cpp:67-69`, `gfx.cpp:5975-5977`, `6000`); der Backend-
Cursor wird absichtlich auf 1x1 geblankt (`cursor.cpp:426-430`,
`gfx.cpp:5984-5985`), weshalb die 8-Bit-Referenz im selben Paar keinen
Cursor zeigt. Der urspruengliche Streifen mit vier Glyphen war die falsche
80x56-SD-Surface und ist mit `a5f24ded` (35b) ueber dieselbe Bedingung auf
das HD-Asset umgestellt. Beobachtung aus `#60` (Raum 29, gleiche X-Flaeche
vor/nach erstem Klick 421 px) stuetzt, dass das X klickunabhaengig ist.

**Fehlende Beobachtung, nicht geraten:** Ein frischer Lauf in Raum 9 mit
einem echten ersten Klick plus Trace von `CURSOR_SET`, `CURSOR_HD`,
`CURSORBLIT` vor und nach dem Klick (und ein Windows-Screenshot), um zu
klaeren, ob auf dem Melder-Rechner das X tatsaechlich verschwindet oder ob
dort ein anderer Cursorzustand (z.B. 80x56-Rueckfall waehrend eines
Raumwechsel-Fensters ohne `_hdBackgroundSurface`) sichtbar ist.

## Fixvorschlag (1–3 Zeilen)

Falls nach Abzug des beabsichtigten X noch ein Restframe aus Kandidat 2
bleibt: in `scummvm/fork/engines/scumm/cursor.cpp:426-430` und
`scummvm/fork/engines/scumm/gfx.cpp:5985` das transparente 1x1-Blank im
bestehenden Guard `_hdCursorObject > 0` durch `CursorMan.showMouse(false)`
ersetzen und beim Rueckfall auf den Nicht-HD-Pfad (`cursor.cpp:431-455`, nach
`_hdCursorObject=0` in `cursor.cpp:855-858` bzw. `gfx.cpp:3643`)
`CursorMan.showMouse(_cursor.state > 0)` wiederherstellen. Kein neuer
`getenv`-Schalter: die Bedingung `_hdCursorObject > 0` existiert bereits
(Guard aus Issue #58); fuer das X selbst ist keine Codeaenderung noetig, es
ist das HD-Asset obj 105 (`cursor.cpp:821-822`, `gfx.cpp:6000`). Naechster
Lauf: Build + frisches Sichtpaar Raum 9 vor/nach erstem Klick und nach
Rueckkehr aus dem Schiff; Zahl bewegt sich bei `CURSORBLIT` (kein
`w=80 h=56` mehr) sowie `CURSOR_HD obj=105` und X-Flaeche vor/nach Klick
(erwartet 0 Pixeldifferenz).

## Score

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`
am 2026-12-19T06:43:44Z:

```
COMI: 7 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien
```

0 Codeaenderungen, `git diff --check` rc 0, Issue #35 OPEN.
