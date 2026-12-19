# Issue #29: Build- und Regressnachweis `fix29-a0schatten`

Datum: 2026-12-19
Branch: `fix29-a0schatten` (Kopf `d2eccdcc`)
Rolle: build

## Gemessene Pruefzeilen

| Pruefung | Ergebnis |
|---|---|
| `git fetch origin` | rc 0; `origin/main` = `8d5957a7` |
| `git diff --stat origin/main..fix29-a0schatten` | nur `scummvm/fork/engines/scumm/gfx.cpp` (+30/-3 gesamt) und `reports/konform/issue29/` (2 neue Berichte); keine `hd/`-Dateien |
| `git diff --check origin/main..fix29-a0schatten` | rc 0 |
| `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` | 21 (unveraendert, kein neuer Schalter) |
| Neues `-D` in der Aenderung | keines (Diff enthaelt keine neue `-D`-Zeile) |
| Build `../configure` (frischer Worktree) | rc 0 |
| Build `flock build.lock make -j1` ueber `build-lane.sh` (ccache) | rc 0, Link `scummvm` erfolgreich |
| Regression `/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/projects/comi-hd/harness/regress.py /opt/data/projects/comi-hd/harness/baseline.json` (cwd Haupt-Repo) | Exit 0: `Faelle: 33 Baseline, 38 jetzt, 5 neu`, `keine Regression` |
| `git status --porcelain -- hd/` vorher/nachher | beide 0 Zeilen, unveraendert |

## Merge

`git merge --no-ff fix29-a0schatten` nach main, kein Push, kein Tag, kein Release.
Issue #29 bleibt OFFEN (Vision-Gate bis 2026-12-21T10:30:40Z `RATE_LIMITED`).
