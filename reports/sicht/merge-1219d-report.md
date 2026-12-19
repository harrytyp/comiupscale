# Merge-Bericht 1219d: sicht35-erst, sicht60-xclick, sicht29-mess

Stand: 2026-12-19, Lane `build/sammel-1219d`, Arbeitsbaum `/opt/data/worktrees/comi-build`.
`git fetch origin` ausgefuehrt; `origin/main` = `781348bb` (`Merge branch 'sicht35-erst': Issue #35 frisches Sichtpaar Raum 9, Gate bestanden (X-Cursor statt Hand)`).
`git status --short` beim Start: ` M scripts/setup_build_env.sh`, `?? opencode.json`, `?? run/` (fremd, unberuehrt gelassen).
Merges und Bericht mit `--no-ff`/als harrytyp; kein Tag, kein Release, keine Assets, kein neuer `getenv`-Schalter, nichts geloescht, nichts verschoben; lokaler `main` im Haupt-Repo nicht angefasst.

**Korrigierte Groessenregel ab diesem Lauf:** Die zu enge 1-MB-Regel aus 1219b/1219c ist hiermit ersetzt durch: PNG/Bilder bis 2 MB, HTML/Textdateien bis 20 MB, Textdateien bis 2000 Zeilen, kein `seq/`, kein `run/`, keine Rohdumps. Alles andere bleibt.

## Pruefung je Branch

### `sicht35-erst` (#35, Teil 1)

- Branch-Commit: `4fc4c6aa` (`Issue #35: frisches Sichtpaar Raum 9 mit Gate bestanden (X-Cursor statt Hand)`).
- `git merge-base --is-ancestor sicht35-erst origin/main`: rc 0 (lag beim Start bereits auf `origin/main`, Merge `781348bb`); nicht erneut gemergt.
- `git log --oneline origin/main..sicht35-erst`: leer.
- `git diff --stat origin/main...sicht35-erst`: leer.
- Inhaltspruefung `4fc4c6aa^..4fc4c6aa`: 11 Dateien, alle unter `reports/sicht/35-erst/`; keine Aenderung an `scummvm/`, `harness/`, `scripts/`, `hd/`, `docs/`, `tests/`, `config/`, `release/`, `decisions/`.
- Groesste Datei: `reports/sicht/35-erst/index.html`, 4.933.214 Bytes (< 20 MB). Groesstes PNG: `reports/sicht/35-erst/8bit.png`, 1.594.798 Bytes (< 2 MB).
- `seq/`-Treffer: 0; `run/`-Treffer: 0. Textdateien ueber 2000 Zeilen: keine. Dateien ueber 20 MB: keine. PNG ueber 2 MB: keine. `ersatzpaar`: 0.
- Gate-Exit: `reports/sicht/35-erst/vision_gate/ergebnis.json` Status `bestanden`, Exit 0, beide Modelle einig nein (Frage "Ist im rechten HD-Bild an der Cursorposition eine Hand sichtbar?", weisses X).
- `ausrichtung.txt` beginnt mit `sicher`; `meta.json:room` = 9 (passt zu 35 -> 9).
- Gemergt: ja, bereits auf `origin/main` (`781348bb`), kein neuer Merge noetig.

### `sicht60-xclick` (#60, Teil 6)

- Branch-Commits: `40a307ed`, `b6f7175d`, `617c460a` (Kopf `617c460a Sicht #60 Teil 6: meta A/B um Gate-Beleg und a/b/c-Frage ergaenzt`).
- `git merge-base --is-ancestor sicht60-xclick origin/main`: rc 0 (lag beim Start bereits auf `origin/main`, Merge `76e8a276`); nicht erneut gemergt.
- `git log --oneline origin/main..sicht60-xclick`: leer.
- `git diff --stat origin/main...sicht60-xclick`: leer.
- Inhaltspruefung `617c460a~3..617c460a`: 27 Dateien, alle unter `reports/sicht/60-xclick/` (inkl. `nachklick/`); keine Aenderung an `scummvm/`, `harness/`, `scripts/`, `hd/`, `docs/`, `tests/`, `config/`, `release/`, `decisions/`.
- Groesste Datei: `reports/sicht/60-xclick/nachklick/8bit.png`, 1.658.130 Bytes (< 2 MB).
- `seq/`-Treffer: 0; `run/`-Treffer: 0. Textdateien ueber 2000 Zeilen: keine. Dateien ueber 20 MB: keine. PNG ueber 2 MB: keine. `ersatzpaar`: 0.
- Gate-Exit: `reports/sicht/60-xclick/vision_gate/ergebnis.json` (A) Status `bestanden`, Exit 0, beide Modelle einig ja; `reports/sicht/60-xclick/nachklick/vision_gate/ergebnis.json` (B) Status `bestanden`, Exit 0, beide Modelle einig ja.
- `ausrichtung.txt`: A und B beginnen mit `sicher`; `meta.json:room` = 29 in A und B (passt zu 60 -> 29).
- Gemergt: ja, bereits auf `origin/main` (`76e8a276`), kein neuer Merge noetig.

### `sicht29-mess` (#29, Teil 2)

- Branch-Commit: `f2443ec9` (`Sicht #29 Teil 2: frische Paare Raum 44, Braun-Pixel-Messung ohne 2x-Unterschied, Gate Exit 0`).
- `git merge-base --is-ancestor sicht29-mess origin/main`: rc 1 (vor Merge nicht in `origin/main`).
- `git log --oneline origin/main..sicht29-mess`: 1 Commit (`f2443ec9`).
- `git diff --stat f2443ec9^..f2443ec9`: 12 Dateien, 222 Einfuegungen, alle unter `reports/sicht/29-mess/`; keine Aenderung an `scummvm/`, `harness/`, `scripts/`, `hd/`, `docs/`, `tests/`, `config/`, `release/`, `decisions/`.
- Groesste Datei: `reports/sicht/29-mess/index.html`, 11.576.926 Bytes (< 20 MB). Groesstes PNG: `reports/sicht/29-mess/8bit.png`, 1.678.030 Bytes (< 2 MB).
- `seq/`-Treffer: 0; `run/`-Treffer: 0. Textdateien ueber 2000 Zeilen: keine. Dateien ueber 20 MB: keine. PNG ueber 2 MB: keine. `ersatzpaar`: 0.
- Gate-Exit: `reports/sicht/29-mess/vision_gate/ergebnis.json` Status `bestanden`, Exit 0, beide Modelle einig ja.
- `ausrichtung.txt` beginnt mit `sicher`; `meta.json:room` = 44 (passt zu 29 -> 44).
- Gemergt: ja. `git merge --no-ff sicht29-mess` konfliktfrei, Merge-Commit `3eb8125d`; `git merge-base --is-ancestor 3eb8125d origin/main` rc 0 nach Push; `git diff --check` rc 0.

## Score-Zeile

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py` (2026-12-19):
`COMI: 7 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`

## Ergebnis

- 3 Branchs geprueft, alle sauber nach korrigierter Groessenregel.
- `sicht35-erst` und `sicht60-xclick` bereits auf `origin/main` (`781348bb`, `76e8a276`).
- `sicht29-mess` per `--no-ff` nach `origin/main` gemergt (`3eb8125d`).
- 1 Bericht `reports/sicht/merge-1219d-report.md` auf main; 0 Issues geschlossen; #35, #60, #29 bleiben OPEN.
- 7 offene Issues; `git diff --check` rc 0.
