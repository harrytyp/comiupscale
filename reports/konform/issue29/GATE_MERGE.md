# Issue #29: Vision-Gate bestanden und Merge nach main

Datum: 2026-12-19
Rolle: build
Branch: `build/29-gate` (Basis `fix29-a0schatten` `3dea17ec`, gemergt mit
`origin/main`; aktuelles `origin/main` war `3fb252b9`, Vorgabe `25f1def6` ist
Vorfahr davon). Merge-Commit auf dem Branch: `0be19665`, konfliktfrei.

## Build und Regress auf dem Branch

- Frischer Worktree ohne `scummvm/fork/build-x11`; `../configure` mit denselben
  Flags wie im Haupt-Build -> rc 0.
- Build ueber `flock build.lock make -j1` (ccache war in der Lane nicht
  verfuegbar, daher direkter `gcc/g++`-Aufruf mit demselben Lock) -> rc 0,
  `LINK scummvm`, Lane-Binary `scummvm/fork/build-x11/scummvm`.
- Regress im Haupt-Repo-Baum
  (`/opt/data/local/comi-hd-repo/venv/bin/python3
  /opt/data/projects/comi-hd/harness/regress.py
  /opt/data/projects/comi-hd/harness/baseline.json`) -> Exit 0:
  `Faelle: 33 Baseline, 38 jetzt, 5 neu`, `keine Regression`.

## Frischer Sichtlauf Raum 44

```
SICHT_BIN="$PWD/scummvm/fork/build-x11/scummvm" \
SICHT_OUT="$PWD/reports/sicht/29-gate" HD_ALPHA_SPY=1 HD_LAYER_MODEL=1 \
  bash /opt/data/projects/comi-hd/autopilot/sicht.sh 29 44 0
```

- `abbruch nach 16 s, rc=0`, `rc=0 h=33 r=33`; Paar
  `h00009.ppm/r00009.ppm`, Korrelation 0.981, `ausrichtung.txt` = `sicher`;
  `messung.txt` `abweichung_pixel=397326`. `seq/` nach dem Lauf geloescht.
- ALPHASPY im `hd_state.log` F=78/79, `ai=1 akos=2 cel=22 schatten=3`:
  `a0=29620 a0bg=21655 a0keep8=0 a0hd=0 a0schatten=7965 opak=80372 halb=11915`.
  `a0keep8=0` wie im Vergleichslauf `29-a0keep8` (vorher 533).
- Braunpixel Fenster `520,520,240,180` (`R>G>B`, `40<=R<=80`): HD 1306,
  8-Bit 795 (gleiche Zahlen wie `29-a0keep8`).

## Vision-Gate

- Aufruf im Lane-Worktree:
  `vision_gate.py gate --issue 29 --raum 44 --sicht reports/sicht/29-gate
  --fenster 520,520,240,180 --frage "Ist unter der Figur im rechten HD-Bild
  der Schatten als abgedunkelter, durchscheinender HD-Hintergrund sichtbar,
  ohne den Braunton des 8-Bit-Rests?"`
- Ordner: `reports/vision_gate/29-20261219-225213`, kopiert nach
  `reports/sicht/29-gate/vision_gate/` (`ergebnis.json`, `montage.png`).
- Exit 0, `status: bestanden`, `status_text: "beide Modelle einig: ja"`.
- Primary (`xiaomi/mimo-v2.6-flash`), Antwort: `ja` (Stichproben 3x `ja`).
- Cross (`xiaomi/mimo-v2.6-pro`), Antwort: `JA` (Stichproben 3x `JA`).
- Optionen: `ja/nein` (Frage als Ja/Nein-Frage an die sichtbare Form; beide
  Modelle einig `ja`).
- Fenster: `520,520,240,180`; Frage wie oben; Paar `h00009.ppm/r00009.ppm`.

## Nachweis Unveraendertes

- `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp`: vorher (origin/main)
  21, nachher (Branch) 21; kein neuer Schalter, kein neues `-D`.

## Merge nach main, Pruefung auf main, Issue-Abschluss

- Merge in `main` (`/opt/data/local/comi-hd-repo`):
  `git merge --no-ff build/29-gate` -> Merge-Commit `64f6fa3d`
  (`Merge branch 'build/29-gate': Issue #29 Alpha-0-Schatten im Layer-Modell,
  Vision-Gate bestanden (ja/ja)`), kein Push, kein Tag, kein Release.
- Build auf `main` (`flock build.lock make -j1` in
  `scummvm/fork/build-x11`) -> rc 0, `LINK scummvm`.
- `harness/regress.py` auf `main` -> Exit 0: `Faelle: 33 Baseline, 38 jetzt,
  5 neu`, `keine Regression`.
- Fix-Inhalt auf `main` per `git grep`:
  `HEAD:scummvm/fork/engines/scumm/gfx.cpp` enthaelt `a0Schatten` in den
  Zeilen 5336, 5339, 5340, 5348, 5383; `grep -c getenv` = 21 (vorher/nachher
  unveraendert).
- Issue #29 mit englischem Kommentar geschlossen (Beleg: Paar
  `reports/sicht/29-gate` `h00009/r00009`, Gate-Ordner
  `reports/sicht/29-gate/vision_gate` (`29-20261219-225213`), Merge-Commit
  `64f6fa3d`).
- Score-Zeile `score_projects.py` (2026-12-19T22:54:24Z):
  `COMI: 5 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`
  (#29 geschlossen; offen: 68, 63, 60, 40, 34).
