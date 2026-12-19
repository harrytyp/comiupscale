# Merge-Bericht 1219k: Beleg-Branchs #29, #60-display und #35-rueck geprueft

Stand: 2026-12-19, Lane `build/sammel-1219k`, Arbeitsbaum
`/opt/data/worktrees/comi-build`. `git fetch --prune origin` ausgefuehrt.

Hinweis zur Benennung: `reports/sicht/merge-1219k-report.md` existiert bereits auf
`origin/main` (fremder Bericht `f573d29a` zu 1219h/m2-alpha) und wurde nicht geaendert.
Dieser Laufbericht liegt deshalb unter dem naechsten freien Namen
`reports/sicht/merge-1219l-report.md`.

`git status --short` beim Start: ` M scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat`,
`?? opencode.json`, `?? run/` (fremd, unberuehrt gelassen; nicht committet). Lokales
`main` nicht angefasst; kein Tag, kein Release, kein Issue-Kommentar, kein
Issue-Schluss, keine Assets, kein Loeschen/Verschieben, kein neuer `getenv`-Schalter.

## origin/main

- Erster `git fetch --prune origin`: `origin/main` = `f9a19f46` (Merge
  `issue29-schattenquelle`; Ausgangslage der Aufgabe nannte `6d7e7e8d`).
- Zwischenzeitlich parallel fortgeschritten auf `0b2c0e89` (Merge `sicht60-display`,
  10:00:48). Basis fuer `build/sammel-1219k` und Pruefung ist `0b2c0e89`.
- Nach diesem Lauf: `origin/main` enthaelt diesen Bericht (Push-Gegenprobe ergab
  `git log -1 origin/main` = dieser Bericht; Branch `build/sammel-1219k`).

## Branch-Pruefung

- `issue29-schattenquelle` (`e5aa971b`, 2026-12-19 09:53:18 +0000): 0 Commits ueber
  `origin/main` (bereits in `origin/main` ueber Merge `f9a19f46`). Commit-Diff gegen
  Eltern `526d644a`: nur `reports/konform/issue29/SCHATTENQUELLE.md` (9976 B < 1 MB),
  kein Code, keine Assets/`decisions/`/`seq/`/`run/`, keine Rohdumps.
  `git diff --check` rc 0; mehr als 2 Minuten ruhig.
  `git merge --no-ff issue29-schattenquelle` = "Already up to date." rc 0;
  `git merge-base --is-ancestor issue29-schattenquelle HEAD` rc 0.
- `sicht60-display` (`f7388a2c`, 2026-12-19 09:54:53 +0000): 0 Commits ueber
  `origin/main` (bereits in `origin/main` ueber Merge `0b2c0e89`). Commit-Diff gegen
  Eltern `526d644a`: nur `reports/konform/issue60/DISPLAY.md` (7381 B < 1 MB), kein
  Code, keine Assets/`decisions/`/`seq/`/`run/`, keine Rohdumps. Lane-Worktree
  `comi-w3` hatte keine uncommitteten Berichts-Aenderungen; mehr als 2 Minuten ruhig.
  `git diff --check` rc 0; `git merge --no-ff sicht60-display` = "Already up to date."
  rc 0; `git merge-base --is-ancestor sicht60-display HEAD` rc 0.
- `sicht35-rueck` (`156dc64e`, 2026-12-19 09:54:16 +0000): 2 Commits ueber
  `origin/main` (`5787d9ce`, `156dc64e`). **Uebersprungen, nicht gemergt**:
  - Datei ausserhalb `reports/`: `sicht35-rueck-cmd.txt` (Repo-Wurzel);
  - Dateien ueber 1 MB: `reports/sicht/35-rueck/8bit.png` (1576197 B) und
    `reports/sicht/35-rueck/hd.png` (1277991 B);
  - Vision-Gate nur Exit 2 unklar (`vision_gate/ergebnis.json`), keine Abnahme;
  - Lane war waehrend der Pruefung noch aktiv (uncommittete Berichtsdateien unter
    `reports/vision_gate/` in `comi-w2`).
  `git merge-base --is-ancestor sicht35-rueck HEAD` rc 1 (wie erwartet nicht gemergt).

## Regress und Build

- Regress: `/opt/data/local/comi-hd-repo/venv/bin/python3
  /opt/data/projects/comi-hd/harness/regress.py
  /opt/data/projects/comi-hd/harness/baseline.json` im Haupt-Repo-Baum
  (`origin/main` = `0b2c0e89`; der Lane-Worktree ist sparse ohne `reports/sicht`):
  "Faelle: 33 Baseline, 38 jetzt, 5 neu" (`19, 30, 65, 66, 67`),
  "keine Regression", `REGRESS_RC=0`.
- Build (vorhandener Wrapper, globaler Build-Slot, `-j1`, `ccache`):
  `bash /opt/data/projects/comi-hd/autopilot/build-lane.sh
  /opt/data/local/comi-hd-repo/scummvm/fork/build-x11` -> `BUILD_RC=0`, keine
  Codeaenderung durch den Build.
- `git diff --check` rc 0.

## Score-Zeile

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`
(Stand 2026-12-19T10:03:41Z):
`COMI: 7 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`

## Ergebnis

- 3 Beleg-Branchs geprueft: `issue29-schattenquelle` und `sicht60-display` freigegeben
  und als Vorfahren von `origin/main`/HEAD belegt (`merge-base --is-ancestor` rc 0);
  `sicht35-rueck` wegen Verstoss gegen Pfad-/Groessenregel und unklarem Gate
  uebersprungen (nicht gemergt).
- Regress rc 0, Build rc 0; 1 Bericht (`reports/sicht/merge-1219l-report.md`),
  0 Issues geschlossen; 7 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien.

---

# Merge-Bericht Build-Lane 1219l (Issue #60 Teil 8 + M3-Nachpruefung)

Stand: 2026-12-19, Build-Lane `build/sammel-1219l`. Der vorstehende 1219k-Bericht
blieb erhalten; dieser Abschnitt ist der Lauf 1219l.

## origin/main

- vorher (fetch 10:55, nach Briefing-Basis `df247c31`): `bc449f67` "Bericht #29: Rohstufen-Lauf Raum 44, 8 Braunpixel zugeordnet (aufgeloest 8, offen 0)"
- nachher: dieser Berichts-Commit auf `origin/main` (Parents: Merge `m3-layer`, Merge `nur`)

## Branchs

- `nur` (`11271dfe`): gemergt mit `--no-ff` als `94c6eade`. War kein Vorfahre von `origin/main`, Commit 10:29:37 (ruhig >2 min). Diff nur `reports/` (5 Dateien: `reports/konform/issue60/DISPLAYMESSUNG.md`, 2 Block-PNGs, `vision_gate/ergebnis.json`, `vision_gate/montage.png`; groesste Datei 474821 B < 1 MB).
- `m3-layer` (`af9df682`): gemergt mit `--no-ff` als `3315a16c`. War kein Vorfahre von `origin/main`, Commit 10:26:10 (ruhig >2 min). Diff nur `reports/` (1 Datei: `reports/konform/BEFUND_M3_NACHPRUEFUNG.md`, 27 Z.).
- `fix35-cursorblank` und `mess29-dumpstufen`: nicht angefasst.

## Pruefungen

- `git diff --check origin/main` rc 0
- `git merge-base --is-ancestor` fuer `nur` und `m3-layer` gegen HEAD rc 0
- Build in `scummvm/fork/build-x11` (frisch mit denselben configure-Flags konfiguriert, ccache, `flock build.lock make -j1`): rc 0, `LINK scummvm`
- `harness/regress.py` gegen `/opt/data/projects/comi-hd/harness/baseline.json`: rc 0 (`Faelle: 33 Baseline, 38 jetzt, 5 neu`, `keine Regression`; Sichtbaum als Symlink-Sicht auf die 38 numerischen Faelle, da Sparse-Checkout `reports/sicht` auslaesst)

## Score

```
COMI: 8 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien
```

Abweichung zur Briefing-Erwartung (7 offene Issues): GitHub listet aktuell 8 offene Issues (#29, #34, #35, #36, #40, #60, #63, #68); #36 ist zusaetzlich offen. HD-Objekte 982 und fehlende State-Dateien 0 wie erwartet. Keine Issue-Aktion in diesem Lauf.
