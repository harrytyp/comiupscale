# Befund 48 - OpenGL-Cursor zeigt Pixelmuell bis zum ersten Klick/Hotspot

Stand 2026-12-05, Branch `fix/lane-b48` (von `origin/main` = `60786458`).
Kein OpenGL in dieser Umgebung (kein `libGL`, `USE_OPENGL` im Lane-Build
aus); alle Aussagen sind aus Code und einer Offline-Rechnung am installierten
HD-Asset abgeleitet, nicht aus einem Live-OpenGL-Lauf.

## Ergebnis (ein Satz)

**Belegt:** Direkt nach einem Raumwechsel schiebt `gfx.cpp:2948` das
HD-Wartesymbol (echtes 320x224-RGBA) als Systemcursor in `CursorMan`; der
OpenGL-Backend-Zweig `opengl-graphics.cpp:1103-1104` verwirft dieses Format
und erklaert **jeden** Cursor mit mehr als 1 Byte/Pixel pauschal zu CLUT8.
Dadurch werden die RGBA-Bytes als Palettenindizes hochgeladen
(`opengl-graphics.cpp:1186-1191`) und ueber die Palette als Farbrauschen
gezeichnet. Die GL-Textur selbst wird korrekt hochgeladen
(`graphics/opengl/texture.cpp:273-275`, `GL_UNPACK_ALIGNMENT=1`,
Pitch = Breite mal Bytes/Pixel); der vermutete Upload-/Stride-Fehler ist
**nicht belegt**.

## 1. Belegter Codepfad (datei:zeile)

| Schritt | Stelle | Inhalt |
|---|---|---|
| Raum-Eintritt zeigt Warte-Cursor | `engines/scumm/gfx.cpp:2941-2954` | `waitSurf = getObjectSurface(257, 3, 0)`; `CursorMan.replaceCursor(*waitSurf, w/2, h/2, 0, true)`; sofort `_system->updateScreen()` |
| Wartesymbol ist echtes RGBA | `engines/scumm/hd_object_manager.cpp:97-119` | PNG wird geladen, 24-Bit-RGB auf `PixelFormat(4,8,8,8,8,...)` erweitert; `0003_system-wait-icon_0000.png` ist laut Offline-Lauf `RGBA (320, 224)` |
| CursorManager kopiert Surface | `graphics/cursorman.cpp:195-238` | uebernimmt `surf.format` unveraendert und ruft `g_system->setMouseCursor(..., &cur->_surf.format, ...)` |
| OpenGL-Format wird verfaelscht | `backends/graphics/opengl/opengl-graphics.cpp:1097-1107` | `inputFormat = *format`, danach `if (inputFormat.bytesPerPixel != 1) inputFormat = CLUT8` |
| Textur-Erzeugung | `opengl-graphics.cpp:1119-1137` | `_cursor` wird nur bei Format-/Maskenwechsel neu angelegt, sonst wiederverwendet; `textureFormat = inputFormat` |
| CLUT8-Kopierpfad | `opengl-graphics.cpp:1186-1191` | `srcPitch = w * inputFormat.bytesPerPixel` (= w, weil CLUT8), `copyRectToTexture(...)` |
| Upload beim Frame | `opengl-graphics.cpp:777-782` | `_cursor->updateGLTexture()` nur wenn sichtbar |
| tatsaechlicher GL-Upload | `graphics/opengl/texture.cpp:249-276` | `glPixelStorei(GL_UNPACK_ALIGNMENT, 1)`, `glTexSubImage2D(..., _glFormat, _glType, ...)` mit Zeilen ab `src.w` |
| HD-Zusatzskalierung | `opengl-graphics.cpp:1317-1324` | multipliziert `_cursorWidthScaled` usw. mit `gameScreen->getWidth()/640`, ohne `_cursorDontScale` zu pruefen |

Der Warte-Cursor wird bei **jedem** Raum-Eintritt gesetzt, weil der Block
`gfx.cpp:2942-2956` nicht von `hdGameWantsWait` abhaengt; die Variable wird
erst beim Abbau des Warte-Cursors (`gfx.cpp:3052-3063`) benutzt. Wichtig:
`w/2` und `h/2` in `replaceCursor` sind Hotspot-X/Y, nicht die Groesse; die
Surface behaelt 320x224, weil der Surface-Overload
(`cursorman.cpp:195`) keine w/h-Parameter hat.

## 2. Antworten auf die Einzelfragen

**Neue Textur je Raumwechsel oder Wiederverwendung?**
Wiederverwendung. `setMouseCursor` loescht `_cursor` nur, wenn noch keiner
existiert, das Format wechselt oder sich das Vorhandensein einer Maske
aendert (`opengl-graphics.cpp:1119-1121`). Weil der Hack jedes RGBA vorher zu
CLUT8 macht, hat der Warte-Cursor dasselbe `inputFormat` wie der normale
CLUT8-Cursor; `_cursor` bleibt also derselbe. `allocate()` passt nur die
Groesse an und setzt die ganze Textur dirty (`texture.cpp:142-161`,
`texture.cpp:510-543`).

**Sind `_cursorSurface` / `_cursorTargetScale` vor dem Upload initialisiert?**
Diese Namen gibt es im OpenGL-Pfad nicht; sie gehoeren zum PSP-Backend
(`backends/platform/psp/cursor.h:32,47,53`). Im OpenGL-Pfad sind `_cursor` und
`_cursorMask` im Konstruktor auf `nullptr` gesetzt (`opengl-graphics.cpp:80-83`)
und werden vor dem Upload angelegt (`1137`, `1152`), danach `allocate()`
(`1179-1181`) und `updateTextureSettings()` (`1140`). Fuer den CLUT8-Pfad ist
das vollstaendig.

**Passt `format` (CLUT8/RGBA) zum Pitch?**
Nur solange das Format stimmt. Der CLUT8-Zweig rechnet mit
`srcPitch = w * 1` (`opengl-graphics.cpp:1191`) und beschreibt eine
1-Byte-Index-Textur. Das echte Wartesymbol ist aber RGBA mit Pitch `w * 4`;
der Hack erzwingt trotzdem CLUT8, und dann liest der CLUT8-Zweig nur `w*h`
Bytes des RGBA-Puffers als Indizes. Das ist der Fehler: nicht der Pitch des
Uploads, sondern die Formatwahl davor.

**Pfad, der die Textur erst beim naechsten Cursor-Update fuellt?**
Fuer diesen Fehler nicht relevant. `updateScreen` laedt nur bei sichtbarem
Cursor hoch (`opengl-graphics.cpp:777-779`), aber `showMouse` setzt
`_cursorNeedsRedraw` (`backends/graphics/windowed.h:418-427`), und der
Warte-Cursor wird ohnehin sofort in `gfx.cpp:2954` ausgegeben. Die erste
Upload-Welle nach dem Raumwechsel ist also genau das Wartesymbol.

## 3. Warum der erste Upload nach dem Raumwechsel Muell zeigt

1. `gfx.cpp:2948` uebergibt eine echte RGBA-Surface als Cursor.
2. `CursorManager` behaelt das RGBA-Format (`cursorman.cpp:217-220,238`).
3. `opengl-graphics.cpp:1103-1104` ersetzt das Format durch CLUT8, weil
   `bytesPerPixel != 1` ist.
4. `opengl-graphics.cpp:1186-1191` kopiert `w*h` zusammenhaengende Bytes des
   RGBA-Puffers als Palettenindizes; das sind nur die ersten `w*h` von
   `w*h*4` Bytes, also ein Viertel der Bilddaten, falsch als Vollbild gedeutet.
5. `updateCursorPalette()` (`opengl-graphics.cpp:1310-1313,1923-1936`) mappt
   diese Indizes auf die Spielpalette; 236 verschiedene Indexwerte ergeben
   das geforderte Farbrauschen/Streifenmuster.

Offline nachrechenbar (kein Spiel, kein GL) mit dem installierten Asset:

```
/opt/data/local/comi-hd-repo/venv/bin/python \
  reports/konform/issue48/check_waitcursor_format.py
```

Ausgabe im Lane-Baum:

```
asset=.../hd/objects/0003_system-wait-icon_0000.png
mode=RGBA size=320x224
echtes_rgba: alpha>0=17872 von 71680 (24.93%), verschiedene_alpha=2
als_clut8: bytes=71680 verschiedene_indizes=236, index!=0=13047 (18.20%)
```

Das Diagnosebild `reports/konform/issue48/waitcursor_rgba_vs_clut8.png` stellt
links das echte RGBA und rechts dieselben Bytes als Graustufen-Indizes
gegenueber (keine Spielpalette, nur Sichtbarmachung der Struktur).

Warum es danach verschwindet: Nach dem Laden wird der Warte-Cursor durch
`updateCursor()` ersetzt (`gfx.cpp:3052-3058`) bzw. im HD-Pfad geblankt
(`gfx.cpp:5055-5056`), und Inventar/Hotspot setzen ein anderes Cursor-Bild.
Die erste, grosse Warte-Textur ist dann nicht mehr die aktuelle. Welches
Folgebild im Einzelfall sichtbar wird, ist fuer diesen Befund nicht noetig;
belegt ist, dass die erste Upload-Welle das formatfalsch behandelte
Wartesymbol ist.

**Zusatz:** Selbst mit richtigem RGBA-Format wuerde `opengl-graphics.cpp:1317-1324`
den Warte-Cursor noch mit `gameScreen->getWidth()/640` multiplizieren, obwohl
`dontScale=true` gesetzt ist (`gfx.cpp:2948`) und
`recalculateCursorScaling()` das respektiert (`opengl-graphics.cpp:1959`).
Das erklaert die Groesse des Blocks, nicht das Rauschen.

## 4. Urteil

**Belegt.** Die Ursache liegt in der Formatwahl des OpenGL-Backends
(`opengl-graphics.cpp:1097-1107`) zusammen mit dem echten RGBA-Warte-Cursor
(`gfx.cpp:2948`), nicht in `GL_UNPACK_ALIGNMENT`, einem Pitch-/Stride-Fehler
oder einer uninitialisierten GL-Textur. Der Upload selbst ist korrekt:
`GL_UNPACK_ALIGNMENT=1` und `glTexSubImage2D` mit den Zeilen der
uebergebenen Surface (`graphics/opengl/texture.cpp:273-275`). Eine
uninitialisierte VRAM-Textur ist ebenfalls ausgeschlossen, weil `allocate()`
die ganze Textur dirty setzt und der CLUT8-Zweig sie vor dem ersten Zeichnen
vollstaendig beschreibt (`texture.cpp:142-161,163-207`).

## 5. Fork-Aenderung gegenueber Upstream

Im Repo gibt es keinen echten ScummVM-Upstream-Ref; `origin/master` ist ein
aelterer Fork-Stand und bereits Vorfahr von `HEAD`. Gegen diesen Stand sind
`opengl-graphics.cpp`, `texture.cpp` und `graphics/opengl/texture.cpp`
**unveraendert** (`git diff --stat origin/master..HEAD -- ...` zeigt nur
`graphics/cursorman.cpp`). Der einzige fork-eigene Commit an
`opengl-graphics.cpp` ist `01567a1e` ("Fix #10: OpenGL cursor visibility"),
der nur den fruehen `return` in `renderCursor()` ergaenzt. Der
CLUT8-Hack in `1097-1107` steckt schon im urspruenglichen Fork-Import
(`0803fdf1`) und ist damit aelterer Fork-Bestand.

## 6. Patch-Vorschlag (nicht angewendet)

Es wurde **kein Code gepatcht**. Grund: In dieser Umgebung laesst sich
OpenGL weder bauen noch starten, und der Fehler hat zwei Aufrufer mit
derselben gemeldeten Formatkennung (echtes RGBA-Wartesymbol und
CLUT8-Engine-Cursor, der als RGBA gemeldet wird). Ein Ein-Zeilen-Fix im
Backend ist deshalb nur heuristisch, der Wurzelfix beruehrt zwei Dateien.

**Kleinster Vorschlag** (`reports/konform/issue48/vorschlag_minimal_opengl.diff`):
den Pauschal-Zwang nur noch anwenden, wenn der Cursor skaliert werden soll
(`dontScale == false`). Das echte RGBA-Wartesymbol wird mit `dontScale=true`
gesetzt (`gfx.cpp:2948`), der normale Engine-Cursor mit `false`
(`cursor.cpp:437,579`).

```diff
-		if (inputFormat.bytesPerPixel != 1)
+		if (inputFormat.bytesPerPixel != 1 && !dontScale)
 			inputFormat = Graphics::PixelFormat::createFormatCLUT8();
```

Das beseitigt das Rauschen, laesst aber die HD-Zusatzskalierung aus
`opengl-graphics.cpp:1317-1324` aktiv, weil dieser Zweig `dontScale` nicht
prueft; das Wartesymbol waere dann ein erkennbares, aber zu grosses Bild.

**Wurzelfix** (`reports/konform/issue48/vorschlag_wurzel.diff`): die
Engine-Cursor als das melden, was sie sind (CLUT8), und den Backend-Hack
entfernen, damit echtes RGBA wieder als RGBA hochgeladen wird. Zusaetzlich
die HD-Zusatzskalierung an `_cursorDontScale` koppeln. Das ist die saubere
Loesung, aber sie beruehrt `cursor.cpp` (2 Funktionen) und
`opengl-graphics.cpp` (2 Stellen) und ist ohne OpenGL nicht verifizierbar.
Beide Diff-Dateien wurden mit `git apply --check` gegen den Lane-Baum
geprueft, aber nicht angewendet.

## 7. Grenzen dieses Befunds

- Kein OpenGL-Build und kein Live-Test in dieser Umgebung; die Aussage stuetzt
  sich auf Codezitate und die Offline-Rechnung am installierten Asset.
- Die genaue Spielpalette ist ortsabhaengig; die Offline-Ausgabe zeigt nur,
  dass 236 verschiedene Indizes entstehen, nicht die exakten Farben.
- Welches Folgebild nach Inventar/Hotspot erscheint, wurde nicht neu
  gemessen; belegt ist nur die erste Upload-Welle nach dem Raumwechsel.
