# Issue #60 Teil 11: Windows-OpenGL-Pfad und die gepunkteten Rasterflaechen — Kandidat im Cursor-Pfad, Textur-/Framebuffer-Pfad ausgeschlossen

Stand 2026-12-19, Rolle coder, Branch `analyse60-opengl` von `origin/main`
(`5d57f3f7`). Kein Build, kein Emulator-/Sichtlauf, kein Code-/Schalter-/Asset-
Eingriff, kein Push/Merge/Tag, keine Issue-Kommentare; Issue #60 bleibt OPEN.
Rohwerte/Rechnungen nur in Scratch, im Branch nur dieser Bericht.

## Ausgangslage

- `reports/konform/issue60/RASTER4K.md` hat auf Linux/X11 (SurfaceSDL,
  `--opengl-mode=none`) den 4-Streifen-Block `(0,0)-(319,239)` reproduziert,
  die gepunkteten Rasterflaechen `g1` `(0,874)-(629,957)` und `g2`
  `(276,577)-(899,953)` (auf 1280x960) aber in 600 30-fps-Slots nicht
  (Positivkontrolle an den Screenshots 0,713/0,751).
- Der Melder nutzt den Windows-OpenGL-Pfad: `OSystem_Win32::
  getDefaultGraphicsManager()` liefert `GraphicsManagerOpenGL`
  (`backends/platform/sdl/win32/win32.cpp:146-150`, unter `USE_OPENGL`);
  `OSystem_SDL::createGraphicsManager` erzeugt dann
  `OpenGLSdlGraphicsManager` (`backends/platform/sdl/sdl.cpp:962-975`).
  Die Linux-Lane konnte diesen Renderer nicht ausfuehren.

## Ergebnis in einem Satz

Der Textur-, Upload- und Framebuffer-Teil des OpenGL-Pfads kann ein
periodisches Punkt-/Kachel-/Scanline-Muster wie `g1`/`g2` nicht erzeugen
(Ausschluss unten); **ein konkreter Kandidat** sitzt dagegen im
OpenGL-Cursor-Pfad: das 320x224-RGBA-Wartesymbol wird in
`setMouseCursor` pauschal zu CLUT8 erklaert, als Palettenindizes hochgeladen
und zusaetzlich um `gameScreenWidth/640 = 4` vergroessert
(`opengl-graphics.cpp:1099-1104,1186-1191,1317-1324`). Das ergibt im
2560x1920-HD-Komposit eine 1280x896-Flaeche (im 1280x960-Referenzbild
640x448), die zu den gemeldeten Rasterrechtecken passt. Das ist ein aus Code
und Geometrie abgeleiteter **Kandidat**, kein am Windows-Lauf verifizierter
Befund.

## 1. Gepruefter Kandidat: RGBA-Wartesymbol wird als CLUT8-Cursor behandelt

Ablauf beim Raumeintritt:

1. **Wartesymbol setzen:** `engines/scumm/gfx.cpp:3550-3561` holt
   `getObjectSurface(257, 3, 0)` (320x224), ruft
   `CursorMan.replaceCursor(*waitSurf, w/2, h/2, 0, true)` mit
   `dontScale=true` und sofort `_system->updateScreen()`.
2. **Format des Assets:** Der HD-Objektmanager liefert RGBA32
   (`engines/scumm/hd_object_manager.cpp:105-120`;
   `Graphics::PixelFormat(4,8,8,8,8,...)`).
3. **CursorManager reicht das Format durch:**
   `graphics/cursorman.cpp:217-238` setzt `cur->_surf.format = surf.format`
   und ruft `g_system->setMouseCursor(..., &cur->_surf.format, ...)`.
4. **Format-Zwang im OpenGL-Backend:** `opengl-graphics.cpp:1097-1107`
   ersetzt jedes Eingabeformat mit `bytesPerPixel != 1` durch CLUT8
   (`if (inputFormat.bytesPerPixel != 1) inputFormat = ...createFormatCLUT8()`).
   Damit landet das RGBA-Wartesymbol im CLUT8-Zweig
   `opengl-graphics.cpp:1186-1191`: kopiert werden `w*h` zusammenhaengende
   Bytes mit Quell-Pitch `w*1` statt `w*4`, also nur das erste Viertel des
   RGBA-Puffers, gedeutet als 320x224 Palettenindizes. Danach setzt
   `updateCursorPalette()` (`opengl-graphics.cpp:1310-1313,1923-1936`) die
   Spiel-/Cursorpalette mit Keyfarbe 0 darauf. Offline am installierten Asset
   `hd/objects/0003_system-wait-icon_0000.png` (320x224 RGBA): 236
   verschiedene Indizes, 13047 von 71680 Indexbytes ungleich 0; die vier
   Bytephasen jedes RGBA-Pixels liefern unterschiedliche Indexhaeufigkeiten
   (Phase 3 nur 2 Werte), also ein regulaeres 4-Byte-Raster.
5. **Zusaetzliche 4x-Vergroesserung:** Nach `recalculateCursorScaling()`
   multipliziert `opengl-graphics.cpp:1317-1324` Breite, Hoehe und Hotspot
   mit `gameScreen->getWidth()/640` (bei 2560x1920 HD-Komposit: 4) — ohne
   `_cursorDontScale` zu pruefen, obwohl `dontScale=true` gesetzt ist und
   `recalculateCursorScaling()` es sonst respektiert (`:1959`). Aus 320x224
   werden 1280x896 virtuelle Pixel, im 1280x960-Referenzbild 640x448.
6. **Geometrie gegen die Meldung:** `g2` ist 624x377 in `(276,577)-(899,953)`
   (Breite ~640, unten am Bildrand beschnitten), `g1` ist 630x84 in
   `(0,874)-(629,957)` (Breite ~640, nur der obere sichtbare Rest eines
   640x448-Rechtecks am unteren Rand). Breite und Beschneidung passen zu
   einem 4x-vergroesserten 320x224-Cursor. Die in `BEFUND_48.md` bereits
   offline dokumentierte Farbrausch-/Streifenwirkung derselben Stelle
   (`reports/konform/issue48/check_waitcursor_format.py`) stuetzt das; der
   frueher benutzte 80x56-Cursor wird in `gfx.cpp:3552-3555` ausdruecklich
   als Punkte-/Streifenquelle genannt.
7. **Warum nur waehrend des Wartens:** Nach dem Laden wird der Cursor ersetzt
   (`gfx.cpp:3634-3650` `WAITCURSOR aus`/`updateCursor()`), die Cursor-
   Textur wird bei neuer Groesse neu alloziert und mit den dann gueltigen
   Daten gefuellt. Die Flaeche ist damit an das Wartesymbol-Intervall
   gebunden, das `RASTER4K.md` und `DISPLAYMESSUNG.md` zeitlich mit
   `WAITCURSOR an/aus` korrelieren.

Warum das auf dem Linux-Lauf nicht auftrat: Dort lief SurfaceSDL
(`--opengl-mode=none`). Deren Cursorweg kopiert/skaliert die RGBA-Surface in
`_mouseSurface` und blittet sie per SDL (`surfacesdl-graphics.cpp:2564-2618`);
weder der CLUT8-Zwang noch die `gameScreen/640`-Vergroesserung des
OpenGL-Pfads sind dort aktiv. Der einzige Messbeleg gegen den Kandidaten
waere ein Windows-OpenGL-Lauf waehrend `WAITCURSOR an` (siehe offene
Messung).

## 2. Ausgeschlossen: Textur-Upload, Pitch und Teilrechtecke

- **`copyRectToScreen` -> `copyRectToTexture`:**
  `backends/graphics/opengl/opengl-graphics.cpp:687-690` und
  `backends/graphics/opengl/texture.cpp:59-77` kopieren Zeilen mit
  `srcPitch` in die Surface und erweitern die Dirty-Area korrekt. Es gibt
  keine Pitch-Verrechnung, die ein Kachelmuster aus 8-Bit-Daten erzeugen
  koennte; `_textureData` wird mit physikalischer Breite angelegt und hat
  `pitch == w*bytesPerPixel` (`backends/graphics/opengl/texture.cpp:142-154`,
  `graphics/surface.cpp:146-158`).
- **GL-Upload:** `graphics/opengl/texture.cpp:249-275` setzt
  `GL_UNPACK_ALIGNMENT=1` und laedt mit `glTexSubImage2D(0, area.top,
  src.w, area.height(), ...)` **immer ganze Zeilen ab x=0** hoch, nie ein
  schmales Teilrechteck mit falschem Pitch. Die Quelle ist `_textureData`
  bzw. `_clut8Data` mit voller Texturbreite
  (`backends/graphics/opengl/texture.cpp:173-206,585-591`). Ein
  stehengebliebener linker/rechter Rand oder Zeilen-Shear (klassische
  Pitch-/Teilrechteck-Stoerung) ist damit fuer die Spieltextur ausgeschlossen.
- **Framebuffer/Altbild:** `updateScreen()` loescht jeden Frame
  `glClear(GL_COLOR_BUFFER_BIT)` (`opengl-graphics.cpp:793-799`) und zeichnet
  danach die volle Spieltextur (`:814-817`) sowie ggf. Cursor/Overlay
  (`:824-853`). Anders als SurfaceSDL (`_screen`/`_hwScreen` mit
  Dirty-Rect-Present und `drawMouse`, `surfacesdl-graphics.cpp:1199-1471`)
  bleibt kein alter Bildpuffer stehen. Der in 4K auf SurfaceSDL reproduzierte
  4-Streifen-Block ist an diesen Present-Pfad gekoppelt; ob er im
  OpenGL-Pfad vorkommt, ist mit dieser Codeanalyse nicht entschieden (nicht
  Ziel der Rasterflaechen-Frage).
- **Texture-Wrapping/Kachelung:** `Texture::create()` setzt
  `GL_CLAMP_TO_EDGE` (Fallback `GL_CLAMP`), nicht `GL_REPEAT`
  (`graphics/opengl/texture.cpp:85-133`); `setWrapMode` wird nur im
  Libretro-Shader-Pfad aufgerufen. Ohne Shader/Repeat entsteht keine
  wiederholte Kachelung der Spieltextur.
- **Skalierung/Filter:** Der OpenGL-Standardscaler ist `normal` mit Faktor 1
  (`opengl-graphics.cpp:363-370`), die Fensteranpassung erfolgt ueber
  `_gameDrawRect` und `glClear`/Volltextur; ein 4x-Punktmuster aus einem
  Scaler ist damit im Default ausgeschlossen. Die HD-Skalierung setzt die
  Spielgroesse auf 2560x1920 RGBA (`engines/scumm/scumm.cpp:1592-1604`),
  nicht auf einen 8-Bit-Teppich.

## 3. Offene Messung (entscheidet den Kandidaten)

Code allein kann den Windows-Lauf nicht ersetzen. Den Kandidaten wuerde
klaeren:

- Ein Windows-OpenGL-Lauf (4K wie gemeldet) mit `HD_STATE_LOG=1` und
  `HD_CURSOR_BLIT_DUMP`/Cursor-Trace waehrend `WAITCURSOR an frame=... sz=320x224`:
  ein Log in `OpenGLGraphicsManager::setMouseCursor` mit `format.bytesPerPixel`
  vor/nach dem Hack sowie `_cursorWidthScaled x _cursorHeightScaled` wuerde
  direkt zeigen, ob 320x224 RGBA als 1280x896-CLUT8 gezeichnet wird.
- Alternativ ein Frame im Wartesymbol-Intervall: liegt das gepunktete Rechteck
  auf einem 640x448-Kasten (1280x960-Referenz) bzw. 1280x896 (2560x1920) und
  verschwindet mit `WAITCURSOR aus`, ist der Cursor-Pfad bestaetigt. Ein
  Gegenlauf mit `renderCursor()`/Cursor ausgeblendet oder mit korrektem
  RGBA-Cursor muesste die Punkteflaeche entfernen.

## 4. Score und Status

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`
am 2026-12-19T14:26:03Z (rc 0, Warnung: neuester Messlauf `r101test2` hat
0 Bilder, Score aus aelterem Lauf):

```
COMI: 8 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien
```

(PSP: matched 2 von 2 Port-Frames, SSIM 0.9271, FLIP 0.1004.)

- Genau dieser Bericht `reports/konform/issue60/OPENGL_RASTER.md` ist neu;
  keine Datei unter `scummvm/`, `hd/`, `harness/`, `scripts/`, `decisions/`,
  `used/`, `todo/`, `release/` geaendert, kein neuer `getenv`-Name, kein
  Build, kein Sichtlauf, kein Push/Merge/Tag. Issue #60 bleibt OFFEN.
