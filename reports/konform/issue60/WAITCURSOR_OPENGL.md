# Issue #60 Teil 16: Wartesymbol-Fix mit OpenGL-Linie kombiniert, Raum 29 ohne 4-Streifen-Block

Stand 2026-12-19, Rolle build, Branch `build/60-opengl-wartesymbol` von
`build/60-opengl-display` (`9a02c197`) mit Merge von `fix60-wartesymbol`
(`eabc7a85`, enthaelt `0a3be04a`) in `8a6dd47e`. Kein Merge nach main, kein
Push, kein Tag, keine Assets/ROMs geaendert, keine Issue-Kommentare, #60
bleibt OFFEN.

## Ergebnis

Der 4-Streifen-Block im `WAITCURSOR`-Intervall ist im echten OpenGL-Lauf
Raum 29 mit dem kombinierten Fix verschwunden: die zusaetzliche
Display-Aufnahme (x11grab 1280x1024, 15 fps, `:97`) zeigt im Intervall
`WAITCURSOR an t=3449` bis `aus t=3980` **0 Block-Frames** (vorher im
Teil-15-Lauf ohne den Fix 10 Frames mit 306x229-Block an `(29,53)`). Der
erste HD/8-Bit-Dump der F=0-Komposition (`h00000`/`r00000`) ist sauber
(Korrelation 0.977, `ausrichtung.txt` sicher).

## Branch und Merge

- `build/60-opengl-display` Kopf beim Start geprueft: `9a02c197`.
- `git merge --no-ff fix60-wartesymbol` sauber (nur `Auto-merging
  scummvm/fork/engines/scumm/gfx.cpp`), Merge-Commit `8a6dd47e`; keine
  Kollision, kein stilles Aufloesen.
- `gfx.cpp` enthaelt beide Aenderungen: `hdCompositeReplacesScreen` in
  `drawStripToScreen()` (`gfx.cpp:1257-1262`) und den OpenGL-Cursor-Fix
  (`isCursorFormatAuthoritative()` in `opengl-graphics.cpp`).

## Build, Regress, Zaehler

- Frisch konfiguriert in `scummvm/fork/build-linux` mit
  `--opengl-mode=gl --disable-nasm --disable-all-engines --enable-engine=scumm
  --enable-engine=scumm-7-8 --with-sdl-prefix=.../sdl2-glx-prefix
  --with-png-prefix=.../native-prefix --with-zlib-prefix=.../native-prefix`;
  `config.mk`: `USE_OPENGL=1`, `USE_GLAD=1`, `USE_OPENGL_GAME=1`,
  `USE_OPENGL_SHADERS=1`.
- Build ueber `build-lane.sh` (ccache, `make -j1`, globaler `build.lock`):
  rc 0; Binary `scummvm/fork/build-linux/scummvm` (70.568.832 Bytes).
- `nm -C` auf das Binary: `Graphics::CursorManager::isCursorFormatAuthoritative()
  const` vorhanden, `Scumm::ScummEngine::drawStripToScreen(...)` vorhanden.
- `harness/regress.py` (im Haupt-Repo `/opt/data/local/comi-hd-repo`):
  `Faelle: 33 Baseline, 38 jetzt, 5 neu; keine Regression`, Exit 0.
- `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` = **21** (kein neuer
  Schalter).
- `git diff --check` rc 0.

## Anzeige und frischer OpenGL-Lauf Raum 29

- GLX-Xvfb `:97` (`1280x1024x24`, `+extension GLX -iglx`) mit Mesa
  swrast/llvmpipe aus den vorhandenen Pfaden; `XListExtensions` enthaelt
  `GLX`. Nichts systemweit installiert.
- Wrapper wie in `OPENGL_DISPLAY.md` (`DISPLAY=:97`,
  `--gfx-mode=opengl --debuglevel=1`, `LIBGL_ALWAYS_SOFTWARE=1`,
  `GALLIUM_DRIVER=llvmpipe`, `HD_STATE_LOG=1`) mit dem Lane-Binary.
- Aufruf `SICHT_BIN=<wrapper> SICHT_OUT=$PWD/reports/sicht/60-waitcursor-opengl
  bash /opt/data/projects/comi-hd/autopilot/sicht.sh 60 29 25`:
  `abbruch nach 15 s, rc=0`, `rc=0 h=34 r=34`.
- `run.log`: `Using SDL Video Driver "x11"`, 2x `creating OpenGL graphics
  manager`, keine GLX-/Kontextfehler.
- `hd_state.log`: Zeile 16 `F=0 ROOM CHANGE: entering room 29, 200 objects`;
  Zeile 35 `F=0 WAITCURSOR an frame=0 room=29 t=4027 sz=320x224`; Zeile 42
  `F=0 WAITCURSOR aus frame=0 room=29 t=4921 bleibt=0` (Intervall 894 ms);
  `CURSORBLIT` 0 (Marker nur im SurfaceSDL-Pfad).
- `seq/frames.txt`: `00000 frame=1 arm=0 t=5`. Die Vorladung blockiert im
  Intervall; der Dump `h00000`/`r00000` entsteht am Ende derselben
  F=0-Komposition (kein Engine-Dump mitten im Intervall).

### Sichtpaar (`reports/sicht/60-waitcursor-opengl/`)

- `h00000.ppm`/`r00000.ppm` (1280x960 bzw. 640x480 auf 1280x960 skaliert):
  Korrelation **0.977**, `ausrichtung.txt` = `sicher`, mittlere Differenz
  19.18, `abweichung_pixel=228868`.
- Fenster `0,0,320,240` (top-left 25 %): `|diff|>25` **15.63 %**, mittlere
  RGB-Differenz **7.46**; top-left 40 % `(0,0)-(511,383)`: **16.88 %** /
  **6.71**. Kein 4-Streifen-Block im fertigen HD-Komposit (wie bereits im
  Teil-15-Dump; der Block steckt nur im Zwischenstand waehrend WAITCURSOR).
- Committet: `8bit.png`, `hd.png`, `diff.png`, `ausrichtung.txt`,
  `messung.txt`, `meta.json` (`issue: 60`, `room: 29`, `stand: 2026-12-19`,
  kein `ersatzpaar`), `vision_gate/ergebnis.json`,
  `vision_gate/montage.png`; `seq/` und Rohlogs geloescht (Rohlogs in
  `/opt/data/cache/scratch/opencode/i60-openw-art-sicht/`).

### Echte Display-Aufnahme waehrend WAITCURSOR

Zusaetzlicher Lauf mit demselben Wrapper auf `:97`, x11grab
`1280x1024` bei 15 fps (`/opt/data/cache/scratch/opencode/i60-openw-art-display/`,
Rohdaten nicht versioniert). Log dieselbe Abfolge `WAITCURSOR an frame=0
room=29 t=3449` / `aus frame=0 room=29 t=3980`.

- 105 Frames extrahiert. Im Intervall sind die Frames 52..65 komplett
  schwarz (`mean=0.00`), danach ab Frame 66 normaler Raum 29.
- **0 Block-Frames** mit dem 306x229-Block `(29,53)-(335,282)` aus Teil 15
  (dort waren es 10 Frames 57..66 mit vier senkrechten Segmenten, Periode
  77 px, Korrelation zum Wartesymbol-Asset -0.04).
- Beobachtung: Beim Direktstart (`--boot-param=29`) ist der Schirm waehrend
  des Intervalls schwarz, weil noch kein vorheriger gueltiger HD-Stand
  existiert; ein gezeichnetes Stundenglas ist in der Root-Aufnahme nicht
  sichtbar. Der 4-Streifen-Block ist in keinem Frame mehr vorhanden.

## Vision-Gate

Aufruf:
`/opt/data/local/comi-hd-repo/venv/bin/python3 harness/vision_gate.py gate
--sicht reports/sicht/60-waitcursor-opengl --issue 60 --raum 29
--fenster 0,0,320,240 --frage "Zeigt das rechte HD-Bild im oberen linken
Bereich ein zusammenhaengendes Wartesymbol (Sanduhr/Uhr) ohne vier senkrechte
Streifen oder zerrissene Rasterflaeche?"`

- **Exit-Code 2** (`status: unklar`, `status_text: "primaeres Modell nicht
  erreichbar"`), keine Abnahme.
- Beide Modelle `xiaomi/mimo-v2.6-flash` und `xiaomi/mimo-v2.6-pro` mit
  `RATE_LIMITED` (Wochenlimit, Reset `2026-12-21T10:30:40.347Z`, 0 Tokens).
- Deterministische Vorpruefung bestanden: `ausrichtung` sicher, frisch,
  `katalog_abgleich` best_raum 29 Abstand 0.1 (Raum 29 Abstand 0.1),
  `magenta_anteil` 0.0.
- `ergebnis.json` und `montage.png` nach
  `reports/sicht/60-waitcursor-opengl/vision_gate/` kopiert und committet.

## Offener naechster Schritt

1. Vision-Gate nach Ablauf des Rate-Limits (`2026-12-21T10:30:40Z`) erneut
   auf `reports/sicht/60-waitcursor-opengl` ausfuehren; nur Exit 0 ist die
   Abnahme, Exit 2 bleibt unklar.
2. Erst nach Gate-Exit-0 (oder Koljas Entscheidung) Branch
   `build/60-opengl-wartesymbol` mergen und #60 schliessen.
3. Windows-11-/4K-Gegenprobe beim Melder sowie die Frage, ob das
   Wartesymbol-Asset selbst (nicht nur der entfernte 4-Streifen-Block) im
   OpenGL-Pfad sichtbar sein soll, bleiben offen.

## Pruefstand

- `main` lokal unveraendert (`ba07beca`), kein Push, kein Merge nach main,
  kein Tag, keine Issue-Kommentare, keine Asset-Aenderung, keine
  Systempakete installiert; fremde Arbeitsbaum-Aenderungen
  (`FixFiles.bat`-EOL, `opencode.json`, `run/`) unberuehrt.
