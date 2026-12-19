# Issue #60 Teil 7: Display-/Present-Ebene beim Raumwechsel (Rolle coder)

Stand 2026-12-19, Branch `sicht60-display`. Kein Code-, Schalter- oder Asset-
Eingriff, kein Build, kein Emulator-/Headless-Lauf, kein neues Sichtpaar.
Issue #60 bleibt OPEN.

## Ergebnis in einem Satz

Der 4-Streifen-Block ist in der vorhandenen Display-Aufnahme sichtbar (Frame
`f0062` des 30-fps-Laufs, `reports/sicht/60/zwischen_f0062.png`, Block
`(0,0)-(255,191)` = 256x192 = 49.152 px, vier Senkrechtstreifen zu je rund
64x192 = 12.288 px mit Stunden­glas-Symbol); er entsteht im Present-Pfad, weil
waehrend `renderHDComposite()` das Wartesymbol per `_system->updateScreen()`
(`gfx.cpp:3561`) ausgegeben wird, **bevor** der neue Komposit per
`_system->copyRectToScreen()` (`gfx.cpp:6214`) in `_screen` geschrieben wird,
und SurfaceSDL dabei den alten `_screen`-Puffer plus Cursor (`drawMouse()`)
presentiert.

## 1. Gelesene Display-Belege

| Beleg | Inhalt |
|---|---|
| `reports/konform/issue60/run_display.sh` | 30-fps-X11-Aufnahme (`ffmpeg x11grab`, 2560x1920) eines Laufs `boot-param=30` mit FIFO `room 29`, dann `room 30`; Nimmt `display/cap.mkv` auf. |
| `reports/konform/issue60/display/run.log` | Belegt die HD-Laeufe `room 30` (Start), `room 29` (`ROOM 29 queued for frame ...`, `HD: loaded bg for room 29`), danach `room 30` (`HD: loaded bg for room 30`); `CURSORBLIT` waehrend des Wechsels u.a. `w=320 h=224 hash=78dbe892` (Wartesymbol) und `w=1 h=1 hash=4b95f515`. |
| `reports/konform/issue60/verify_60.txt`, Abschnitt 5 | 301 Display-Frames `display/frames/f0000..f0300` (640x480, 30 fps); groesste Spruenge `f0072->f0073` und `f0168->f0169`; gehaltenes Zwischenbild `f0062..f0072` (11 Frames) bzw. `f0163..f0168` (6 Frames). |
| `reports/sicht/60/zwischen_f0062.png` | Einziger versionierter Display-Frame (`f0062`, 640x480 RGB) aus diesem Lauf; `cap.mkv` und `display/frames/` selbst sind nicht versioniert. |
| `reports/konform/issue60/SCREENSHOTS.md` | Melder-Screenshot `glitch1.jpg` zeigt denselben Block oben links `(0,0)-(322,243)` aus vier etwa 80 px breiten Streifen mit schwarzen Trennlinien. |

Hinweis: Die Rohaufnahme `display/cap.mkv` und die Frame-Serie
`display/frames/` liegen nicht im Branch/Worktree (nur die Logs und der
ausgewaehlte Frame `zwischen_f0062.png`). Daher wurde `f0062` direkt
nachgemessen; `f0063..f0072` sind aus `verify_60.txt` als gleicher
gehaltener Zustand belegt, aber hier nicht pixelweise nachgemessen.

## 2. Messung am vorhandenen Display-Frame `f0062`

Datei: `reports/sicht/60/zwischen_f0062.png` (640x480, RGB), Frame **f0062**
des Display-Laufs (30 fps).

- Block: `(0,0)-(255,191)` = **256x192 = 49.152 Pixel** (Top-Left-Quadrant
  eines 320x240-Ausschnitts, skaliert auf die 640x480-Aufnahme).
- Vier senkrechte Streifen zu je **64x192 = 12.288 Pixel**; dunkle
  Trennspalte u.a. bei `x=64` (Spalte komplett schwarz, Mittelwert 0,0).
- Im Block steht das Stunden-Glas-/Wartesymbol (`0003_system-wait-icon`,
  Raum 3) zentriert; seine Umgebung ist der 4-Streifen-Bildmuell.
- Rechte Kante: Spalten-Differenz bricht bei `x=255/256` von 149 auf 42–55;
  Unterkante: Zeilen-Differenz bricht bei `y=191/192` von 157 auf 9–13.
- Damit ist der Block in mindestens einem Frame der Display-Aufnahme
  sichtbar (**f0062**, 49.152 px). Die in `BEFUND_60.md`/`verify_60.txt`
  genannten Folge-Frames `f0063..f0072` zeigen denselben gehaltenen Zustand
  (11 Frames, ca. 0,37 s bei 30 fps).

Die HD-/8-Bit-Dump-Serien (`reports/sicht/60-zwischen`, `60-raster`,
`60-x-serie`) enthalten diesen Block in keinem Frame; er ist also ein
Display-/Overlay-/Present-Phänomen und kein Teil des HD-Komposits oder der
8-Bit-Referenz.

## 3. Codestelle im Present-/Flip-/Surface-Pfad

Der Raumwechsel wird in `scummLoop` per `startScene()` ausgefuehrt
(`scumm.cpp:4223`), danach laeuft `renderHDComposite()` (`gfx.cpp:2481`)
innerhalb von `drawDirtyScreenParts()` (`gfx.cpp:885`).

| Schritt | Datei:Zeile | Was passiert |
|---|---|---|
| Wartesymbol waehrend des Raumeintritts | `scummvm/fork/engines/scumm/gfx.cpp:3547-3562` | `waitSurf = getObjectSurface(257,3,0)` (320x224 RGBA, Asset `hd/objects/0003_system-wait-icon_0000.png`), `CursorMan.replaceCursor(*waitSurf, w/2, h/2, 0, true)` in `:3555`. |
| Sofortige Ausgabe **vor** dem neuen Komposit | `scummvm/fork/engines/scumm/gfx.cpp:3561` | `_system->updateScreen()` mitten in `renderHDComposite()`, noch vor Schritt 3. |
| Neues HD-Bild geht erst spaeter in `_screen` | `scummvm/fork/engines/scumm/gfx.cpp:6206-6216` | `_system->copyRectToScreen(_hdComposite.getPixels(), ..., 0, 0, copyW, copyH)` erst in `:6214`; bis dahin enthaelt `_screen` den alten Puffer. |
| SurfaceSDL nutzt `_screen` als Quelle | `scummvm/fork/backends/graphics/surfacesdl/surfacesdl-graphics.cpp:1301-1303` | `origSurf = _screen; srcSurf = _tmpscreen; width/height = screenWidth/screenHeight` in `internUpdateScreen()`. |
| Blit/Skalierung auf `_hwScreen` | `surfacesdl-graphics.cpp:1378-1385`, `:1441-1446` | Blittet `origSurf` in `srcSurf`, skaliert in `_hwScreen`; Cursor wird danach in `drawMouse()` (`:1471`) gezeichnet. |
| Present/Flip | `surfacesdl-graphics.cpp:1191-1200`, `:1566-1572`, `:1589-1594` | `updateScreen()` -> `SDL_UpdateRects` (`:1200`), `updateScreen(...)`+`doPresent` (`:1567-1571`), danach `SDL_RenderPresent(_renderer)` (`:1590`) bzw. `SDL_Flip(_hwScreen)` (`:1594`). |
| Cursor-Overlay auf den alten Puffer | `surfacesdl-graphics.cpp:2564-2618` | `drawMouse()` blittet `_mouseSurface` per `SDL_BlitSurface` in `:2617` auf `_hwScreen`. Das Wartesymbol wird so als Overlay auf dem noch nicht aktualisierten `_screen`-Bild gezeigt; `setMouseCursor()` (`:2124-2353`) und `CursorManager::replaceCursor()` (`graphics/cursorman.cpp:195-238`) reichen die 320x224-RGBA-Flaeche durch. |
| Neuer Frame wird erst danach kopiert | `gfx.cpp:6214` -> `copyRectToScreen()` `surfacesdl-graphics.cpp:1706-1722` | Schreibt `_hdComposite` nach `_screen` und markiert das Rechteck dirty (`addDirtyRect`); erst der naechste `updateScreen()` presentiert den neuen Raum. |

**Kernaussage zur Codestelle:** Der Present-Pfad zeigt beim Raumwechsel den
alten Puffer weiter, weil `gfx.cpp:3561` (`_system->updateScreen()`) bereits
presentiert, bevor `gfx.cpp:6214` (`_system->copyRectToScreen()`) das neue
Komposit in `_screen` legt; SurfaceSDL presentiert in
`surfacesdl-graphics.cpp:1301-1303`/`:1566-1594` genau diesen noch alten
`_screen`, und `drawMouse()` (`:2617`) legt das Wartesymbol darueber. Das
erklaert den 256x192-Block samt Stunden­glas im Display-Frame `f0062` und
warum kein HD-/8-Bit-Dump ihn enthaelt.

## 4. Nicht gemacht / offene Messstelle

- Kein frischer Lauf (`sicht.sh`, Emulator, ffmpeg-Aufnahme) und kein neues
  Sichtpaar/Vision-Gate: Rolle coder darf keine Emulator-/Headless-Laeufe
  ausfuehren. `reports/sicht/60-display/` wurde daher nicht angelegt.
- Offene Messstelle fuer den Builder: frischer 30-fps-Display-Lauf
  (`run_display.sh` oder `sicht.sh` mit `SICHT_OUT=reports/sicht/60-display`)
  auf aktuellem Binary, zusaetzlich `HD_CURSOR_BLIT_DUMP=<dir>` und
  `HD_TRACE_ARM=1 HD_STATE_LOG=1`, um zu belegen, ob `f0062`-Block und
  `CURSORBLIT w=320 h=224` zeitgleich zum `WAITCURSOR an`-Log stehen und ob
  ein Gate auf das Wartesymbol/Fenster `0,0,320,240` das `ja` liefert.
- Keine Aenderung an Code, Schaltern, `hd/`, `state.json` oder Assets; keine
  fremden Dateien angefasst.
