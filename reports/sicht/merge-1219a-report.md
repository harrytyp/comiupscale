# COMI Build: Sicht60-x-serie (#60 Teil 3) geprueft und gemergt

Stand 2026-12-19 (UTC). Rolle build, Issue #60 (bleibt OPEN, Abnahme bei Kolja).

## Pruefzeilen

- `git log --oneline origin/main..sicht60-x-serie`: leer (fee04e15 ist Vorfahr von origin/main).
- `git diff --stat 789c8b41..fee04e15`: 14 Dateien, +295/-0, alle unter `reports/sicht/60-x/`:
  `8bit.png`, `8bit_nativ.png`, `BERICHT.md`, `ausrichtung.txt`, `diff.png`, `hd.png`,
  `index.html`, `messung.txt`, `meta.json`, `sicht_cmd.log`, `vision_gate/ergebnis.json`,
  `vision_gate/montage.png`, `wechsel.cmds`, `wechsel.log`; kein `seq/`.
- `git diff --stat 789c8b41..fee04e15 -- scummvm hd harness`: leer (kein Code/Asset).
- `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp`: 21 (unveraendert wie auf main).
- `reports/sicht/60-x/vision_gate/ergebnis.json`: Status `bestanden`, Exit 0, Raum 29,
  Fenster `128,80,360,504`, beide Modelle einig `ja` (helles X-foermiges Symbol im linken
  oberen Bereich des HD-Bilds, im 8-Bit-Bild fehlend).
- `reports/sicht/60-x/ausrichtung.txt`: beginnt mit `sicher`, Korrelation 0,9751.
- `reports/sicht/60-x/meta.json`: `room` 29, `stand` 2026-12-19, kein `ersatzpaar`.
- `reports/sicht/60-x/index.html`: vorhanden (38 Zeilen, Sicht-HTML fuer Kolja).
- `git diff --check`: rc 0 (Arbeitsbaum; Aenderung FixFiles.bat nicht angefasst).

## Merge

- `git merge --no-ff sicht60-x-serie`: Merge-Commit `76df0cd8e32eeef734cf2847c5cb48ec03817901`
  auf Basis `782e396a`, Eltern `782e396a` + `fee04e15`; Diff gegen `782e396a` nur die
  14 Dateien unter `reports/sicht/60-x/` (+295/-0).
- `git merge-base --is-ancestor fee04e15 origin/main`: rc 0.
- `git push origin main`: main == origin/main == Merge-Commit `76df0cd8` mit diesem Berichts-Commit darauf.

## Score

- `/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`:
  COMI 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien; PSP matched 5/5,
  SSIM 0,9922 (nur Kontext). Unveraendert.

Kein Quelltext, keine Assets, kein neuer getenv-Schalter, nichts geloescht, kein Tag/Release,
kein Issue-Kommentar, Issue #60 bleibt OPEN, `decisions/pending/` unberuehrt,
`issue36-brett-text` nicht gemergt.
