# Issue #60 Teil 14: GLX-faehige Anzeige und echter OpenGL-Lauf Raum 29

Stand 2026-12-19, Rolle build, Branch `build/60-opengl-display` von
`build/60-opengl-pfad` (`e86a3d18`). Enthaelt den Fix-Inhalt `c775d12f`
(`febf07ea`, `isCursorFormatAuthoritative` in
`scummvm/fork/backends/graphics/opengl/opengl-graphics.cpp:1108`).
Kein Merge nach main, kein Push, kein Tag, keine Issue-Kommentare,
nichts systemweit installiert, #60 bleibt OFFEN.

## Ausgangslage

Teil 13 (`build/60-opengl-pfad`, `e86a3d18`) hatte das OpenGL-Backend
gebaut, der Start scheiterte aber an fehlendem GLX: die vorhandenen
X-Server `:98`/`:99` listen keine GLX-Extension, das System hat kein
`libGL.so*`/`/usr/include/GL`. Mesa-Bibliotheken liegen im vorhandenen
Prefix `/opt/data/local/prefix/usr/lib/x86_64-linux-gnu`, die
Xvfb-/GLX-Pakete im entpackten Scratch-Paket
`/opt/data/cache/scratch/opencode/xvfb-deb/root`.

## Display- und Bibliotheksaufbau (nichts systemweit installiert)

Verwendet wurden ausschliesslich vorhandene Dateien:

- Mesa/GL aus `/opt/data/local/prefix/usr/lib/x86_64-linux-gnu`:
  `libGL.so.1`, `libGLX_mesa.so.0`, `libGLX_indirect.so.0`,
  `libEGL.so.1`, `libGLdispatch.so.0`, `libglapi.so.0`,
  `libgallium-25.0.7-2+deb13u1.so`, `dri/swrast_dri.so`
  (`libdril_dri.so`).
- Xvfb und fehlende Laufzeitziele aus
  `/opt/data/cache/scratch/opencode/xvfb-deb/root`:
  `usr/bin/Xvfb`, `usr/bin/xkbcomp`, `libGLX.so.0`, `libGL.so.1`,
  `libXfont2`, `libunwind`, `libICE`, `libSM`, `libXt` usw.
- Das bereits in Teil 13 aus vorhandenen Quellen gebaute SDL2 mit GLX:
  `/opt/data/cache/scratch/opencode/sdl2-glx-prefix`
  (`SDL_VIDEO_OPENGL_GLX 1`, `HAVE_OPENGL_GLX 1`).

Xvfb-Start auf freiem Display `:97` (mit Extension GLX und Software-Mesa):

```
export LD_LIBRARY_PATH=/opt/data/cache/scratch/opencode/xvfb-deb/root/usr/lib/x86_64-linux-gnu:/opt/data/local/prefix/usr/lib/x86_64-linux-gnu
export PATH=/opt/data/cache/scratch/opencode/xvfb-deb/root/usr/bin:$PATH
export LIBGL_DRIVERS_PATH=/opt/data/local/prefix/usr/lib/x86_64-linux-gnu/dri:/opt/data/cache/scratch/opencode/xvfb-deb/root/usr/lib/x86_64-linux-gnu/dri
export LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe
export LD_PRELOAD=/opt/data/cache/scratch/opencode/exec_redirect.so
Xvfb :97 -screen 0 1280x1024x24 -nolisten tcp \
  -xkbdir /usr/share/X11/xkb +extension GLX -iglx
```

`LD_PRELOAD=exec_redirect.so` leitet nur den Aufruf `/usr/bin/xkbcomp`
auf das `xkbcomp` im Scratch-Paket um (sonst scheitert der Tastatur-Start
von Xvfb). Der vorherige Fehlversuch mit `+extension GLX` war an genau
diesem fehlenden `xkbcomp` bzw. an fehlenden Bibliotheken gescheitert.

## GLX-Nachweis

`XListExtensions` ueber den vorhandenen Testhelfer
`/opt/data/cache/scratch/opencode/gltest/xext_all :97` liefert `GLX`
in der Liste (Ende der Ausgabe):

```
Generic Event Extension
DAMAGE
DOUBLE-BUFFER
GLX
RECORD
Present
X-Resource
XVideo
```

`xext :97` (nur G-/D-Extensions) druckt `GLX`, `DAMAGE`,
`DOUBLE-BUFFER`. Die vollstaendige Liste liegt in
`/opt/data/cache/scratch/opencode/i60-openglglx/glx_extensions.txt`.
`Xvfb` lud dabei `libGL.so.1`, `libGLX.so.0`, `libEGL.so.1` und
`dri/swrast_dri.so` (mit `LIBGL_DRIVERS_PATH` aus dem Prefix).

## Build und Start

Configure und Build im Lane-Worktree:

```
mkdir -p scummvm/fork/build-linux && cd scummvm/fork/build-linux
../configure --opengl-mode=gl --disable-nasm --disable-all-engines \
  --enable-engine=scumm --enable-engine=scumm-7-8 \
  --with-sdl-prefix=/opt/data/cache/scratch/opencode/sdl2-glx-prefix \
  --with-png-prefix=/opt/data/local/comi-hd-repo/build/install/native-prefix \
  --with-zlib-prefix=/opt/data/local/comi-hd-repo/build/install/native-prefix
```

`configure` rc 0; `config.mk`: `USE_OPENGL = 1`, `USE_GLAD = 1`,
`USE_OPENGL_GAME = 1`, `USE_OPENGL_SHADERS = 1`. Build mit dem
vorhandenen Wrapper `/opt/data/projects/comi-hd/autopilot/build-lane.sh`
(ccache global; `PATH` mit Scratch-`ccache`, `CCACHE_DIR` und
`LD_LIBRARY_PATH` fuer `libfmt.so.10`/`libhiredis` aus
`/opt/data/cache/scratch/opencode/ccache-deb/root/usr/lib/x86_64-linux-gnu`):

```
make -j1 CC="ccache gcc" CXX="ccache g++"   # via build-lane.sh, rc 0
```

Ergebnis: `scummvm/fork/build-linux/scummvm` (70.568.656 Bytes),
`build.log:581` uebersetzt `backends/graphics/opengl/opengl-graphics.o`,
`nm -C` auf das Objekt findet `isCursorFormatAuthoritative`.
`--version`: `Using SDL backend with SDL 2.30.11`,
`Features compiled in: ALSA SEQ TiMidity RGB zLib PNG SDL2 OpenGL
(with shaders) OpenGL desktop only`.

Start im OpenGL-Pfad mit dem Lane-Binary:

- `sicht.sh` setzt `DISPLAY=:99` fest; `:99` hat nachweislich kein GLX.
  Deshalb wurde `sicht.sh 60 29 25` mit `SICHT_BIN` auf einen Wrapper
  gefahren, der `DISPLAY=:97`, `LD_LIBRARY_PATH`/`LIBGL_DRIVERS_PATH`,
  `LIBGL_ALWAYS_SOFTWARE=1`, `GALLIUM_DRIVER=llvmpipe`, `HD_STATE_LOG=1`
  und zusaetzlich `--gfx-mode=opengl --debuglevel=1` setzt. Alle
  uebrigen Argumente/Env entsprechen `sicht.sh`
  (`HD_DUMP_SEQ=1`, `HD_CAPTURE_ROOM=29`, `--boot-param=29`,
  `--config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini`,
  `--path=game`, `--random-seed=12345 comi`).
- Lauf rc 0, Abbruch nach 13 s, 34 HD- und 34 8-Bit-Frames,
  Paar `h00006.ppm/r00006.ppm`, Korrelation 0.977,
  `ausrichtung.txt` beginnt mit `sicher`.
- Committet unter `reports/sicht/60-openglglx/`: `8bit.png`, `hd.png`,
  `diff.png`, `ausrichtung.txt`, `messung.txt`, `meta.json` (`room: 29`);
  `seq/` und Rohlogs sind geloescht bzw. liegen in
  `/opt/data/cache/scratch/opencode/i60-openglglx/`.

## Logzahlen und Wartesymbol im OpenGL-Pfad

Aus `run.log` (`/opt/data/cache/scratch/opencode/i60-openglglx/run.log`):

- `Using SDL Video Driver "x11"`, `creating SurfaceSDL graphics manager`,
  dann `creating OpenGL graphics manager` **2x**; keine Zeile
  `Could not load any graphics mode!!`.
- Keine Fehlermeldung zu `SDL_GL_CreateContext` oder GLX.

Aus `hd_state.log` (`/opt/data/cache/scratch/opencode/i60-openglglx/hd_state.log`):

- `WAITCURSOR` = **2**:
  `F=0 WAITCURSOR an frame=0 room=29 t=3095 sz=320x224` und
  `F=0 WAITCURSOR aus frame=0 room=29 t=3549 bleibt=0`.
- `CURSORBLIT` = **0**: dieser Marker wird nur im SurfaceSDL-Pfad
  (`backends/graphics/surfacesdl/surfacesdl-graphics.cpp:2578`)
  geschrieben, nicht im OpenGL-Pfad; das ist kein Fehlschlag des
  OpenGL-Cursorbilds.
- `ROOM CHANGE: entering room 29, 200 objects` und danach
  `CURSOR_HD obj=105 ...` in jedem Frame.

Das Wartesymbol wird also im echten OpenGL-Lauf beim Raumeintritt
gesetzt und wieder freigegeben (`WAITCURSOR an/aus`, 320x224). Das
committete Paar `h00006` liegt zeitlich nach `WAITCURSOR aus`
(`HD_DUMP_AT=25`), Bild und Bytes sind identisch zum frueheren
SurfaceSDL-Paar; die Wartesymbol-Logzeilen sind der Beleg fuer den
OpenGL-Pfad.

## Regress, Zaehler und Score

- `harness/regress.py` (`/opt/data/local/comi-hd-repo`,
  `venv/bin/python3 /opt/data/projects/comi-hd/harness/regress.py
  /opt/data/projects/comi-hd/harness/baseline.json`):
  `Faelle: 33 Baseline, 38 jetzt, 5 neu; keine Regression`, Exit 0.
- `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` = 21.
- `git diff --check` rc 0.
- Score (`/opt/data/local/comi-hd-repo/venv/bin/python3
  /opt/data/scripts/score_projects.py`, 2026-12-19T15:47:13Z):
  `COMI: 7 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`
  (PSP: matched 5 von 5, Ehrlich echt gematcht 5 von 5).

## Offene Punkte

1. Vision-Gate #60 Raum 29 Fenster `0,0,320,240` ist bis
   `2026-12-21T10:30:40Z` `RATE_LIMITED` und wurde in diesem Lauf nicht
   aufgerufen; Paar und Beleg liegen fuer den spaeteren Gate-Lauf bereit.
2. Falls das Gate einen Frame mit sichtbarem Wartesymbol verlangt, muss
   ein Frame im Intervall `WAITCURSOR an/aus` (Frame 0, ~454 ms) separat
   aufgenommen werden; das Standard-paar `HD_DUMP_AT=25` zeigt Raum 29
   nach `WAITCURSOR aus`.
3. Windows-/4K-Gegenprobe am Melder-System bleibt offen; dieser Lauf
   belegt den Linux-OpenGL-Pfad mit Mesa swrast/llvmpipe auf einem
   1280x1024-Xvfb (Fenster 2560x1920 virtualisiert durch HD-Komposit).
4. #60 bleibt OFFEN; kein Merge nach main, kein Push.
