# Issue #60 Teil 12: OpenGL-Cursorpfad fuer RGBA32-Wartesymbol und dontScale

Stand 2026-12-19, Rolle coder, Branch `fix60-opengl-cursor` von `origin/main`
(`ba07beca`, nach `git fetch --prune origin`). Kein Build, kein Emulator-/Sichtlauf,
kein Push/Merge/Tag, keine Issue-Kommentare; Issue #60 bleibt OFFEN.

## Ausgangslage

`reports/konform/issue60/OPENGL_RASTER.md` hat den Textur-, Upload- und
Framebuffer-Pfad des OpenGL-Backends als Quelle ausgeschlossen und einen
konkreten Kandidaten im Cursorpfad belegt:

- `scummvm/fork/backends/graphics/opengl/opengl-graphics.cpp:1097-1107`
  (jetzt `:1098-1112`) ersetzt jedes Eingabeformat mit
  `bytesPerPixel != 1` pauschal durch CLUT8. Das 320x224-RGBA32-Wartesymbol
  (`scummvm/fork/engines/scumm/gfx.cpp:3589-3594`, `dontScale=true`) wurde
  dadurch als CLUT8-Rohdaten gedeutet und mit Quell-Pitch `w*1` statt `w*4`
  hochgeladen (`opengl-graphics.cpp:1186-1197`).
- `opengl-graphics.cpp:1317-1324` (jetzt `:1323-1330`) multipliziert Breite,
  Hoehe und Hotspot zusaetzlich mit `gameScreen->getWidth()/640` (HD: 4),
  ohne `_cursorDontScale` zu pruefen; `recalculateCursorScaling()`
  (`opengl-graphics.cpp:1959`) respektiert es dagegen.

## Aenderung

1. **Format-Autoritaet aus dem CursorManager**
   (`scummvm/fork/graphics/cursorman.h:47-48,286-292,315-317`,
   `scummvm/fork/graphics/cursorman.cpp:75-79,133-150,198-215,248-251,363-384`):
   Der `Surface`-Ueberladung von `pushCursor`/`replaceCursor` wird ein
   `_formatAuthoritative`-Merkmal pro Cursor mitgegeben (`true`), der
   `void*`/`PixelFormat`-Ueberladung `false`. `isCursorFormatAuthoritative()`
   liefert das Merkmal fuer den aktuellen Cursor; `popCursor` stellt es mit
   dem Cursor-Stapel korrekt wieder her. Das uebergebene Format selbst bleibt
   unveraendert, der SurfaceSDL-/HD-Fork-Pfad sieht also identische Daten.

2. **RGBA32-Cursor im OpenGL-Backend**
   (`scummvm/fork/backends/graphics/opengl/opengl-graphics.cpp:33,1098-1110`):
   Der CLUT8-Zwang bleibt fuer nicht-autoritative Formate (insbesondere die
   SCUMM-Cursor, die `getScreenFormat()` melden, aber CLUT8-Rohdaten liefern)
   sowie fuer nicht vom Uploadpfad unterstuetzte Bytebreiten erhalten. Ein
   echter `Surface`-Cursor mit 4 bpp (und 2 bpp) behaelt sein Format und
   durchlaeuft den vorhandenen RGBA-Zweig
   (`opengl-graphics.cpp:1220-1250`): `srcPitch = w * inputFormat.bytesPerPixel`
   ist damit `w*4`, `multiplyColorWithAlpha<uint32,uint32>` liest volle
   RGBA-Pixel mit korrektem Zeilenpitch und fuellt die Cursortextur. Kein
   neuer Uploadweg, keine Aenderung an CLUT8-Cursorn.

3. **`_cursorDontScale` bei der HD-Vergroesserung**
   (`scummvm/fork/backends/graphics/opengl/opengl-graphics.cpp:1323-1330`):
   Die zusaetzliche `gameScreen/640`-Multiplikation lauft nur noch bei
   `!_cursorDontScale`. Ein `dontScale=true`-Cursor (Wartesymbol) bleibt bei
   seiner in `recalculateCursorScaling()` gesetzten Groesse (320x224), ein
   normaler CLUT8-Cursor mit `_cursorDontScale=false` wird unveraendert wie
   bisher skaliert.

## Begruendung der Variante

Ein blosses Entfernen des CLUT8-Zwangs wuerde die SCUMM-CLUT8-Cursor brechen,
weil deren Aufrufer das RGBA32-Screenformat melden, obwohl der Puffer 8-bit-
Palettenindizes enthaelt. Eine Unterscheidung nur anhand von `dontScale`
waere ebenfalls falsch (z.B. HE70-Cursor mit `dontScale=true` und CLUT8-Daten).
Die Autoritaetsmarkierung am Cursor unterscheidet zuverlaessig zwischen einem
echten `Graphics::Surface` (Wartesymbol) und einem als Format gemeldeten
Rohpuffer, ohne das Format an andere Backends zu aendern. Die tatsaechliche
RGBA-Konvertierung nutzt den bereits vorhandenen, alpha-vormultiplizierenden
Uploadpfad.

## Offen ohne Windows-Lauf

Der Code belegt die Vermeidung von CLUT8-Fehlinterpretation, Pitch `w*4` und
4x-Vergroesserung des Wartesymbols; die Bestaetigung am gemeldeten
Windows-11-OpenGL-4K-Bildschirm steht weiter aus. Zu pruefen bleibt dort:
keine gepunkteten Rasterflaechen `g1`/`g2` waehrend `WAITCURSOR an`, korrekte
Groesse 320x224 im 2560x1920-Komposit und unveraenderte SD-Cursor.

## Pruefzeilen fuer die Build-Lane

- Build: `make -j1` (im Lane-Buildverzeichnis mit vorhandenem Wrapper).
- Regression: `harness/regress.py` mit dem ueblichen Lane-Aufruf.
- Linux/X11-Gegenlauf, falls der OpenGL-Pfad dort startbar ist: Spiel mit
  OpenGL-Renderer starten, Raumwechsel ausloesen und waehrend `WAITCURSOR an`
  den Cursor-/Sichtbeleg aufnehmen; anschliessend mit `--opengl-mode=none`
  (SurfaceSDL) vergleichen, dass der SD-Cursor unveraendert bleibt.

## Score

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`
am 2026-12-19T14:37:36Z (rc 0):

```
COMI: 7 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien
```

## Status

Geaendert: `scummvm/fork/backends/graphics/opengl/opengl-graphics.cpp`,
`scummvm/fork/graphics/cursorman.cpp`, `scummvm/fork/graphics/cursorman.h`
sowie dieser Bericht. Keine Datei unter `scummvm/fork/engines/`, `hd/`,
`harness/`, `scripts/`, `decisions/`, `used/`, `todo/`, `release/`,
`tests/` geaendert; kein neuer Umgebungsabfrage-Schalter, kein Build, kein Sichtlauf,
kein Push/Merge/Tag. Issue #60 bleibt OFFEN.
