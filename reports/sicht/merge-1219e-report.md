# Merge-Bericht 1219e: sicht29-mess und Merge-Bericht 1219d nachgezogen

Stand: 2026-12-19, Lane `build/sammel-1219e`, Arbeitsbaum `/opt/data/worktrees/comi-build`.
`git fetch origin` ausgefuehrt; `origin/main` beim Start = `6793cf84` (`Merge branch 'issue40-doku-tabelle': Issue #40 Font-Zahlen der Release-Archive belegt, Installations-Doku praezisiert`).
`git status --short` beim Start: ` M scripts/setup_build_env.sh`, `?? opencode.json`, `?? run/` (fremd, unberuehrt gelassen).
Kein Tag, kein Release, keine Assets, kein neuer `getenv`-Schalter, nichts geloescht, nichts verschoben, keine Issues geschlossen, keine Issue-Kommentare, lokaler `main` im Haupt-Repo nicht angefasst.

## Ausgangslage und Pruefung

- `git log --oneline origin/main..build/sammel-1219d` = genau 3 Commits:
  - `f2443ec9` Sicht #29 Teil 2: frische Paare Raum 44, Braun-Pixel-Messung ohne 2x-Unterschied, Gate Exit 0
  - `3eb8125d` Merge branch 'sicht29-mess': Sicht #29 Teil 2 frische Paare Raum 44 und Braun-Pixel-Messung (Gate Exit 0)
  - `c4d0e8fa` Bericht: Sicht-Beweis-Branchs 1219d geprueft, sicht29-mess auf main gemergt (korrigierte Groessenregel)
- `git diff --stat origin/main...build/sammel-1219d`: 13 Dateien, 283 Einfuegungen, 50 Loeschungen, ausschliesslich `reports/sicht/29-mess/` (12 Dateien) und `reports/sicht/merge-1219d-report.md`.
- Groessen: groesste Datei `reports/sicht/29-mess/index.html` mit 11.576.926 B (< 20 MB, 38 Zeilen); groesstes PNG `reports/sicht/29-mess/8bit.png` mit 1.678.030 B (< 2 MB). Kein `seq/`, kein `run/`, keine Rohdumps.
- Gate: `reports/sicht/29-mess/vision_gate/ergebnis.json` Status `bestanden` (Exit 0); `ausrichtung.txt` beginnt mit `sicher`; `meta.json:room` = 44.
- `build/sammel-1219e` auf `origin/main` (`6793cf84`) angelegt und `build/sammel-1219d` per `git merge --no-ff` konfliktfrei gemergt.

## Merge und Push

- Merge-Commit: `9f0b1549` (`Merge branch 'build/sammel-1219d': sicht29-mess und Merge-Bericht 1219d nachziehen`), `git diff --check` rc 0, `git merge-base --is-ancestor f2443ec9 HEAD` rc 0.
- `git push origin HEAD:main`: `6793cf84..9f0b1549`.
- `git fetch origin` und `git log -1 --oneline origin/main`: `9f0b1549`; `git merge-base --is-ancestor f2443ec9 origin/main` rc 0.

## Score-Zeile

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py` (2026-12-19):
`COMI: 7 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`

## Ergebnis

- `sicht29-mess` (`f2443ec9`) und `merge-1219d-report.md` (`c4d0e8fa`) sind ueber Merge `9f0b1549` in `origin/main`.
- Dieser Bericht liegt als Folge-Commit auf `origin/main`; #29, #60, #35 bleiben OPEN.
- 7 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien; `git diff --check` rc 0.
