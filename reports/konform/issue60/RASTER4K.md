# Issue #60 Teil 10: Gepunktete Rasterflaechen in 4K (Linux/X11, SurfaceSDL) — nicht reproduziert, 4-Streifen-Block reproduziert

Stand 2026-12-19, Rolle build, Branch `build/60-raster4k` von `origin/main`
(`2f256cfe`). Kein Code-, Schalter- oder Asset-Eingriff, kein Loeschen, kein
Tag/Release, keine Issue-Kommentare; Issue #60 bleibt OPEN. Kein Vision-Gate
(im Auftrag nicht benoetigt, bis 2026-12-21T10:30Z `RATE_LIMITED`).

## 1. Renderer und Fenstergroesse des Linux-X11-Builds

Belege aus dem vorhandenen Build `/opt/data/local/comi-hd-repo/scummvm/fork/build-x11`
(`config.log`, `config.h`, Binary von 2026-12-19 05:43, nicht neu gebaut; der
frische Lane-Worktree hat kein eigenes `build-x11`, `sicht.sh` nutzt dasselbe
Haupt-Repo-Binary):

- `config.log`: `../configure --opengl-mode=none --disable-nasm ...
  --with-sdl-prefix=/opt/data/tmp/sdl-x11 ...`.
- `config.h`: `#undef USE_OPENGL`, `#undef USE_OPENGL_GAME`,
  `#undef USE_OPENGL_SHADERS`; `#define USE_SCALERS`, `#define USE_ASPECT`.
- `backends/platform/sdl/sdl.cpp:962-970`: `getDefaultGraphicsManager()`
  liefert `GraphicsManagerSurfaceSDL`; der OpenGL-Manager ist
  `#ifdef USE_OPENGL` nicht einkompiliert. Der Windows-Zweig
  (`backends/platform/sdl/win32/win32.cpp:148`) liefert dagegen
  `GraphicsManagerOpenGL` — der Melder-Renderer ist in diesem Linux-Build
  nicht verfuegbar.
- `--renderer=opengl` bricht sofort ab:
  `scummvm: Unrecognized renderer type 'opengl'`.
- Der eigene Xvfb `:97` (3840x2160x24) hat keine GLX-Erweiterung
  (`XQueryExtension("GLX")=0`); SurfaceSDL nutzt `_hwScreen` (16-Bit-Surface)
  und `SDL_CreateRenderer(-1)` (Software-Fallback, `surfacesdl-graphics.cpp`).

Fenstergroesse:

- `--window-size=W,H` ist nur unter `#ifdef USE_OPENGL` definiert
  (`base/commandLine.cpp:803-820`) und in diesem Build nicht vorhanden;
  `last_window_width/height` werden nur im OpenGL-Pfad gelesen
  (`openglsdl-graphics.cpp`). Ein `-x` gibt es nicht.
- Ohne Zusatz kommt durch `initSize(2560,1920)` (HD-Komposit) und
  `scale_factor`-Default 2 ein Fenster von 2560x1920 auf dem 4K-Root.
- `--fullscreen` wurde auf dem 4K-Xvfb getestet und lieferte ohne
  Window-Manager nur ein 640x480-Fenster bei (1600,840) mit fast schwarzem
  Inhalt; nicht brauchbar.
- Verwendet wurde daher das normale 2560x1920-Fenster, per externem
  X11-Aufruf (`XMoveResizeWindow`, Testharness, keine Projektdatei) auf
  **3840x2160 bei (0,0)** gezogen. SurfaceSDL skaliert das 4:3-Bild darin
  auf **2880x2160** mittig (schwarze Balken links/rechts je 480 px,
  `_videoMode.stretchMode=STRETCH_FIT`). Somit lief ein echtes 4K-Fenster
  (3840x2160) auf einem 3840x2160x24-Xvfb.

## 2. Laeufe in 4K-Xvfb

Eigener Xvfb `:97` (`/opt/data/cache/scratch/opencode/Xvfb98 :97 -screen 0
3840x2160x24 -nolisten tcp -xkbdir /usr/share/X11/xkb`), globaler
`sicht.lock` gehalten, kein paralleler HD-Lauf. Binary und Ini wie in
`DISPLAYMESSUNG.md`, zusaetzlich `HD_STATE_LOG=1 HD_TRACE_ARM=1`.
FIFO wie bisher: `sleep 4`, FIFO oeffnen, `sleep 7`, dann 10 s Aufnahme
(`-t 10`), 2 s spaeter erster Raum, danach zweiter Raum. Aufnahme mit
`ffmpeg -f x11grab -framerate 30 -video_size 2880x2160 -i :97+480,0
-vf scale=1280:960 -c:v rawvideo -pix_fmt bgr24` — also der 4:3-Inhalt des
4K-Fensters exakt auf die Referenzgroesse 1280x960 (Screenshot-Koordinaten).
Rohdaten liegen nur unter `/opt/data/cache/scratch/opencode/raster4k-A|B/`.

| Lauf | Kommandos per FIFO | TFF-T0 | T1-TFF | T2-TFF | Frames `cap.nut` | 30-fps-Zeitslots |
|---|---|---:|---:|---:|---:|---:|
| A | `room 29` (t=2,007 s), `room 30` (t=5,012 s) | 11,050 s | 2,007 s | 5,012 s | 290 | 300 (`f0000..f0299`) |
| B | `room 13` (t=2,006 s), `room 30` (t=6,011 s) | 11,045 s | 2,006 s | 6,011 s | 297 | 300 (`f0000..f0299`) |

`ffprobe` auf `cap.nut`: 1280x960, `r_frame_rate=30/1`; die NUT hat 290 bzw.
297 reale Capture-Frames (29,0 bzw. 29,7 fps), die Dekodierung auf CFR 30 fps
ergibt 300 Zeitslots (fehlende Capture-Frames werden verdoppelt). Alle
Frame-Nummern unten und in `reports/sicht/60-raster4k/messung_frames.csv`
sind diese 0-basierten 30-fps-Zeitslots.

Log (`run.log`/`hd_state.log`) und Zuordnung:

- Lauf A: `ROOM CHANGE`/`WAITCURSOR an` F=66 t=13414 ms (29), `CURSORBLIT
  68 t=13417 w=320 h=224`, `WAITCURSOR aus` t=13649 ms; `ROOM CHANGE`/
  `WAITCURSOR an` F=80 t=16429 ms (30), `CURSORBLIT 84 t=16433 w=320 h=224`,
  `WAITCURSOR aus` t=16522 ms.
- Lauf B: `ROOM CHANGE`/`WAITCURSOR an` F=70 t=13370 ms (13), `CURSORBLIT
  72 t=13373 w=320 h=224`, `WAITCURSOR aus` t=15546 ms; `ROOM CHANGE`/
  `WAITCURSOR an` F=74 t=17407 ms (30), `CURSORBLIT 78 t=17450 w=320 h=224`,
  `WAITCURSOR aus` t=17587 ms.

## 3. Maschinelle Suche ueber alle Frames/Rechtecke

Methode (Skript in Scratch, Ergebnis `messung_frames.csv`, 600 Zeilen = je
300 Frames pro Lauf):

- **Raster/Checkerboard:** Hochpass `hp = Grau - 5x5-Boxmittel`, dann
  Autokorrelation in ueberlappenden Kacheln 160x120 (Schritt 80x60, 15x15
  Kacheln, ganze 1280x960-Flaeche), Achsen-Lags 8..40 px (Schritt 2).
  Kachelmass `score = min(max_ac_x, max_ac_y)` (2D-Periodizitaet in x und y)
  und `speck = Anteil |hp|>20`. Detektion: `speck>=0,20` und `score>=0,30`.
  Zusaetzlich die beiden Referenzrechtecke aus den Melder-Screenshots, auf
  1280x960 umgerechnet: glitch1 `(0,874)-(629,957)` (`g1`) und glitch2
  `(276,577)-(899,953)` (`g2`), mit derselben 2D-Autokorrelation (Lags>=8,
  max. `ac8`) und `speck`.
- **Positivkontrolle an den Melder-Screenshots** (`reports/konform/issue60/
  glitch1.jpg`/`glitch2.jpg`, auf 1280x960 skaliert): glitch1 Kachel
  `(480,840,160,120)` score **0,713** (`ac_x=0,79`, `ac_y=0,71`, speck
  0,31), Region `g1` ac8 **0,83**/speck **0,41**; glitch2 Kachel
  `(960,660,160,120)` score **0,751** (`ac_x=0,75`, `ac_y=0,75`, speck
  0,32), Region `g2` ac8 **0,65**/speck **0,53**. Der Detektor schlaegt auf
  beiden Melder-Bildern sicher an.
- **4-Streifen-Block:** Diff jedes Frames gegen den Vorgaenger; Block, wenn
  >30.000 Pixel wechseln und >95 % davon in `(0,0)-(321,241)` liegen.
  Kernbox `(0,0)-(319,239)` = **320x240 = 76.800 px**; Diff-Bbox inkl.
  Skalierungsrand `(0,0)-(321,241)` = 322x242 = 77.924 px (geaendert
  76.797..76.800 Kernpixel). Im nativen 4K-Inhalt (2880x2160, Faktor 2,25)
  entspricht das `(480,0)-(1199,539)` = 720x540 = **388.800 px**. Die vier
  senkrechten Streifen sind je 80 px breit, Trennspalten bei x=80,160,240
  (Spaltenmittel/Hochpass-Spitzen in allen Blockframes belegt).

### Ergebnis je Lauf (alle Frames maschinell gescannt; `messung_frames.csv` hat 0 Detektionen)

Lauf A (300 Zeitslots, 39 byte-eindeutige Frames):

| Frames | Zustand | Block | Block-Box / px | max Raster-score | Raster-Box | `g1` max ac8/speck | `g2` max ac8/speck |
|---|---|---|---|---:|---|---:|---:|
| 0-73 | Raum 30 | nein | - | 0,095 | (240,360,160,120) | 0,10 / 0,04 | 0,07 / 0,19 |
| 74-85 | 30->29, Block | **ja** | (0,0)-(319,239) / 76.800 | 0,127 | (160,120,160,120) | 0,10 / 0,04 | 0,07 / 0,19 |
| 86-164 | Raum 29 | nein | - | 0,105 | (880,120,160,120) | 0,06 / 0,01 | 0,07 / 0,11 |
| 165-170 | 29->30, Block | **ja** | (0,0)-(319,239) / 76.800 | 0,124 | (160,180,160,120) | 0,06 / 0,01 | 0,06 / 0,11 |
| 171-299 | Raum 30 | nein | - | 0,107 | (400,600,160,120) | 0,10 / 0,04 | 0,06 / 0,20 |

Lauf B (300 Zeitslots, 29 byte-eindeutige Frames):

| Frames | Zustand | Block | Block-Box / px | max Raster-score | Raster-Box | `g1` max ac8/speck | `g2` max ac8/speck |
|---|---|---|---|---:|---|---:|---:|
| 0-71 | Raum 30 | nein | - | 0,095 | (240,360,160,120) | 0,10 / 0,04 | 0,07 / 0,19 |
| 72-139 | 30->13, Block | **ja** | (0,0)-(319,239) / 76.800 | 0,106 | (160,180,160,120) | 0,10 / 0,04 | 0,07 / 0,19 |
| 140-195 | Raum 13 | nein | - | 0,124 | (800,240,160,120) | 0,13 / 0,02 | 0,02 / 0,04 |
| 196-198 | 13->30, Block | **ja** | (0,0)-(319,239) / 76.800 | 0,132 | (160,180,160,120) | 0,13 / 0,01 | 0,02 / 0,03 |
| 199-299 | Raum 30 | nein | - | 0,083 | (400,0,160,120) | 0,10 / 0,04 | 0,07 / 0,19 |

Ueber alle 600 Zeitslots: **0 Raster-Detektionen** (max Raster-score 0,132
gegen Schwelle 0,30 und Positivkontrolle 0,713/0,751; ohne Speck-Filter
max 0,299 in Raum 13 bei (1120,120) mit speck 0,08). Auch in den beiden
Referenzrechtecken bleiben `ac8` <= 0,13 (Referenz 0,57-0,83) und `speck`
<= 0,20 (Referenz 0,41-0,53).

### Block-Zeitfenster

| Lauf | Wechsel | Blockframes | Dauer (30 fps) | Log `WAITCURSOR an`/`CURSORBLIT w=320` |
|---|---|---|---:|---|
| A | 30->29 | `f0074..f0085` | 12 Frames = 0,40 s | t=13414/13417 ms (ab TFF ~2,36 s = Slot ~71) |
| A | 29->30 | `f0165..f0170` | 6 Frames = 0,20 s | t=16429/16433 ms (ab TFF ~5,38 s = Slot ~161) |
| B | 30->13 | `f0072..f0139` | 68 Frames = 2,27 s | t=13370/13373 ms (ab TFF ~2,33 s = Slot ~70) |
| B | 13->30 | `f0196..f0198` | 3 Frames = 0,10 s | t=17407/17450 ms (ab TFF ~6,36 s = Slot ~191) |

Der Block erscheint jeweils wenige Frames nach `WAITCURSOR an`/`CURSORBLIT
w=320 h=224` und verschwindet mit dem Raumbild; Start-Block (Boot) lag mit
t=3,3 s vor dem Aufnahmebeginn bei 11,0 s und ist nicht in der Aufnahme.

## 4. Ergebnis und Grenzen

- **4-Streifen-Block: reproduziert** in allen vier Raumwechseln in 4K:
  18 Blockframes in Lauf A (12+6), 71 in Lauf B (68+3); Box Kern
  `(0,0)-(319,239)` = 320x240 = 76.800 px im 1280x960-Bild, nativ
  `(480,0)-(1199,539)` = 720x540 = 388.800 px im 2880x2160-Inhalt des
  3840x2160-Fensters.
- **Gepunktetes Raster/Checkerboard: nicht reproduziert.** In 600
  Zeitslots (A: 290 reale Frames, B: 297 reale Frames, 30-fps-CFR-Slots 300
  je Lauf) und allen 15x15-Kacheln je Frame keine Detektion ausserhalb des
  Blocks; die Positivkontrolle auf glitch1/glitch2 schlaegt mit 0,713/0,751
  klar an. Kein Frame zeigt in den umgerechneten Melder-Rechtecken eine
  Periodizitaet wie die Screenshots.
- **Grenzen:** Linux-Build mit `--opengl-mode=none`/SurfaceSDL, Xvfb ohne
  GLX; der OpenGL-Graphics-Manager des Windows-Melders ist hier nicht
  testbar. Das 4K-Fenster entstand durch externes X11-Resize des
  Standardfensters (kein `--window-size`, `--fullscreen` unbrauchbar ohne
  WM). Capture nominal 30 fps mit 290/297 realen Frames in 10 s (CFR-Slots
  300). Nur diese eine 4K-Konfiguration; keine Aussage zu Windows/OpenGL.

Belege im Branch: `reports/sicht/60-raster4k/messung_frames.csv` (600
Zeilen, alle Frames) und 8 PNGs:
`A_f073_raum30_floor.png`, `A_f074_block_30zu29.png`,
`A_f120_raum29_floor.png`, `A_f165_block_29zu30.png`,
`A_f171_raum30_nach.png`, `B_f072_block_30zu13.png`,
`B_f140_raum13_floor.png`, `B_f196_block_13zu30.png`.
Rohdaten/Logs/Rohvideo nur unter `/opt/data/cache/scratch/opencode/raster4k-A|B/`.
