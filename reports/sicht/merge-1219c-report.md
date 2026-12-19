# Merge-Bericht 1219c: issue29-schatten-befund und sicht60-xclick

Stand: 2026-12-19, Lane `build/sammel-1219c`, Arbeitsbaum `/opt/data/worktrees/comi-build`.
`git fetch origin` ausgefuehrt; `origin/main` = `2f9ce69c` (`Bericht: Sicht-Beweis-Branchs 1219b geprueft ...`).
`git status --short` beim Start: ` M scripts/setup_build_env.sh`, `?? opencode.json`, `?? run/` (fremd, unberuehrt gelassen).

## Pruefung je Branch

### `issue29-schatten-befund` (#29)

- Branch-Commit: `a685360e` (`Befund #29: HD-Schattenflaeche Raum 44 auf Texturebene alpha 0, 8-Bit Index 4 statt transparent`).
- `git merge-base --is-ancestor issue29-schatten-befund origin/main`: rc 1 (vor Merge nicht in `origin/main`).
- `git log --oneline origin/main..issue29-schatten-befund`: 1 Commit (`a685360e`).
- `git diff --stat origin/main...issue29-schatten-befund`: 1 Datei, 114 Zeilen (`reports/konform/issue29/BEFUND.md`).
- Dateizahl: 1. Pfad erlaubt: nur `reports/konform/issue29/BEFUND.md`; keine Aenderung an `scummvm/`, `harness/`, `scripts/`, `hd/`, `docs/`, `tests/`, `config/`, `release/`, `decisions/`.
- Groesste Datei: `reports/konform/issue29/BEFUND.md`, 6.933 Bytes, 114 Zeilen (keine Textdatei ueber 2000 Zeilen, keine Datei ueber 1 MB).
- `seq/`-Treffer: 0.
- Gate-Exit: kein `vision_gate/ergebnis.json`/`meta.json` vorhanden; reiner Befund ohne Sichtaufnahme, Gate nicht gefordert.
- Gemergt: ja. Merge `--no-ff` auf `build/sammel-1219c` = `6cc507a0`; `git merge-base --is-ancestor 6cc507a0 HEAD` rc 0; `git diff --check` rc 0.

### `sicht60-xclick` (#60, Teil 6)

- Branch-Commits: `40a307ed`, `b6f7175d`, `617c460a` (Kopf `617c460a Sicht #60 Teil 6: meta A/B um Gate-Beleg und a/b/c-Frage ergaenzt`).
- `git merge-base --is-ancestor sicht60-xclick origin/main`: rc 1 (nicht in `origin/main`).
- `git log --oneline origin/main..sicht60-xclick`: 3 Commits.
- `git diff --stat origin/main...sicht60-xclick`: 27 Dateien, 301 Einfuegungen, alle unter `reports/sicht/60-xclick/` (inkl. Unterordner `nachklick/`).
- Dateizahl: 27 (Aufnahme A in `reports/sicht/60-xclick/` und Aufnahme B in `reports/sicht/60-xclick/nachklick/`).
- Groesste Datei: `reports/sicht/60-xclick/nachklick/8bit.png`, 1.658.130 Bytes.
- `seq/`-Treffer: 0.
- Gate-Exit: `vision_gate/ergebnis.json` (A) Status `bestanden`, Exit 0, beide Modelle einig ja; `nachklick/vision_gate/ergebnis.json` (B) Status `bestanden`, Exit 0, beide Modelle einig ja.
- `ausrichtung.txt`: A und B beginnen mit `sicher`. `meta.json:room` = 29 in A und B.
- Textdateien ueber 2000 Zeilen: keine (groesste 66 Zeilen).
- Dateien ueber 1 MB (1.048.576 Bytes):
  - `reports/sicht/60-xclick/nachklick/8bit.png`: 1.658.130 Bytes
  - `reports/sicht/60-xclick/8bit.png`: 1.656.074 Bytes
  - `reports/sicht/60-xclick/nachklick/hd.png`: 1.533.030 Bytes
  - `reports/sicht/60-xclick/hd.png`: 1.531.544 Bytes
- Gemergt: nein. Grund: vier Dateien ueber 1 MB (siehe oben). Nichts repariert, nichts geloescht.
- Hinweis: lokaler `main`-Ref im Haupt-Repo steht auf `76e8a276` (`Merge branch 'sicht60-xclick'`, unpushed und nicht in `origin/main`); nicht angefasst.

## Score-Zeile

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py` (2026-12-19T06:05:53Z):
`COMI: 7 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`

## Ergebnis

- 2 Branchs geprueft.
- `issue29-schatten-befund`: sauber, gemergt (`6cc507a0`), Belege fuer #29 auf `origin/main`.
- `sicht60-xclick`: abgelehnt, nicht gemergt (vier Dateien ueber 1 MB).
- 0 Issues geschlossen; #60, #29 und #35 bleiben OPEN.
- Bericht auf `origin/main`, `git diff --check` rc 0.
