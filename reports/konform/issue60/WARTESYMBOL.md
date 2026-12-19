# Issue #60 Teil 9: 4-Streifen-Block waehrend WAITCURSOR im HD-Pfad (Rolle coder)

Stand 2026-12-19, Branch `fix60-wartesymbol` auf `origin/main` = `df247c31`.
Nur Quelltext in `scummvm/fork/engines/scumm/` plus dieser Bericht; kein Build,
kein Emulator-/Sichtlauf, kein neuer `getenv`-Schalter, keine Asset-Aenderung,
kein Push/Merge/Tag, Issue #60 bleibt **OFFEN**.

## Ausgangslage

- `reports/konform/issue60/DISPLAY.md` (main `0b2c0e89`) und Teil 8
  (`11271dfe`, Branch `nur`, noch nicht auf main): Der Block erscheint in
  `f0068..f0076` (30->29) bzw. `f0160..f0161` (29->30), Box
  `(240,180)-(399,299)` = 160x120 im 640x480-Aufnahmebild (entspricht
  640x480 logisch bei 2560x1920-Schirm), gleichzeitig mit `WAITCURSOR an`
  (t=13272/16304 ms) und `CURSORBLIT w=320 h=224` (Hash `78dbe892`,
  t=13276/16308 ms). Kein 8-Bit-/HD-Dump enthaelt den Block.
- Gemessene Geometrie: 640x480 logisch = 160x120 im Root-Bild bzw. 256x192 im
  fenstergeschnittenen 640x480-Beleg; vier Senkrechtstreifen, Stundenglas in der
  Mitte; die uebrige Flaeche ist der alte Raum-30-HD-Stand.
- `grep -c 'getenv' scummvm/fork/engines/scumm/gfx.cpp` vorher: **21**, nachher:
  **21**; kein neuer Literalname, kein neues `-D`.

## Ursache (Datei:Zeile)

Der 4-Streifen-Block ist **CLUT8-Bildinhalt des 8-Bit-Virtscreens, der als
RGBA32 nach `_screen` kopiert wird**:

1. Im HD-Pfad setzt `scumm.cpp:1594-1602` den Systemschirm per
   `_system->initSize(hdW=2560, hdH=1920, &rgbaFmt)` auf **RGBA32**
   (`_outputPixelFormat` 4 Byte, Log `HD: init at 2560x1920 fmt=32`). Die
   VirtScreens bleiben COMI-typisch **CLUT8** (`gfx.cpp:700-705`, Pitch 640+8).
2. `drawDirtyScreenParts()` (`gfx.cpp:861-868`) ruft vor `renderHDComposite()`
   `updateDirtyScreen(kMainVirtScreen)` bzw. `drawStripToScreen()`
   (`gfx.cpp:832-885`, `gfx.cpp:972-1029`).
3. `drawStripToScreen()` uebergibt am Ende die rohen CLUT8-Bytes an
   `_system->copyRectToScreen(src, pitch, x, y, width, height)`
   (`gfx.cpp:1212`). SurfaceSDL kopiert in
   `backends/graphics/surfacesdl/surfacesdl-graphics.cpp:1706-1738` aber
   `w * _screenFormat.bytesPerPixel` = `w * 4` Bytes je Zeile
   (`:1734`). Damit werden 2560 Bytes/Zeile aus dem 640 Byte breiten
   CLUT8-Streifen als 640 RGBA-Pixel gedeutet und in die linke obere
   **640x480-Flaeche** von `_screen` geschrieben. Die Palette/Indizes
   (0..255 als R/G/B/A-Bytes) ergeben das senkrecht gestreifte Farbrauschen;
   die `_screen`-Flaeche ausserhalb bleibt der alte HD-Stand.
4. Dieser falsche Zwischenstand waere normalerweise unsichtbar, weil
   `renderHDComposite()` am Ende (Schritt 3, `gfx.cpp:6206-6216`) den ganzen
   Schirm mit `_hdComposite` ueberschreibt. Beim Raumeintritt steht aber im
   WAITCURSOR-Block (`gfx.cpp:3547-3562`) ein sofortiges
   `_system->updateScreen()` (`gfx.cpp:3561`), **bevor** Schritt 3 laeuft.
   Dieses update praesentiert den korrupten CLUT8-als-RGBA-Block plus das
   Wartesymbol, das `drawMouse()` (`surfacesdl-graphics.cpp:2617`) darueber
   legt. Nur im HD-Pfad ist `_screen` RGBA32; in 8 Bit stimmen Quell- und
   Zielformat, deshalb fehlt der Block in allen 8-Bit-/HD-Dumps.
5. Der `_hdScale`-Pfad zeichnet das Wartesymbol (320x224, `gfx.cpp:3555`) als
   Systemcursor; das Stundenglas selbst ist also korrekt und bleibt.

## Aenderung (Datei:Zeile, eine Funktion)

`scummvm/fork/engines/scumm/gfx.cpp:1206-1226`, Funktion
`ScummEngine::drawStripToScreen()`:

- Die abschliessende `_system->copyRectToScreen(src, pitch, ...)`-Kopie des
  8-Bit-Streifens wird uebersprungen, wenn im selben Bild `renderHDComposite()`
  den Schirm ohnehin vollstaendig aus `_hdComposite` ueberschreibt. Die
  Bedingung ist exakt die Render-Bedingung aus `drawDirtyScreenParts()`
  (`gfx.cpp:879`): `_hdScale > 1 && _hdBackgroundSurface.getPixels() &&
  (hdLayerUiOverHd() || (!_mainMenuIsActive && !_comiQuitMenuIsOpen))`,
  zusaetzlich `!isSmushActive()` fuer den fruehen SMUSH-Return in
  `renderHDComposite()` (`gfx.cpp:2577/2759`).
- Dadurch bleibt `_screen` bis Schritt 3 der letzte gueltige HD-Stand des
  vorigen Bildes; das sofortige `updateScreen()` beim WAITCURSOR zeigt diesen
  sauberen Stand plus Stundenglas statt des CLUT8-als-RGBA-Blocks.
- Menue-/Quit-Pfad (#65, `renderHDComposite` wird ausgelassen) und SMUSH
  bleiben unveraendert (Kopie laeuft dort weiter). Kein Umbau, keine
  Format-/Palettenaenderung, kein Schalter, keine Aenderung an `hd/` oder
  Assets.

## Pruefzeilen fuer die Build-Lane

1. Build: `make -j1` (bzw. vorhandener Wrapper `build-lane.sh`) -> rc 0.
2. Regression: `harness/regress.py` -> Exit 0, keine neue Regression.
3. Display-Lauf 30 fps ueber Raumwechsel 30->29->30
   (`reports/konform/issue60/run_display.sh` bzw. gleicher Ablauf wie Teil 8):
   - 0 Block-Frames (keine 160x120-Box in `(240,180)-(399,299)`); vorher
     9 Frames 30->29 und 2 Frames 29->30.
   - `WAITCURSOR an` / `WAITCURSOR aus` weiterhin vorhanden (je 3: Boot/30,
     30->29, 29->30) und `CURSORBLIT w=320 h=224` (Hash `78dbe892`) weiterhin
     vorhanden (2, an beiden Raumwechseln; Zeitpunkte wie bisher ~13276 ms und
     ~16308 ms).
4. Falls Dump-Paar verlangt (Build-Lane fuehrt die Aufnahme aus, Coder baut und
   emuliert nicht):
   ```
   SICHT_OUT="$PWD/reports/sicht/60-wartesymbol" bash /opt/data/projects/comi-hd/autopilot/sicht.sh 60 29
   ```
   Fenster: `0,0,320,240`; Frage: `Ist im rechten HD-Bild oben links in einem
   senkrecht gestreiften Bereich ein Stundenglas-Wartesymbol sichtbar?`
   Gate:
   ```
   /opt/data/local/comi-hd-repo/venv/bin/python3 harness/vision_gate.py gate \
     --issue 60 --raum 29 --fenster 0,0,320,240 \
     --frage "Ist im rechten HD-Bild oben links in einem senkrecht gestreiften Bereich ein Stundenglas-Wartesymbol sichtbar?"
   ```
   Exit 2 (Rate-Limit) ist ein gueltiges Ergebnis und wird nicht korrigiert.

## Score-Zeile

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`
am 2026-12-19T10:55:37Z:

```
COMI: 8 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien
```

## Status

- Fix implementiert und committet; Build/Regress/Display-Lauf stehen fuer die
  Build-Lane aus (Rolle coder: kein Build, kein Emulator-/Sichtlauf).
- Issue #60 bleibt OFFEN; kein Push, kein Merge, kein Tag.
