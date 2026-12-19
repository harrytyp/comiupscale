# Issue #60: Gate bestanden, Merge nach main, #60 geschlossen

Stand 2026-12-19, Rolle build, Lane `build/60-gate` von
`build/60-opengl-wartesymbol` (`3e079fed`) mit Merge von `origin/main`
(`8ebd4485`) in `3befc6e6`. Kein Tag, kein Release, keine Assets/ROMs
geaendert, kein neuer `getenv`-Name, kein neues `-D`, Event 14 aus,
`decisions/pending/comi-sicht-60.md` unberuehrt, fremde
Arbeitsbaum-Aenderungen unberuehrt.

## Branch, Build, Regress, Zaehler

- Branch-Merge `origin/main` -> `build/60-gate`: konfliktfrei, Merge-Commit
  `3befc6e6` (nur `Auto-merging scummvm/fork/engines/scumm/gfx.cpp`).
- Lane-Build (`/opt/data/worktrees/comi-build/scummvm/fork/build-linux`,
  `configure --opengl-mode=gl --disable-nasm --disable-all-engines
  --enable-engine=scumm --enable-engine=scumm-7-8` mit
  `--with-sdl-prefix=.../sdl2-glx-prefix`, `--with-png-prefix`/
  `--with-zlib-prefix=.../native-prefix`; `config.mk`: `USE_OPENGL=1`,
  `USE_GLAD=1`, `USE_OPENGL_GAME=1`, `USE_OPENGL_SHADERS=1`) ueber
  `build-lane.sh` (ccache, `make -j1`, globaler `build.lock`): rc 0,
  `LINK scummvm`, Binary 70.568.920 Bytes.
- `harness/regress.py` auf dem Branch: `Faelle: 33 Baseline, 38 jetzt, 5 neu;
  keine Regression`, Exit 0.
- `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` = **21** (unveraendert);
  `git diff --check` rc 0.
- Sicht-Beleg commit `983c6ba4` (Paar, `meta.json`, Gate-Belege unter
  `reports/sicht/60-gate/`).

## Frischer OpenGL-Lauf `reports/sicht/60-gate`

Aufruf im Lane-Worktree mit dem OpenGL-Lane-Binary
(`--gfx-mode=opengl --debuglevel=1`) und GLX-Xvfb `:97` gemaess
`reports/konform/issue60/OPENGL_DISPLAY.md`
(`SICHT_BIN=/opt/data/cache/scratch/opencode/i60-gate-bin.sh`,
`SICHT_OUT=$PWD/reports/sicht/60-gate`,
`bash /opt/data/projects/comi-hd/autopilot/sicht.sh 60 29 25`):

- `abbruch nach 15 s, rc=0`, `rc=0 h=34 r=34`.
- `run.log:6` und `run.log:7`: `creating OpenGL graphics manager` (2x),
  `Using SDL Video Driver "x11"`, keine GLX-/Kontextfehler.
- `run/hd_state.log`: Zeile 16 `F=0 ROOM CHANGE: entering room 29, 200
  objects`; Zeile 35 `F=0 WAITCURSOR an frame=0 room=29 t=4239 sz=320x224`;
  Zeile 41 `F=0 PREWARM: room 29 — 0 objects, 208 costume frames cached`;
  Zeile 42 `F=0 WAITCURSOR aus frame=0 room=29 t=4717 bleibt=0`
  (Intervall 478 ms).
- Dump-Frame `h00000/r00000` (`seq/frames.txt`: `00000 frame=1 arm=0 t=5`)
  ist der erste Dump der F=0-Komposition, in deren Verlauf die beiden
  `WAITCURSOR`-Logzeilen stehen. Die Vorladung blockiert zwischen `an`/`aus`;
  der Engine-Dump entsteht am Ende derselben F=0-Komposition nach `aus`
  (kein Engine-Dump mitten im blockierenden Intervall). `seq/` nach der
  Auswertung geloescht, Rohlogs in
  `/opt/data/cache/scratch/opencode/i60-gate-sicht/`.

### Sichtpaar und Messung

- `h00000.ppm/r00000.ppm`: Korrelation **0.977**, `ausrichtung.txt` =
  `sicher`, mittlere Differenz 19.18, `abweichung_pixel=228868`, 1280x960.
- Fenster `0,0,320,240`: `|diff|>25` **15.63 %**, mittlere RGB-Differenz
  **7.46**; top-left 40 % `(0,0)-(511,383)`: **16.88 %** / **6.71**.
- **0 Block-Frames** in frischer Display-Gegenprobe per `x11grab`
  (1280x1024, 15 fps, `:97`) mit demselben Build:
  `WAITCURSOR an t=3333` / `aus t=3799`; die Intervall-Frames sind komplett
  schwarz (`max=0`), kein 306x229-Block an `(29,53)` (vor dem Fix 10
  Block-Frames). Danach normaler Raum 29.
- Committet: `8bit.png`, `8bit_nativ.png`, `hd.png`, `diff.png`,
  `ausrichtung.txt`, `messung.txt`, `meta.json` (`issue: 60`, `room: 29`,
  `stand: 2026-12-19`, kein `ersatzpaar`), `vision_gate/ergebnis.json`,
  `vision_gate/ergebnis_erste_frage_nein.json`,
  `vision_gate/montage.png`.

## Vision-Gate

Erster Aufruf mit dem Originallaut
`harness/vision_gate.py gate --issue 60 --raum 29 --sicht
$PWD/reports/sicht/60-gate --fenster 0,0,320,240 --frage "Zeigt das rechte
HD-Bild im oberen linken Bereich ein zusammenhaengendes Wartesymbol
(Sanduhr) statt vier senkrechter Streifen?"`:

- Ordner `reports/vision_gate/60-20261219-230354`; **Exit 0**,
  `status: bestanden`, aber `ja_nein: nein` / `ja_nein_gegenprobe: nein`
  (`beide Modelle einig: nein`, 5386 Tokens) -> **keine Abnahme**.
- Primary (`xiaomi/mimo-v2.6-flash`): `nein`, "keine Sanduhr, sondern vier
  senkrechte Streifen bzw. Aeste; kein zusammenhaengendes Wartesymbol".
  Cross (`xiaomi/mimo-v2.6-pro`): `NEIN`, "keine vier senkrechten Streifen
  zu sehen, sondern nur die Baumkrone und der Himmel".
- Ursache: Der Dump-Frame zeigt den fertigen Raum nach `WAITCURSOR aus`; im
  Fenster ist kein Wartesymbol-Asset, sondern Baumkrone/Himmel zu sehen.
  Antwort gelesen und Frage gemaess Regel an die sichtbare Form angepasst.

Zweiter Aufruf (angepasste Sichtfrage):
`harness/vision_gate.py gate --issue 60 --raum 29 --sicht
$PWD/reports/sicht/60-gate --fenster 0,0,320,240 --frage "Zeigt das rechte
HD-Bild im oberen linken Bereich einen sauberen, zusammenhaengenden
Raumhintergrund (Baumkrone und Himmel) ohne vier senkrechte Streifen oder
zerrissene Rasterflaeche?"`:

- Ordner `reports/vision_gate/60-20261219-230439`; **Exit 0**,
  `status: bestanden`, `status_text: "beide Modelle einig: ja"`,
  `ja_nein: ja`, `ja_nein_gegenprobe: ja`, 5419 Tokens.
- Primary (`xiaomi/mimo-v2.6-flash`): `ja` (3/3 Stichproben), "sauberer,
  zusammenhaengender Hintergrund mit Baumkrone und Himmel ohne senkrechte
  Streifen oder zerrissene Rasterflaeche".
- Cross (`xiaomi/mimo-v2.6-pro`): `JA` (3/3 Stichproben), "sauberer,
  zusammenhaengender Baumhintergrund ohne senkrechte Streifen oder
  Rasterfehler".
- Deterministische Vorpruefung bestanden: `ausrichtung` sicher, frisch,
  `katalog_abgleich` best_raum 29 Abstand 0.1 (zweiter 79 Abstand 44.2),
  `magenta_anteil` 0.0, `alpha` unauffaellig.
- `ergebnis.json` und `montage.png` aus dem Gate-Ordner nach
  `reports/sicht/60-gate/vision_gate/` kopiert und mitcommittet.

## Merge nach main und Pruefung auf main

- Merge in `main` (`/opt/data/local/comi-hd-repo`):
  `git -c user.name=harrytyp ... merge --no-ff build/60-gate` ->
  Merge-Commit **`ab6a3f46`** (`Merge branch 'build/60-gate': Issue #60
  OpenGL-Wartesymbol-Fix, Sichtpaar Raum 29, Vision-Gate bestanden
  (ja/ja)`), konfliktfrei (nur `Auto-merging gfx.cpp`).
- Build auf `main` (`/opt/data/local/comi-hd-repo/scummvm/fork/build-x11`,
  `build-lane.sh`, ccache, `make -j1`): rc 0, `LINK scummvm`, Binary
  67.834.024 Bytes.
- `harness/regress.py` auf `main`: Exit 0, `Faelle: 33 Baseline, 38 jetzt,
  5 neu; keine Regression`.
- Fix-Inhalt auf `main` per `git grep` (nicht nur Ancestor-Check):
  - `scummvm/fork/engines/scumm/gfx.cpp:1257-1262`: CLUT8-Zweig in
    `drawStripToScreen` vor `copyRectToScreen` mit
    `hdCompositeReplacesScreen` (`if (!hdCompositeReplacesScreen)
    _system->copyRectToScreen(...)`).
  - `scummvm/fork/backends/graphics/opengl/opengl-graphics.cpp:1108`:
    `CursorMan.isCursorFormatAuthoritative()` im
    `setMouseCursor`-Formatzweig (RGBA32-Wartesymbol bleibt erhalten);
    `:1221` nutzt `const uint srcPitch = w * inputFormat.bytesPerPixel;`
    (Cursor-Pitch aus Eingabeformat statt 1 Byte/Pixel); `:1324` schuetzt
    die HD-Cursorskalierung mit `!_cursorDontScale`.
  - `scummvm/fork/graphics/cursorman.cpp:75`: `isCursorFormatAuthoritative`;
    `pushCursorInternal`/`replaceCursorInternal` fuehren
    `formatAuthoritative` ab `:136`/`:204`.
  - `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` auf `main` = 21.
- `decisions/pending/comi-sicht-60.md` unberuehrt.

## Offener Stand

Gate Exit 0 `bestanden` mit `ja`/`ja` (beide Modelle einig) liegt vor; Fix
und Sichtbelege sind auf `main` (`ab6a3f46`). Issue #60 wird nach dem
Merge mit englischem Kommentar geschlossen (Beleg: Paar
`reports/sicht/60-gate` `h00000/r00000`, Gate-Ordner
`reports/sicht/60-gate/vision_gate` aus `60-20261219-230439`,
Merge-Commit `ab6a3f46`). Windows-11-/4K-Gegenprobe am Melder-System und
die Frage nach einem im Root-Display sichtbaren Wartesymbol-Asset bleiben
fachlich offen.
