# Merge-Bericht 1219h/1219k: M2-Branch m2-alpha geprueft, Build rc 0, Regress rc 0

Stand: 2026-12-19, Lane `build/sammel-1219h`, Arbeitsbaum
`/opt/data/worktrees/comi-build`. `git fetch --prune origin` ausgefuehrt.

Hinweis zur Benennung: `reports/sicht/merge-1219h-report.md` existiert bereits auf
`origin/main` (fremder Bericht zu #36/#59/#47/#15/#32). Dieser fremde Bericht wurde
nicht geaendert; der Laufbericht liegt unter dem naechsten freien Namen
`reports/sicht/merge-1219k-report.md`.

`git status --short` beim Start: ` M scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat`,
`?? opencode.json`, `?? run/` (fremd, unberuehrt gelassen; nicht committet). Kein Tag,
kein Release, keine Assets, kein neuer `getenv`-Schalter, nichts geloescht, nichts
verschoben, keine Issues geschlossen, keine Issue-Kommentare, lokales `main` nicht
angefasst.

## Branch- und Merge-Stand

- `origin/main` vorher: `6d7e7e8d` ("Bericht: Build-Lane 1219j prueft origin-Branchs
  (keine Merges), Build rc 0").
- `m2-alpha`: `92ad1c48` ("M2: Befund Alpha-Regel (R19/R30 eingangsgleich 0px,
  Textfall 1985=1985, Regress Exit 0)"), Eltern `2fc9622b` ("M2: Alpha-Regel hinter
  HD_LAYER_MODEL (Gruppe 2a, Default aus)").
- `m2-alpha` ist bereits in `origin/main` enthalten: Merge-Commit `2b8ec3a1`
  ("merge m2-alpha: eine Alpha-Regel hinter HD_LAYER_MODEL (Gruppe 2a, Default aus,
  R19/R30 eingangsgleich 0 px)", 2026-12-13, Eltern `43053b7e` und `92ad1c48`).
  `git merge-base --is-ancestor m2-alpha HEAD` rc 0; `git merge-base --is-ancestor
  2b8ec3a1 origin/main` rc 0.
- `git merge --no-ff m2-alpha` auf `build/sammel-1219h` (Basis `origin/main`):
  "Already up to date." rc 0, kein neuer Merge-Commit noetig.
- `git log --oneline origin/main..m2-alpha`: leer (0 Commits ueber `origin/main`);
  M2 selbst: `git log --oneline 43053b7e..m2-alpha` = `2fc9622b`, `92ad1c48`.

## Pruefung M2 (Branch `m2-alpha`)

- `git diff --numstat 43053b7e..m2-alpha`:
  - `reports/konform/BEFUND_M2.md` +121/-0
  - `scummvm/fork/engines/scumm/gfx.cpp` +90/-17
- `git diff --name-only 43053b7e..m2-alpha`: nur diese zwei Dateien; keine `hd/`,
  keine `decisions/`, kein `seq/`, kein `run/`, keine Rohdumps.
- `getenv` in `scummvm/fork/engines/scumm/gfx.cpp` auf `m2-alpha`:
  `grep -c getenv` = **32 Zeilen**; 28 Code-Aufrufe (29 Treffer inkl. Kommentar);
  27 Literal-Namen. Neu gegen `43053b7e` ausschliesslich
  `getenv("HD_LAYER_MODEL")` (`gfx.cpp:232`); kein zweiter neuer Schaltername.
- Default aus: `hdLayerModelOn()` liest `getenv("HD_LAYER_MODEL") != nullptr`
  einmalig statisch; ohne gesetzte Variable ist der Schalter aus, alle alten Pfade
  laufen unveraendert.
- `reports/konform/BEFUND_M2.md` nennt die Messungen (R19/R30 eingangsgleich 0 px,
  Textfall 1985 = 1985) und `harness/regress.py` Exit 0. Bedingungen erfuellt.

## Weitere Branchs auf origin

`git ls-remote --heads origin`: nur `refs/heads/main` (`6d7e7e8d`) und
`refs/heads/release-pipeline-asset` (`a02bcfd6`). `release-pipeline-asset` hat
0 Commits ueber `origin/main`; `origin/master` (`a969258c`) liegt zurueck. Kein
offener Branch auf origin, daher keine weiteren Merges.

## Build und Regress

- Build (vorhandener Wrapper, globaler Build-Slot, `-j1`, `ccache`):
  `bash /opt/data/projects/comi-hd/autopilot/build-lane.sh /opt/data/local/comi-hd-repo/scummvm/fork/build-x11`
  -> `BUILD_RC=0` (keine Codeaenderung).
- Regress:
  `/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/projects/comi-hd/harness/regress.py /opt/data/projects/comi-hd/harness/baseline.json`
  -> "Faelle: 33 Baseline, 38 jetzt, 5 neu" (`19, 30, 65, 66, 67`),
  "keine Regression", `REGRESS_RC=0`.
- `git diff --check` rc 0.

## Score-Zeile

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`
(2026-12-19T09:55:08Z):
`COMI: 7 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`

## Ergebnis

- `m2-alpha` geprueft und in `origin/main` gemergt (Merge-Commit `2b8ec3a1` bereits
  vorhanden; `merge-base --is-ancestor m2-alpha origin/main` rc 0); in diesem Lauf
  kein neuer Merge-Commit.
- `HD_LAYER_MODEL` einziger neuer Name (`gfx.cpp:232`), Default aus; `getenv` = 32
  Zeilen in `gfx.cpp`.
- Build rc 0, Regress rc 0; 1 Bericht (`reports/sicht/merge-1219k-report.md`);
  0 Issues geschlossen; 7 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien.
