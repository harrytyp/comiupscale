# Merge-Pruefung 1218j (Issue #59, Branch `alligator59-anker`)

- Stand: 2026-12-18
- Lane-Branch mit frischem Beleg: `build/sichtbranches-1218j` (Report-Commit; nicht gemergt)
- Gepruefter Fix-Branch: `alligator59-anker` (`f467a308`, enthaelt Fix `5d631190`)
- Merge auf `main`: `e34073cb` (auf `origin/main` gepusht)
- Arbeitsbaum: `/opt/data/worktrees/comi-build`
- Rolle: build (Bauen, frischer Sichtlauf, Vision-Gate, Merge, Push, Bericht)

## Ausgangslage und Diff-Pruefung

- `git fetch origin`: `origin/main` beim Start `f7dd46d7` (nicht mehr `4b6592db`; README #40 war bereits gemergt).
- `alligator59-anker` bestand aus `5d631190` (Fix) und `f467a308` (Build-/Sichtbeleg `59-anker`), Basis `4b6592db`.
- Fuer die Diff-/Aufbaup lauf hatte der Build-Worktree den Branch `build/alligator59-fix-1218`: von `origin/main` (`f7dd46d7`) abgezweigt und `5d631190` ge-cherry-pickt (`b86b24d9`, als `harrytyp`).
  - `git diff --stat origin/main..HEAD`: genau `scummvm/fork/engines/scumm/gfx.cpp` (+22) und `reports/konform/BEFUND_59_FIX.md` (+144).
  - `git diff --check origin/main..HEAD`: rc 0, keine Ausgabe.
  - `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp`: `21` (unveraendert, kein neuer Schalter).
- `origin/main..alligator59-anker` direkt zeigte zusaetzlich die alten Basis-/Report-Unterschiede (24 Dateien) und `git diff --check origin/main..alligator59-anker` rc 2 (README-Leerzeile, `index.html` Trailing-Whitespace aus dem Report-Commit). Der Code-Commit `5d631190` selbst aendert nur die zwei erwarteten Dateien. Der Merge brachte keine Zuruecknahmen der README-/Doku-Aenderungen von `origin/main`; `git diff --stat HEAD^1..HEAD` zeigt Fix + Branch-Belege (18 Dateien).
- Fremde Aenderungen im Build-Worktree (`FixFiles.bat`, `opencode.json`, `run/`) blieben unangetastet und uncommittet. Im Haupt-Repo blieben die fremden Aenderungen (`reports/konform/issue65b/scummvm_issue65.ini`, `scripts/patches_manifest.txt`, untracked Dateien) unberuehrt.

## Build

- Konfiguration im Lane-Worktree `scummvm/fork/build-x11`:
  `../configure --opengl-mode=none --disable-nasm --disable-all-engines --enable-engine=scumm --enable-engine=scumm-7-8 --with-sdl-prefix=/opt/data/tmp/sdl-x11 --with-png-prefix=/opt/data/local/comi-hd-repo/build/install/native-prefix --with-zlib-prefix=/opt/data/local/comi-hd-repo/build/install/native-prefix`
  - rc 0, `USE_PNG = 1`, `ENABLE_SCUMM_7_8 = 1`.
- Build ueber `bash /opt/data/projects/comi-hd/autopilot/build-lane.sh "$PWD/scummvm/fork/build-x11"` (`flock build.lock`, `ccache gcc/g++`, `make -j1`; ccache 4.11.2 aus `/opt/data/cache/scratch/opencode/ccache-deb/root` in `PATH`/`LD_LIBRARY_PATH`):
  - rc 0, letzte Zeilen `LINK scummvm`.
  - Binary: `/opt/data/worktrees/comi-build/scummvm/fork/build-x11/scummvm` (67.957.144 Byte).
  - Build-Log lag nur im Scratch (`/opt/data/cache/scratch/opencode/issue59/build.log`), nicht im Commit.

## Frischer Sichtlauf Raum 30 (Zungenzug)

- Aufruf:
  `SICHT_BIN="$PWD/scummvm/fork/build-x11/scummvm" SICHT_OUT="$PWD/reports/sicht/59-fix" SICHT_CMD=$'act 7 711' bash /opt/data/projects/comi-hd/autopilot/sicht.sh 59 30`
- rc 0, `rc=0 h=33 r=33`; `run.log` Zeile 35: `WARNING: JEV HARNESS: SENTENCE verb=7 obj=711!`.
- `seq/` vor dem Commit geloescht; im Commit unter `reports/sicht/59-fix/` nur `8bit.png`, `hd.png`, `diff.png`, `ausrichtung.txt`, `messung.txt`, `meta.json`, `vision_gate/ergebnis.json`, `vision_gate/montage.png`.
- `ausrichtung.txt`: beginnt mit `sicher`; Korrelation 0,979, mittlere Vollbild-RGB-Differenz 17,88, 244.859 Pixel >25.
- Paarwahl nach staerkster Frame-zu-Frame-Aenderung im Alligatorfeld `464,176,240,448` ueber alle 33 Paare:
  - gewaehlt `h00027/r00027` = Spiel-F82, HD-Differenz 15,67, 8-Bit-Differenz 15,03 (zur Voraufnahme).
  - naechstbeste: `h00029` 13,85/13,76, `h00030` 13,80/13,00.
- Alligator-Rechteck `464,176,240,448` (240x448 = 107.520 Pixel), HD gegen 8 Bit:
  - mittlere RGB-Differenz 22,84 (Summe 3 Kanaele; 7,61 je Kanal), Pixel >25: 28.632 = 26,63 %, Maximum 555.
  - Vorher-Stand `reports/sicht/59`: 56,20 / 34,47 % / Maximum 724.

## Vision-Gate

- Erster Aufruf ohne `--sicht` griff auf den Pfad `reports/sicht/59` (Vorher-Paar) zu und lieferte erwartungsgemaess `ja`; verworfen, weil nicht das frische Paar.
- Aufruf auf dem frischen Paar:
  `/opt/data/local/comi-hd-repo/venv/bin/python3 harness/vision_gate.py gate --issue 59 --raum 30 --sicht "$PWD/reports/sicht/59-fix" --fenster 464,176,240,448 --frage "Ist im rechten HD-Bild ausserhalb des Alligators ein doppelter oder versetzter Teil von Alligator oder Zunge sichtbar?"`
  - Zwischenlauf vor `meta.json`: Exit 3 `meta_fehlt`; danach `meta.json` geschrieben.
  - Finaler Lauf `59-20261218-212005`: Exitcode 0, Status `bestanden`, beide Modelle einig `nein`.
    - Primaer `xiaomi/mimo-v2.6-flash`: 2 von 3 Stichproben `nein`, eine `ja` (dunkler Fleck links neben dem Maul, Konfidenz 0,7).
    - Gegenprobe `xiaomi/mimo-v2.6-pro`: 3 von 3 `nein`.
    - `magenta_anteil=0.0`, Katalog-Abgleich Raum 30 Abstand 2,6.
  - `ergebnis.json` und `montage.png` nach `reports/sicht/59-fix/vision_gate/` kopiert und auf `build/sichtbranches-1218j` committet (`eeb82984`).

## Merge und Push

- `git merge --no-ff alligator59-anker` im Haupt-Repo auf `main` als `harrytyp`:
  Merge-Commit `e34073cb` (Eltern `f7dd46d7` und `f467a308`).
- Push: `f7dd46d7..e34073cb  HEAD -> main`.
- `git merge-base --is-ancestor 5d631190 origin/main`: rc 0.
- Sweep-Branch `build/sichtbranches-1218j` (Report + frischer Beleg) wurde nicht gemergt und nicht gepusht.

## Pruefzeilen

```
git diff --stat origin/main~1..origin/main            # Merge e34073cb mit Fix + Belegen
git merge-base --is-ancestor 5d631190 origin/main     # rc 0
grep -c getenv scummvm/fork/engines/scumm/gfx.cpp     # 21
cat reports/sicht/59-fix/ausrichtung.txt              # beginnt "sicher"
python -c "import json;m=json.load(open('reports/sicht/59-fix/meta.json'));print(m['room'],m['issue'],'ersatzpaar' in m)"  # 30 59 False
python -c "import json;d=json.load(open('reports/sicht/59-fix/vision_gate/ergebnis.json'));print(d['status'],d['ja_nein'],d['ja_nein_gegenprobe'])"  # bestanden nein nein
```

## Score

`COMI: 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`
