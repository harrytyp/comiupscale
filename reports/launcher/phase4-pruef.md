# Phase 4.4: Sichtpruefung und Engine-Regression des HD-Tabs

Lane `/opt/data/worktrees/comi-b`, Branch `hd-tab`, geprueft `24e6a0fa` auf Basis
`origin/main` `f73dcb21`/Merge-Basis `6e438e3d`. Verbindlicher Umfang:
`docs/LAUNCHER_PLAN.md:354-357` (Task 4.4). Kein Code geaendert, kein Push, kein Merge,
kein neues `-D`, kein neues `getenv`.

## Ergebnis in Zahlen

- `make -j1 test`: Exit `0`, **410 Tests** (`reports/launcher/phase4-pruef/logs/make-test.log`).
- 8-Bit-/HD-Paar Raum 19, Frame 80: HD-Dump `1280x960`, **189.757 Farben**; 8-Bit-Dump
  `640x480`, 206 Farben; Abstand 8-Bit gegen HD **13,19 %** Pixel mit RGB-Summe > 25
  (40.512 von 307.200), mittlere absolute Abweichung 5,47 je Kanal.
- Musik-Trace: `hq_music=true` **1** Open auf `<hd>/audio/36 A Piratey Show.wav`,
  `hq_music=false` **0** Oeffnungen von `<hd>/audio/*.wav`.
- `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` vorher **21**, nachher **21**.
- Score-Zahlen `issues`, `luecken`, `hd_objekte`: dieser Vorlauf bewegt keine davon
  (drei Zahlen unveraendert; `state.json` nicht angefasst).

## 1. Tests und Build

### CxxTest

Befehl im bestehenden Build:

```
cd scummvm/fork/build-x11 && flock /opt/data/projects/comi-hd/autopilot/build.lock make -j1 test
```

Exit `0`, Ausgabe `Running cxxtest tests (410 tests)...OK!`. Log:
`reports/launcher/phase4-pruef/logs/make-test.log`. Die neuen Tab-/Config-Tests aus 4.1-4.3
sind damit weiter gruen (`scummvm/fork/test/engines/scumm/hd_settings.h:183-245`).

### `build/build-all.sh native`

Befehl: `bash build/build-all.sh native` (Log `reports/launcher/phase4-pruef/logs/build-all-native.log`), Exit `127`,
kein `build/out/scummvm`. Grund: `bash build/install-deps.sh --check` meldet
`[FEHLT]  libpng-dev` (Exit `1`, Log `reports/launcher/phase4-pruef/logs/install-deps-check.log`), der anschliessende
apt-Aufruf scheitert ohne Root am Paketlisten-Lock:

```
E: Could not open lock file /var/lib/apt/lists/lock - open (13: Permission denied)
E: Unable to lock directory /var/lib/apt/lists/
build/build-all.sh: line 94: error: command not found
```

Die letzte Zeile ist zusaetzlich ein Fehler im Skript selbst: `build/build-all.sh:94` ruft
`error` statt der definierten Funktion `err` (`build/_common.sh:33`), nachdem
`build/install-deps.sh` mit Exit 1 abgebrochen ist (`build/build-all.sh:90-95`).
Reproduktion: `bash build/install-deps.sh --check; bash build/build-all.sh native`.
Die Engine-Tests und -Laeufe nutzen deshalb weiter das vorhandene
`scummvm/fork/build-x11/scummvm` aus `24e6a0fa`.

## 2. Engine-Laeufe 8-Bit gegen HD (`hd_enabled=false/true`)

Test-INIs: `reports/launcher/phase4-pruef/ini/scummvm-aus.ini` und
`scummvm-an.ini` (Domain `comi`, `engineid=scumm`, `gameid=comi`, `path` Lane-`game`,
`hd_path` Linux-Pack `/opt/data/local/comi-hd-repo/release/linux/hd`, `hq_music=false`).
Gemeinsame Laufparameter: Raum 19 per `--boot-param=19`, `HD_FIXED_DELTA=20`, `-d 1`
( damit `debug(1)`-Zeilen im Log stehen), eigenes Xvfb, Fenster `640x480`.

### `hd_enabled=false` (Lauf `hdtab-aus-19`)

Befehl (aus `reports/launcher/phase4-pruef/runs/hdtab-aus-19`):

```
DISPLAY=:95 HD_FIXED_DELTA=20 HD_EXIT_AFTER=180 timeout -k 5 60 \
  /opt/data/worktrees/comi-b/scummvm/fork/build-x11/scummvm -d 1 \
  --config=.../ini/scummvm-aus.ini --savepath=$PWD --path=.../game --boot-param=19 comi
```

Exit `0` (Log `reports/launcher/phase4-pruef/logs/hdtab-aus-19-run.log`, 16 s). Belege:
- Keine Zeile `HDAssetManager: HD path set to` im Log (`grep -c` = 0); der Pfad wird
  wegen `hd_enabled=false` gar nicht gesetzt. Stattdessen
  `ScummEngine: HD mode disabled (hd_enabled=false), starting in 8-bit`
  (`scummvm/fork/engines/scumm/scumm.cpp:1009-1023`; die HD-Pfad-Zeile entsteht nur in
  `HDAssetManager::setHDPath`, `scummvm/fork/engines/scumm/hd_asset_manager.cpp:63`).
- Kein HD-Komposit: `renderHDComposite()` laeuft nur mit HD-Hintergrund
  (`scummvm/fork/engines/scumm/gfx.cpp:853-862`), daher entstehen weder `h*.ppm` noch
  `r*.ppm` (0 HD-Dumps, 0 HD-Objekte). Der 8-Bit-Fenster-Screenshot
  `reports/launcher/phase4-pruef/bilder/hdtab-aus-19-8bit.png` (640x480, 206 Farben, Palette) hat zum HD-Dump
  (auf 640x480 skaliert) 40.512 von 307.200 Pixeln = **13,19 %** mit RGB-Summe > 25,
  mittlere RGB-Summendifferenz 16,40, mittlere absolute Abweichung 5,47 je Kanal. Gegen
  die 8-Bit-Referenz `r00003.ppm` desselben HD-Laufs: Korrelation 0,989, nur 2.355 Pixel
  = 0,77 % > 25 (Mauszeiger/Animation), also gleicher Raum-/Spielzustand.

### `hd_enabled=true` (Lauf `hdtab-an-19`)

Befehl (aus `reports/launcher/phase4-pruef/runs/hdtab-an-19`):

```
DISPLAY=:97 HD_CAPTURE_ROOM=19 HD_DUMP_SEQ=1 HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=20 \
  HD_FIXED_DELTA=20 HD_EXIT_AFTER_SHOTS=4 HD_DUMP_DIR=$PWD/dumps timeout -k 5 60 \
  /opt/data/worktrees/comi-b/scummvm/fork/build-x11/scummvm -d 1 \
  --config=.../ini/scummvm-an.ini --savepath=$PWD --path=.../game --boot-param=19 comi
```

Exit `0` (Log `reports/launcher/phase4-pruef/logs/hdtab-an-19-run.log`). Belege:
- Die Zeile `HDAssetManager: HD path set to /opt/data/.../release/linux/hd` steht genau
  einmal im Log (`hd_asset_manager.cpp:63`), zusaetzlich `HDAssetManager: HD mode ENABLED`
  (`hd_asset_manager.cpp:79`) und `ScummEngine: HD path from domain:comi`
  (`scumm.cpp:1032`).
- Dumps `h00000..h00003.ppm`/`r00000..r00003.ppm`, Frame-Takt laut
  `reports/launcher/phase4-pruef/logs/hdtab-an-19-frames.txt`: Frames 20, 40, 60, 80 (`arm=0`, t=400..1600 ms).
  Gewaehltes Paar: Frame 80 (`h00003`/`r00003`). HD-Dump `1280x960` = 1.228.800 Pixel,
  **189.757 eindeutige Farben** (RGB-Mittel 102,99/61,95/29,54); 8-Bit-Referenz `r00003`
`640x480`, 222 Farben. HD gegen 8-Bit-Referenz (Vollaufloesung, 8-Bit auf 1280x960
skaliert): 233.433 Pixel = 19,00 % mit RGB-Summe > 25; Korrelation der auf 640x480
skalierten HD-Aufnahme gegen die 8-Bit-Referenz 0,982.
- Bilder in `reports/launcher/phase4-pruef/bilder/`: `hdtab-aus-19-8bit.png`,
  `hdtab-an-19-hd.png`, `hdtab-an-19-ref-8bit.png`, `hdtab-paar-diff.png` (rot = >25).

## 3. Musik (`hq_music=false` gegen `hq_music=true`)

Test-INIs: `reports/launcher/phase4-pruef/ini/scummvm-musik-aus.ini` (`hq_music=false`) und `scummvm-musik-an.ini`
(`hq_music=true`), beide `hd_enabled=true`, Domain `comi`, `hd_path` vollstaendiges
Audio-Pack `/opt/data/local/comi-hd-repo/release/windows/hd` (Raum 19 spielt Cue
`1272-P~1.IMX` = `36 A Piratey Show`, `imuse_digi/dimuse_extmusic_table.h:38`; das
Linux-Pack enthaelt nur `01 The Adventure Continues.wav`, das Windows-Pack die 68 WAVs).
Gleiche Parameter `--boot-param=19`, `HD_FIXED_DELTA=20`, `-d 1`, `HD_DUMP_SEQ=1`,
`HD_CAPTURE_STEP=20`, `HD_EXIT_AFTER_SHOTS=4`. Datei-Trace per
`LD_PRELOAD`-open/fopen-Shim (kein `strace` im Image) mit `TRACE_OPEN_LOG`.

- `hq_music=false` (`hdtab-musik-aus-19`): Exit `0`, Trace `reports/launcher/phase4-pruef/logs/hdtab-musik-aus-19-open_trace.log`
  enthaelt **0** Zeilen mit `/audio/`, Log `reports/launcher/phase4-pruef/logs/hdtab-musik-aus-19-run.log` keine
  `HQ-MUSIC`-Zeile. Grund: `tryPlayExternalMusic()` kehrt bei `!_vm->_hqMusic` sofort
  zurueck (`imuse_digi/dimuse_sndmgr.cpp:305-310`, Aufruf `:207-208`); zusaetzlich ist der
  iMUSE-Stumm-Schalter in `BundleMgr::readFile()` an `_vm->_hqMusic` gebunden
  (`imuse_digi/dimuse_bndmgr.cpp:466-481`), hier also aus. Keine Aussage ueber die
  Hoerbarkeit der Originalmusik, nur ueber die WAV-Oeffnungen.
- `hq_music=true` (`hdtab-musik-an-19`): Exit `0`, Trace
  `reports/launcher/phase4-pruef/logs/hdtab-musik-an-19-open_trace.log` enthaelt **1** Datei-Oeffnung:
  `fopen /opt/data/local/comi-hd-repo/release/windows/hd/audio/36 A Piratey Show.wav`;
  Log `reports/launcher/phase4-pruef/logs/hdtab-musik-an-19-run.log`:
  `HQ-MUSIC: playing external .../audio/36 A Piratey Show.wav for cue 1272-P~1.IMX (mixer active=1)`
  (`imuse_digi/dimuse_sndmgr.cpp:323-355`, Meldung `:354`). Mit `_hqMusic=true` wird in
  `dimuse_bndmgr.cpp:466-481` der iMUSE-Track stummgeschaltet, damit er nicht ueber dem
  externen Stream laeuft.

## 4. Tab-Screenshots, HTML und Abgrenzung

Die vier bereits aus 4.3 vorhandenen Tab-Screenshots liegen unveraendert in
`reports/launcher/phase4-hd-tab/` und als Kopie in
`reports/launcher/phase4-pruef/bilder/`:
- `comi-hd-tab-standard-800x600-en.png` (COMI, Standard, Tab `HD`)
- `comi-hd-tab-lowres-320x200-overlay640x480-en.png` (COMI, Lowres)
- `monkey-no-hd-tab-standard-800x600-en.png` (Nicht-COMI, kein HD-Tab)
- `monkey-no-hd-tab-lowres-320x200-overlay640x480-en.png` (Nicht-COMI, Lowres)

Tab/Aufbau unveraendert gemaess
`gui/editgamedialog.cpp:325-353,565-571,706-738`, `engines/scumm/metaengine.cpp:703-727`,
`engines/scumm/hd_settings.cpp:84-97`; nichts davon angefasst.

Allein stehende deutschsprachige HTML fuer Kolja:
`reports/launcher/phase4-pruef/index.html` (relative Bild-/Logpfade, kein Netz, keine
externen Schriften).

Nicht angefasst: Tab-Code, Layouts, `default.inc`, `scumm.cpp`-Aufloesung, Fade-/Engine-
Verhalten, `gfx.cpp`, Assets, Bilder der Vorgaengerlaeufe, andere Issues/Tasks,
`state.json`. Kein Push, kein Merge, kein `git clean`.

Naechster Schritt: Kolja sichtet `reports/launcher/phase4-pruef/index.html` und gibt den
Push von `hd-tab` frei; danach Merge von `hd-tab` nach `main`, danach Etappe M3
(`docs/MASKEN-MODELL.md`) bzw. Issue-Abschluss mit Sichtpaar - M3 bleibt bis zur
Entscheidung `comi-maskenmodell` gesperrt. Offen aus diesem Lauf: `build/build-all.sh native`
braucht `libpng-dev` bzw. Root/`--no-deps`-Umgebung und sollte die `error`/`err`-Zeile in
`build/build-all.sh:94` korrigieren.
