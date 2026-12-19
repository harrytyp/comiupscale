# Build-/Emulationsbericht Issue #36: Sicht Raum 9 frisch, Gate bestanden, Merge

Datum: 2026-12-19. Rolle: build. Branch `issue36-brett-text` (Basis `7b542209`), Merge auf
`origin/main` `789c8b41` als `1022ca3b`. Issue #36 bleibt OPEN; Abnahme bei Kolja.

## Ausgangslage
- Vorheriger Sichtlauf `36-brett` war an Vision-Gate Exit 3 gescheitert
  (`raum_bild_passt_nicht`: HD-Bild Raum 26 statt 9). Branch `issue36-brett-text` Kopf vor
  dieser Lane `59677208` mit Fix `ae783782` (2.6c), `016b01d2` (`getPixels(0, 0)`) und
  `d4f6f830` (hdAlphaMask blockiert Text-Rueckholung nicht).

## Frischer Sichtlauf Raum 9
- Lane-Binary `scummvm/fork/build-x11/scummvm` im Worktree konfiguriert
  (`../configure` mit Parametern aus main-`config.mk`: `--opengl-mode=none --disable-nasm
  --disable-all-engines --enable-engine=scumm --enable-engine=scumm-7-8 --with-sdl-prefix=/opt/data/tmp/sdl-x11
  --with-png-prefix=/opt/data/local/comi-hd-repo/build/install/native-prefix
  --with-zlib-prefix=/opt/data/local/comi-hd-repo/build/install/native-prefix`) und mit
  `ccache` (`CCACHE_DIR=/opt/data/cache/ccache`) ueber den Wrapper gebaut, rc 0.
- Lauf mit `SICHT_OUT="$PWD/reports/sicht/36-brett"`, `SICHT_BIN` auf das Lane-Binary,
  `SCUMMVM_SAVEPATH=/opt/data/local/comi-hd-repo/reports/konform/issue61/raum9_run/saves`,
  `HD_STATE_LOG=1 HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=12 HD_CAPTURE_INV=1`,
  `SICHT_FRAMES=40 SICHT_TICKS=200 SICHT_CMD_WARTE=8 SICHT_CMD_DELAY=2` und `SICHT_CMD`
  `load 16`, Wartezeit, `room 9`, Wartezeit, `key i`, Wartezeit, `gmove 140 208`
  (gesendete Befehle in `reports/sicht/36-brett/sicht_cmd.log`): rc 0, 40 h/r-Paare.
- Beleg `run/hd_state.log`: `F=0 ROOM CHANGE: entering room 9`, `F=35` Raum 26 nach
  `load 16` (LOAD slot=16 No error), `F=114 ROOM CHANGE: entering room 9` nach `room 9`;
  ab `F=304` `JEV SAY ... Heliumballons` und `FRAMESTATE mx=140 my=208 userPut=120 inv=1`;
  `hdRoom=9 curRoom=9` bis `F=487`. `step2.6g inv-board-blast-text: restored=0` (HD-Schrift
  zeichnet in diesem Lauf die 13 Glyphen in Schritt 2.7, `drawn=13`).
- `sicht.sh` waehlte automatisch `h00006/r00006` (frame=84, Raum 26, Korrelation 0.987) vor
  dem Raumwechsel. Fuer den Beleg wurde deshalb aus derselben frischen Sequenz das offene
  Raum-9-Hover-Paar `h00025/r00025` (frame=312, t=1560) gewaehlt; `h00025..h00039` sind
  pixelgleich (gleiche sha256 fuer h und r). `8bit.png`, `hd.png`, `diff.png`,
  `8bit_nativ.png`, `messung.txt` und `ausrichtung.txt` wurden daraus mit derselben
  Korrelationsformel wie `sicht.sh` erzeugt; `seq/` vor dem Commit geloescht.
- `ausrichtung.txt`: `sicher`, Paar `h00025.ppm/r00025.ppm`, Korrelation **0.946** (>= 0.8),
  mittlere Differenz 15.44, abweichende Pixel (>25) 182249. `meta.json`: issue 36, room 9,
  stand 2026-12-19, kein `ersatzpaar`.

## Vision-Gate
- Aufruf: `/opt/data/local/comi-hd-repo/venv/bin/python3 harness/vision_gate.py gate --issue 36 --raum 9 --fenster 400,760,480,120 --frage "Ist im rechten HD-Bild der Hover-Text ueber dem offenen Inventarbrett sichtbar, ohne dass das Brett verdeckt oder verschoben ist?" --sicht reports/sicht/36-brett`
- Ergebnis: **Exitcode 0, Status `bestanden`**. Beide Modelle einig `ja`
  (`xiaomi/mimo-v2.6-flash` primaer, `xiaomi/mimo-v2.6-pro` Gegenprobe): Hover-Text
  `Heliumballons` im rechten HD-Bild ueber dem offenen Inventarbrett sichtbar, Brett nicht
  verdeckt/verschoben. Raumkatalog-Abgleich: best_raum 9 (Abstand 32.4), zweiter 65 (34.8);
  Beschreibung Raum 9: "Zwei Figuren stehen im Innenraum eines Schiffes mit Kanone und Kugeln."
- `ergebnis.json` und `montage.png` unter `reports/sicht/36-brett/vision_gate/` committet;
  `index.html` per `sicht_html.py` mit Frage und drei Antwortoptionen gebaut. Abnahme bleibt
  bei Kolja.

## Merge, Build, Score
- Commit `f1d2f5b5` (Sichtbelege) auf `issue36-brett-text`; `git merge --no-ff
  issue36-brett-text` auf `origin/main` `789c8b41` ergab `1022ca3b`, keine Konflikte.
  Geaenderte Dateien: `scummvm/fork/engines/scumm/gfx.cpp` (Branch-Fix, keine neue
  Aenderung), `reports/konform/issue36/ebene.md`, `reports/sicht/36-brett/*`,
  `reports/sicht/merge-36-brett-report.md`. `grep -c getenv gfx.cpp` = 21 unveraendert;
  `git diff --check` rc 0.
- Build im Lane-Verzeichnis `scummvm/fork/build-x11` unter globalem `build.lock`:
  `flock /opt/data/projects/comi-hd/autopilot/build.lock make -j1`, rc 0.
- `git merge-base --is-ancestor 59677208 origin/main` rc 0; `origin/main` gepusht.
- Score unveraendert (Lauf 2026-12-19T00:36:16Z): COMI 12 offene Issues, 982 HD-Objekte,
  0 fehlende State-Dateien; PSP matched 5/5, SSIM 0.9922, FLIP 0.0536, Kanten 0.0642.
- `.reported`-Stem `comi-build_20261219-003627` eingetragen. Kein Tag, kein Release,
  kein Issue-Kommentar, keine geschlossenen Issues, keine Assets/Quelltext-Aenderung
  ausserhalb des Branch-Fixes, kein neuer `getenv`-Schalter.
