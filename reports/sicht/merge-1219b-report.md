# COMI Build: sicht47-blick-rechts (#47 Teil 2) geprueft und gemergt

Stand 2026-12-19 (UTC). Rolle build, Issue #47 (bleibt OPEN, Abnahme bei Kolja).

## Pruefzeilen

- `git log --oneline origin/main..sicht47-blick-rechts`: 2 Commits, `fcb2af1a` und `8450e23c`
  (Basis `789c8b41`, Merge-Basis `789c8b41`).
- `git diff --stat 789c8b41..8450e23c`: 14 Dateien, +22155/-0, alle unter
  `reports/sicht/47-blick-rechts/`: `8bit.png`, `8bit_nativ.png`, `ablauf.cmds`,
  `ausrichtung.txt`, `diff.png`, `hd.png`, `index.html`, `messung.txt`, `meta.json`,
  `run.log`, `run/hd_state.log`, `sicht_cmd.log`, `vision_gate/ergebnis.json`,
  `vision_gate/montage.png`; kein `seq/`.
- `git diff --stat 789c8b41..8450e23c -- scummvm hd harness`: leer (kein Code/Asset).
- `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp`: 21 (unveraendert wie auf main,
  `git show origin/main:scummvm/fork/engines/scumm/gfx.cpp | grep -c getenv`: 21).
- `reports/sicht/47-blick-rechts/vision_gate/ergebnis.json`: Status `bestanden`, Exit 0
  (laut Beleglauf), Issue 47, Raum 14, Fenster `0,120,1008,640`, beide Modelle einig `nein`
  (keine doppelte oder versetzte Huhn-Kontur im rechten HD-Bildbereich, die im linken
  8-Bit-Bild fehlt).
- `reports/sicht/47-blick-rechts/ausrichtung.txt`: beginnt mit `sicher`, Korrelation 0,958.
- `reports/sicht/47-blick-rechts/meta.json`: `room` 14, `stand` 2026-12-19, kein `ersatzpaar`.
- `reports/sicht/47-blick-rechts/index.html`: vorhanden (Sicht-HTML mit Frage a/b/c fuer Kolja).
- `git diff --check`: rc 0 (Arbeitsbaum; Aenderung FixFiles.bat nicht angefasst).

## Merge

- `git merge --no-ff sicht47-blick-rechts`: Merge-Commit
  `5d92f25e7f7ddf4660280ff9ead2bf4859b42e29` auf Basis `18b044a1`, Eltern `18b044a1` +
  `8450e23c`; Diff gegen `18b044a1` nur die 14 Dateien unter `reports/sicht/47-blick-rechts/`
  (+22155/-0).
- `git merge-base --is-ancestor 8450e23c origin/main`: rc 0.
- `git push origin main`: main == origin/main == Merge-Commit `5d92f25e` mit diesem
  Berichts-Commit darauf.

## Score

- `/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`
  (2026-12-19T00:54:50Z): COMI 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien;
  PSP matched 5/5, SSIM 0,9922 (nur Kontext). Unveraendert.

Kein Quelltext, keine Assets, kein neuer getenv-Schalter, nichts geloescht, kein Tag/Release,
kein Issue-Kommentar, Issue #47 bleibt OPEN, `decisions/pending/` unberuehrt,
`issue36-brett-text` nicht gemergt.
