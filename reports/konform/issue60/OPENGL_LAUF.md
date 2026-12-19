# Issue #60 Teil 13: Echter OpenGL-Lauf mit dem geaenderten Cursorpfad

Stand 2026-12-19, Rolle build, Branch `build/60-opengl-pfad` von `origin/main`
(`ba07beca`), mit `--no-ff fix60-opengl-cursor` gemergt (`c775d12f`, Fix
`febf07ea`, Beleg `6b19d30a`). Kein Merge nach main, kein Push, kein Tag,
keine Issue-Kommentare, #60 bleibt OFFEN.

## Ausgangslage

- Fix-Inhalt ist auf dem Branch: `git grep -n "isCursorFormatAuthoritative"`
  in `scummvm/fork/backends/graphics/opengl/opengl-graphics.cpp` liefert
  Treffer in Zeile 1108; geaendert sind nur `opengl-graphics.cpp`,
  `cursorman.cpp`, `cursorman.h` und die Belegdateien.
- `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` = 21; der Diff gegen
  `origin/main` fuegt kein `getenv` hinzu (0 Treffer).
- Der fruehere Build (`build-x11`, `--opengl-mode=none`) uebersetzte den
  OpenGL-Pfad nicht. Hier wurde deshalb ein Linux-Build mit
  `--opengl-mode=gl` hergestellt und gestartet.

## Configure und Build

Arbeitsverzeichnis: `scummvm/fork/build-linux` im Lane-Worktree.
`ccache` ist auf diesem Host nicht installiert (`command -v ccache` ohne
Treffer); gebaut wurde mit `flock /opt/data/projects/comi-hd/autopilot/build.lock
make -j1` und dem System-`g++`.

Erster Configure-Lauf (SDL aus dem vorhandenen Prefix):

```
../configure --opengl-mode=gl --disable-nasm --disable-all-engines \
  --enable-engine=scumm --enable-engine=scumm-7-8 \
  --with-sdl-prefix=/opt/data/tmp/sdl-x11 \
  --with-png-prefix=/opt/data/local/comi-hd-repo/build/install/native-prefix \
  --with-zlib-prefix=/opt/data/local/comi-hd-repo/build/install/native-prefix
```

Ergebnis in `config.mk`/`config.h`:

```
USE_OPENGL = 1
USE_GLAD = 1
USE_OPENGL_GAME = 1
USE_OPENGL_SHADERS = 1
#define USE_OPENGL
#define USE_GLAD
#define USE_OPENGL_GAME
#define USE_OPENGL_SHADERS
```

Build 1: `make -j1` rc 0 (`make.log`). Nachweis, dass der geaenderte
OpenGL-Cursorpfad uebersetzt wurde:

- `make.log:583` — `C++ backends/graphics/opengl/opengl-graphics.o`
- `backends/graphics/opengl/opengl-graphics.o` (748424 Bytes) enthaelt
  `U Graphics::CursorManager::isCursorFormatAuthoritative() const`
- `nm -C scummvm/fork/build-linux/scummvm | grep -c OpenGLGraphicsManager` = 138
- `--version` meldet: `Features compiled in: ... SDL2 OpenGL (with shaders)
  OpenGL desktop only`

Beim Start zeigte sich, dass das vorhandene SDL2 (`/opt/data/tmp/sdl-x11`
bzw. `sdl2-native`) ohne GLX gebaut war: in
`build/deps/SDL2-2.30.11/build-native/include-config-release/SDL2/SDL_config.h`
steht `/* #undef SDL_VIDEO_OPENGL_GLX */`, `HAVE_OPENGL_GLX` ist leer. SDL2
wurde deshalb aus dem vorhandenen Quellbaum mit GL-Headern/Libraries aus
`/opt/data/local/prefix/usr` nach
`/opt/data/cache/scratch/opencode/sdl2-glx-prefix` gebaut (nur Scratch,
nichts im Repo/System geaendert); dort ist `HAVE_OPENGL_GLX=1` und
`#define SDL_VIDEO_OPENGL_GLX 1`.

Zweiter Configure-Lauf im selben Build-Verzeichnis, gleiche Argumente, nur
SDL-Prefix getauscht:

```
../configure --opengl-mode=gl --disable-nasm --disable-all-engines \
  --enable-engine=scumm --enable-engine=scumm-7-8 \
  --with-sdl-prefix=/opt/data/cache/scratch/opencode/sdl2-glx-prefix \
  --with-png-prefix=/opt/data/local/comi-hd-repo/build/install/native-prefix \
  --with-zlib-prefix=/opt/data/local/comi-hd-repo/build/install/native-prefix
```

`config.h` blieb bytegleich (`cmp`), `config.mk` zeigt weiter `USE_OPENGL=1`,
`USE_GLAD=1`; Build 2 (`make -j1`, `make2.log`) endete mit `LINK scummvm`,
`make.rc` = 0. `scummvm/fork/build-linux/scummvm` ist 70.535.760 Bytes gross.

## Startversuch mit OpenGL (Blocker)

Headless-Aufruf im Lane-Binary mit `--gfx-mode=opengl --debuglevel=1`,
`DISPLAY=:99` (ebenso `:98`), `HD_STATE_LOG=1`, und Mesa aus dem Prefix:

```
LD_LIBRARY_PATH=/opt/data/local/prefix/usr/lib/x86_64-linux-gnu:/opt/data/cache/scratch/opencode/xvfb-deb/root/usr/lib/x86_64-linux-gnu \
LIBGL_DRIVERS_PATH=/opt/data/local/prefix/usr/lib/x86_64-linux-gnu/dri:... \
LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe \
DISPLAY=:99 scummvm --config=... --debuglevel=1 --gfx-mode=opengl comi
```

Log-Auszug:

```
Using SDL Video Driver "x11"
creating SurfaceSDL graphics manager
creating OpenGL graphics manager
creating OpenGL graphics manager
Using SDL Audio Driver "alsa"
WARNING: OpenGLGraphicsManager::endGFXTransaction: Could not load any graphics mode!!
```

Der Prozess beendet sich sofort mit rc 0, ohne Frame, ohne `WAITCURSOR` und
ohne Sichtpaar. `SDL_GL_CreateContext failed` erscheint nicht; bereits
`SdlWindow::createOrUpdateWindow` mit `SDL_WINDOW_OPENGL` scheitert und die
Pixelformat-Schleife in `OpenGLSdlGraphicsManager::loadVideoMode` laeuft ins
Leere.

Ursache ist die fehlende GLX-Extension des vorhandenen headless-X-Servers:
`XListExtensions` auf `:99` und `:98` liefert XKEYBOARD, XFIXES, RENDER,
RANDR, Composite, DAMAGE, DOUBLE-BUFFER, RECORD, Present, X-Resource, XVideo
usw., aber kein GLX; ein eigener Xvfb-Versuch mit `+extension GLX` auf einem
separaten Display brachte GLX ebenfalls nicht in die Liste. Zusaetzlich
fehlen GLX/GL im System: `/usr/lib/x86_64-linux-gnu` hat kein
`libGL.so*`/`libEGL.so*`, `/usr/include/GL` kein `gl.h`/`glx.h`; die Mesa-
Libraries liegen nur unter `/opt/data/local/prefix/usr/lib/x86_64-linux-gnu`
(dort zeigt `libGLX.so -> libGLX.so.0`, die Zieldatei fehlt; `libGLX.so.0.0.0`
liegt nur im Scratch-Xvfb-Paket unter
`/opt/data/cache/scratch/opencode/xvfb-deb/root/usr/lib/x86_64-linux-gnu`).

Damit ist der exakte Blocker: **kein GLX-faehiger headless-X-Server /
fehlende GLX-Extension in Xvfb**, obwohl der OpenGL-Backend-Code im Binary
ist; ein OpenGL-Kontext kann hier nicht erzeugt werden. Der Lauf mit
SurfaceSDL (ohne `--gfx-mode=opengl`) startet und liefert
`WAITCURSOR an/aus` in `hd_state.log` sowie ein Sichtpaar, belegt aber
gerade nicht den geaenderten OpenGL-Pfad und wurde deshalb nicht als
OpenGL-Beleg abgelegt.

## Regress und Score

- `harness/regress.py` (Venv-Python, cwd `/opt/data/local/comi-hd-repo`,
  Skript/Baseline aus `/opt/data/projects/comi-hd/harness/`):
  `Faelle: 33 Baseline, 38 jetzt, 5 neu; keine Regression`, Exit 0.
- Score (`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`):
  `COMI: 7 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`
  (`PSP: matched 5 von 5`, `Ehrlich: echt gematcht 5 von 5`, `luecken` 0).

## Offene Punkte

1. OpenGL-Lauf braucht eine GLX-faehige Anzeige (X-Server mit GLX/Mesa
   swrast/llvmpipe) oder einen SDL2-EGL/Offscreen-Build; dann mit
   `SICHT_BIN` = Lane-Binary und `--gfx-mode=opengl` sowie `HD_STATE_LOG=1`
   den frischen Sichtlauf Raum 29 wiederholen und das Paar committen.
2. Vision-Gate #60 Raum 29 ist bis `2026-12-21T10:30:40Z` `RATE_LIMITED`;
   in diesem Lauf nicht aufgerufen (auch kein Exit-2-Lauf).
3. #60 bleibt offen; Fix-Inhalt auf `build/60-opengl-pfad` (Merge
   `c775d12f`) vorhanden, aber im echten OpenGL-Lauf noch nicht beobachtet.
