# Merge-Bericht 1219b: Sicht60-Zuordnung und Sicht29-Mess

Stand: 2026-12-19, Lane `build/sammel-1219b`, Basis `origin/main` = `3cd9bf99` (nach `git fetch origin`).
Arbeitsbaum `git status --short` beim Start: ` M scripts/setup_build_env.sh`, `?? opencode.json`, `?? run/` (fremd, unberuehrt gelassen).

## Pruefung je Branch

### `sicht60-zuordnung` (#60, Teil 5)

- Branch-Commit: `812fd86b` (`Bericht: Sicht #60 Teil 5 Trailing Whitespace auf main korrigiert (1219f)`), Beweis-Commit `cd778c67` enthalten.
- `git merge-base --is-ancestor sicht60-zuordnung origin/main`: rc 0 (schon in `origin/main`, kein neuer Merge noetig).
- `git log --oneline origin/main..sicht60-zuordnung`: leer; `git diff --stat origin/main...sicht60-zuordnung`: leer.
- Auf main enthalten ueber Merge `e8a0b4d1` (Beweis `cd778c67`) und `d7f6e117` (Whitespace-Nachzug `4fa83483`), Bericht `812fd86b`.
- Dateien unter `reports/sicht/60-zuordnung/`: 12.
- Groesste Datei: `reports/sicht/60-zuordnung/index.html`, 5.535.062 Bytes.
- `seq/`-Treffer: 0.
- `vision_gate/ergebnis.json`: Status `bestanden` (Gate-Exit 0, beide Modelle einig ja).
- `ausrichtung.txt`: beginnt mit `sicher`; `meta.json:room` = 29.
- Gemergt: ja, bereits in `origin/main` (nur vermerkt, kein Merge in diesem Lauf).

### `sicht29-mess` (#29, Teil 2)

- Branch-Commit: `f2443ec9`.
- `git merge-base --is-ancestor sicht29-mess origin/main`: rc 1 (nicht in `origin/main`).
- `git log --oneline origin/main..sicht29-mess`: `f2443ec9 Sicht #29 Teil 2: frische Paare Raum 44, Braun-Pixel-Messung ohne 2x-Unterschied, Gate Exit 0`.
- Dateien: 12, alle unter `reports/sicht/29-mess/`.
- Groesste Datei: `reports/sicht/29-mess/index.html`, 11.576.926 Bytes.
- `seq/`-Treffer: 0.
- `vision_gate/ergebnis.json`: Status `bestanden` (Gate-Exit 0, beide Modelle einig ja).
- `ausrichtung.txt`: beginnt mit `sicher`; `meta.json:room` = 44.
- Dateien ueber 1 MB (1.048.576 Bytes):
  - `reports/sicht/29-mess/index.html`: 11.576.926 Bytes
  - `reports/sicht/29-mess/8bit.png`: 1.678.030 Bytes
  - `reports/sicht/29-mess/hd.png`: 1.677.824 Bytes
- Textdatei ueber 2000 Zeilen: keine.
- Gemergt: nein. Grund: Datei ueber 1 MB (drei Dateien, siehe oben). Nichts repariert, nichts geloescht.

## Score-Zeile

`/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`:
`COMI: 7 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`

## Ergebnis

- 2 Beweis-Branchs geprueft.
- `sicht60-zuordnung`: bereits in `origin/main` (kein Merge noetig).
- `sicht29-mess`: abgelehnt und nicht gemergt (Datei ueber 1 MB).
- 0 Issues geschlossen; #60 und #29 bleiben OPEN.
