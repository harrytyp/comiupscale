# Befund 48f - Cursor-Positionssprung in Dialogoptionen und im Auswahl-Screen

Lane: `comi-c`, Branch `fix/lane-c48f`, Basis `origin/main` = `06974d2b`.
Kein Push, kein Merge, kein Issue-Kommentar, kein Schliessen. **Kein Codefix.**

## Kurzantwort

Der Cursor wird in diesen Zustaenden **zweimal gezeichnet**: einmal als HD-Cursor im
HD-Komposit (`gfx.cpp:5238` bzw. bei `_hdCursorObject==0` `gfx.cpp:5209`) und einmal als
System-/Backend-Cursor (`surfacesdl-graphics.cpp`, Software-Blitting). Im Auswahl-Screen
(Raum 87) ist `_hdCursorObject` **nicht 0, sondern 105**; der Systemcursor wird beim
HD-Zeichnen zwar auf 1x1 geblankt (`gfx.cpp:5239`), aber das Spiel setzt ihn **nach** dem
Komposit wieder (`setCursorFromImg` -> `useBompCursor` -> `updateCursor` ->
`CursorMan.replaceCursor` -> erzwungenes `updateScreen`, `cursor.cpp:852-853`). Gemessen:
79 sichtbare Systemcursor-Blitze (80x56) neben 80 Blank-Blitzen (1x1) in 80 Bildern.

Die beiden Wege liefern unterschiedliche Rechtecke: HD 320x224 (4x), System 80x56 (1x),
und durch die Ganzzahl-Division der Maus (`_mouse = event/4`) liegt der System-Hotspot
bis zu 3 virtuelle Pixel neben dem HD-Hotspot. In der Text-/Checkbox-Flaeche des
Auswahl-Screens setzt das Spiel den Cursor nur 4-mal in 80 Bildern -> dort bleibt der
Systemcursor geblankt, kein Flimmern. Das reproduziert die Meldergrenze exakt.

## 1. Frage

Zeichnet der Fork in Dialog-Optionen und im Schwierigkeits-/Options-Screen den Cursor
zweimal an zwei leicht verschiedenen Stellen, oder rechnet nur ein Pfad die Position
anders (Rundung, Hotspot-Offset, Skalierung)?

## 2. Methode

HD ist in diesem Build `_hdScale=4` (640x480 -> 2560x1920), nicht 2:
`F=0 hdgeom: scale=4 ... room=640x480 comp=2560x1920`. Gemessen wird in Raum 87
(Schwierigkeits-/Titelauswahl, `ROOM CHANGE: entering room 87`) ohne Klick, mit
festgehaltener Maus per `HD_MOUSE_AT` (warp in virtuelle HD-Koordinaten), 80 Bilder,
`HD_TRACE_CURSOR_RGB=1`. Das Fenster ist 2560x1920. Fuer hohe Aufloesungen setzt
`SurfaceSdlGraphicsManager::initSize` den Default-Scaler auf
`max(1, (scale_factor*320)/w)` (`surfacesdl-graphics.cpp:829-846`), hier also 1; der
Systemcursor wird mit `scaleFactor=1` geblittet (Originalflaeche 80x56).

Drei Laeufe:

| Lauf | `HD_MOUSE_AT` (virtuell) | `mpos` (Spiel) | `CURSOR_SET img=105` | Systemblit 80x56 | Blankblit 1x1 | letztes `CURSOR_TRACE`-Rechteck |
|---|---|---:|---:|---:|---:|---|
| `f48f_aussen` | 240,140 | 60,35 | 82 | **79** | 80 | `(104,40,320x224)` |
| `f48f_aussen_offset` | 242,141 | 60,35 | 82 | **79** | 80 | `(104,40,320x224)` |
| `f48f_innen` | 1202,861 | 300,215 | 4 | **1** | 80 | `(1064,760,320x224)` |

`aussen` liegt ausserhalb des Menueblocks (Text/Checkboxen), `innen` mitten darin
(Menueblock in Raum 87: x 119..624, y 99..282, siehe `BEFUND_42.md`). Ergebnis:
aussen wird der Systemcursor in fast jedem Bild neu gesetzt und gezeichnet, innen nur
einmal. Das ist genau die vom Melder genannte Ausnahme "except for text and checkboxes area".

## 3. Belegkette

### 3.1 Welcher Cursorzustand liegt in Raum 87 vor?

`setCursorFromImg` erkennt `img=105` als Cursor und setzt `_hdCursorObject = img`
(`cursor.cpp:832-834`); nur unbekannte Bilder setzen `_hdCursorObject = 0`
(`cursor.cpp:838`). Der Lauf zeigt beides im Log:

```
F=0 CURSOR_SET img=105 room=3 idx=1 mouse=(104,56)
F=74 CURSOR_SET img=105 room=3 idx=1 mouse=(60,35)
F=79 CURSOR_SET img=105 room=3 idx=1 mouse=(60,35)
CURSOR_ITEM obj=105 room=3 img=1 pos=(60,35)
```

Also **`_hdCursorObject = 105`**, nicht 0. Der HD-Zweig zeichnet den Cursor als
HD-Objekt (`gfx.cpp:5238-5260`, Log `CURSOR_HD obj=105 ... hdPos=(104,40) sz=(320x224)`).
Der `_hdCursorObject==0`-Zweig (`gfx.cpp:5209-5210`, `hdDrawCursorInto`, Formel
`ox=(mx-hsx)*k`, `gfx.cpp:1559-1560`) laeuft hier **nicht**.

### 3.2 Warum der Systemcursor trotz Blanken sichtbar bleibt

1. Beim HD-Zeichnen blankt der Fork den Systemcursor auf 1x1:
   `byte blank[4]={0,0,0,0}; CursorMan.replaceCursor(blank,1,1,...)` in
   `gfx.cpp:5239` (innerhalb `if (_hdCursorObject > 0)` ab `gfx.cpp:5238`).
2. Direkt danach schaltet `drawDirtyScreenParts` den Cursor neu scharf:
   `CursorMan.showMouse(false); CursorMan.showMouse(true);` (`gfx.cpp:617-619`).
   Das zeichnet in diesem Moment den 1x1-Blankcursor (gemessen `CURSORBLIT ... w=1 h=1`).
3. Das Spiel setzt den Cursor im selben Frame **nach** dem Komposit erneut:
   COMI ruft `setCursorFromImg(105)`; das geht ueber `useBompCursor`
   (`cursor.cpp:901`) und `updateCursor` (`cursor.cpp:928`), das mit
   `CursorMan.replaceCursor` wieder die 80x56-SD-Flaeche setzt (`cursor.cpp:421-443`).
4. Fuer `img=105` ist die Bedingung `!(version==8 && img>105 && img<=274)` wahr,
   also folgt `_system->updateScreen()` (`cursor.cpp:852-853`). Dieser Aufruf
   zeichnet den 80x56-Systemcursor **ueber** das bereits fertige HD-Komposit.
5. Das Backend blittet ihn sichtbar: `drawMouse` kehrt nur bei unsichtbarem Cursor
   zurueck (`surfacesdl-graphics.cpp:2564-2578`), der `CURSORBLIT`-Log steht hinter
   dieser Pruefung; geblittet wird in `surfacesdl-graphics.cpp:2617`.

Messfolge: abwechselnd `w=1 h=1` und `w=80 h=56`, jeweils ein Paar pro Bild; der
80x56-Blit ist der letzte und damit sichtbar. Ausschnitt (vollstaendig in
`reports/konform/issue48/f/results/aussen_ausschnitt.txt`):

```
CURSORBLIT 1 t=3231 w=1 h=1 ...
CURSORBLIT 2 t=3239 w=80 h=56 ...
CURSORBLIT 3 t=3325 w=1 h=1 ...
CURSORBLIT 4 t=3333 w=80 h=56 ...
```

Innen (Lauf `f48f_innen`) gibt es dagegen nur einen einzigen 80x56-Blit in 80 Bildern;
der Blankcursor bleibt stehen.

### 3.3 Rechnen beide Pfade die Position anders?

Ja, um die Ganzzahl-Division der Maus und die Skalierung.

- Engine: `_mouse.x = event.mouse.x; _mouse.x /= _hdScale;` (`input.cpp:242,250`),
  also Abschneiden auf das 4er-Raster (bei `_hdScale=4`).
- HD-Komposit (Objekt 105): `hdX=(_mouse.x-_cursor.hotspotX)*hdW/visW` und analog y
  (`gfx.cpp:5256-5260`), Hotspot `(34,25)` laut `CURSOR_HD`-Log. Der HD-Hotspot liegt
  damit bei `_mouse.x*4` (bzw. `hdX + 34*4`).
- Backend: `warpMouse` setzt das Fensterziel aus den virtuellen Koordinaten
  (`windowed.h:435-450`); bei Fenster = virtuell (2560x1920) ist das Ziel die rohe
  Pointerposition. `blitCursor` skaliert mit `_videoMode.scaleFactor` (hier 1, siehe
  `surfacesdl-graphics.cpp:829-846`) und setzt
  `rHotX=hotX*scaleFactor` (`surfacesdl-graphics.cpp:2375,2381`), `drawMouse` setzt
  `dst.x=_mouseNextRect.x` und multipliziert mit `scaleFactor`
  (`surfacesdl-graphics.cpp:2599-2608`). Mit `scaleFactor=1` liegt der System-Hotspot
  auf der rohen Pointerposition.

Zahlenbeispiel `HD_MOUSE_AT=242,141` (Lauf `f48f_aussen_offset`):

```
rohe virtuelle Position   = (242,141)
_mouse (input.cpp:250)    = (242/4, 141/4) = (60,35)   [gemessen]
HD-Rechteck               = ((60-34)*4, (35-25)*4) = (104,40)
HD-Hotspot                = 104 + 34*4 = 240 ; 40 + 25*4 = 140
System-Hotspot (raw)      = (242,141)
Delta Hotspot             = (2,1) virtuelle Pixel = (0,5 ; 0,25) Spielpixel
HD-Bild 320x224 (4x)  vs. Systembild 80x56 (1x)
```

Bei `HD_MOUSE_AT=240,140` (exaktes 4er-Vielfaches) ist das Hotspot-Delta 0; es bleibt
die Groessendifferenz 320x224 gegen 80x56. Beides zusammen ergibt einen kleinen,
je nach Rohposition um 0..3 Pixel versetzten zweiten Cursor.

### 3.4 Dialog-Zustand

Mit den vorhandenen Spielstaenden war kein aktiver Dialog-Options-Zustand erreichbar
(siehe Grenzen). Die statische Kette ist aber dieselbe:

- Bleibt im Dialog `_hdCursorObject = 105`, greift exakt der gemessene Fall aus 3.2
  (Blank beim HD-Zeichnen, danach erneutes `setCursorFromImg`/`updateScreen`).
- Wird ein nicht erkanntes Cursorbild gesetzt, macht `cursor.cpp:838`
  `_hdCursorObject=0`. Dann zeichnet `hdDrawCursorInto` den Cursor in den Komposit
  (`gfx.cpp:5209-5210`, `gfx.cpp:1559-1560`); der Systemcursor wird in diesem Zweig
  **gar nicht** geblankt, weil das Blanken nur in `if (_hdCursorObject > 0)` steht
  (`gfx.cpp:5238-5239`). Doppelzeichnung ist dann nicht an das erneute Setzen gebunden.

In beiden Faellen werden HD-Kompositcursor und Systemcursor gleichzeitig gezeichnet.

## 4. Urteil

**Die Ursache ist die Doppelzeichnung, nicht nur eine abweichende Rundung.** In den
betroffenen Zustaenden (Auswahl-Screen gemessen; Dialog statisch) liegt neben dem
HD-Kompositcursor ein zweiter, vom Backend gezeichneter Systemcursor. Die Positionen
weichen durch die Skalierung (HD 4x, System 1x) und durch das Abschneiden der Maus auf
das Spielpixelraster um bis zu 3 virtuelle Pixel ab. Die Meldergrenze "ausser Text und
Checkboxen" entspricht dem gemessenen Unterschied: dort setzt das Spiel den Cursor nur
einmal, ausserhalb fast jedes Bild.

Kein Fix in diesem Lauf: Der Auftrag ist die Zuordnung, und ein sauberer Fix muesste das
Zusammenspiel von `gfx.cpp` (Blanken), `cursor.cpp` (erzwungenes `updateScreen` nach dem
Render) und dem Backend-Cursor aendern, nicht nur eine Zeile im Cursorpfad. Der Diff
waere nicht klein und nicht durch diese Messung abgesichert. **Code unveraendert.**

## 5. Grenzen und offene Punkte

- **Dialog-Options-Zustand nicht erreicht.** Geprueft: `reports/konform/issue47j/saves/comi.s14`,
  `reports/konform/issue54/saves/comi.s16`, `reports/konform/issue47i/saves/comi.s16`
  und die Release-Slots `comi.s00`..`comi.s09` (Lauf `reports/konform/issue48/f/slotprobe/`).
  Alle enden mit `CURSOR_SET img=105`; keiner zeigt einen Dialog. Klicks und die
  Talk-Taste im Raum 9 starteten keinen Dialog. Die Aussage zum Dialog ist daher
  statische Kette, keine Messung.
- Es wurde kein Fenster-Screenshot ausgewertet; Beleg fuer die Doppelzeichnung sind die
  `CURSORBLIT`-Zeilen des Backends (nur bei sichtbarem Cursor geschrieben) und die
  `CURSOR_TRACE`/`CURSOR_HD`-Zeilen des Komposits. Eine Pixelvermessung beider Cursor im
  selben Fensterbild steht aus.
- Nur Raum 87 (Linux/X11, Surface-SDL, `build-x11`). Windows-/OpenGL-Release nicht gemessen;
  dort skaliert `opengl-graphics.cpp` den Hotspot zusaetzlich (`opengl-graphics.cpp:1317-1323`),
  das kann den Versatz vergroessern, ist hier aber nicht belegt.

## 6. Reproduktion (alle Befehle in diesem Lauf ausgefuehrt)

```
# 1) Auswahl-Screen, Maus ausserhalb des Text-/Checkbox-Blocks:
bash reports/konform/issue48/f/run_room87_at.sh f48f_aussen 240 140 80
#   -> CURSOR_SET img=105: 82 | Blits: 80x w=1 h=1, 79x w=80 h=56
#   -> mpos=(60,35), CURSOR_TRACE rect=(104,40,320x224)

# 2) Derselbe Zustand, Rohposition nicht auf dem 4er-Raster:
bash reports/konform/issue48/f/run_room87_at.sh f48f_aussen_offset 242 141 80
#   -> mpos=(60,35) (242/4,141/4), gleiche Blit-Zahlen; Delta Hotspot=(2,1)

# 3) Text-/Checkbox-Bereich (Gegenprobe):
bash reports/konform/issue48/f/run_room87_at.sh f48f_innen 1202 861 80
#   -> CURSOR_SET img=105: 4 | Blits: 80x w=1 h=1, 1x w=80 h=56

# 4) Kurzberichte erzeugen:
bash reports/konform/issue48/f/extract_result.sh f48f_aussen 240 140 80
bash reports/konform/issue48/f/extract_result.sh f48f_aussen_offset 242 141 80
bash reports/konform/issue48/f/extract_result.sh f48f_innen 1202 861 80

# 5) Save-Slots auf Dialog pruefen:
bash reports/konform/issue48/f/probe_saves.sh \
  > reports/konform/issue48/f/slotprobe/ergebnis.txt 2>&1
grep 'slot=' reports/konform/issue48/f/slotprobe/ergebnis.txt

# 6) HD-Skalierung des Laufs:
grep 'hdgeom' reports/konform/issue48/f/f48f_aussen/hd_state.log | head -1
#   -> F=0 hdgeom: scale=4 ... room=640x480 comp=2560x1920
```

Rohdaten der Laeufe liegen unter `reports/konform/issue48/f/<tag>/` (nicht committet:
grosse PPM-Folgen), die geprueften Kennzahlen unter
`reports/konform/issue48/f/results/`.
