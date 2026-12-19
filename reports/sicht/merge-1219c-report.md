# COMI Build: sicht47-blick-rechts (#47 Teil 2) geprueft, bereits sauber auf main gemergt

Stand 2026-12-19 (UTC). Rolle build, Issue #47 (bleibt OPEN, Abnahme bei Kolja).

## Pruefzeilen

- `git fetch origin`: `origin/main` = `d240fb78`; Branch `sicht47-blick-rechts` = `59bbbff4`
  ("Sicht #47 Teil 2: Rohdump hd_state.log entfernt, Auszug statt VollLog") auf `8450e23c` auf `fcb2af1a`.
- `git merge-base --is-ancestor fcb2af1a 59bbbff4`: rc 0; Kopf ist juenger als `fcb2af1a`.
- `git log --oneline origin/main..sicht47-blick-rechts`: leer, weil der Branch bereits ueber
  Merge-Commit `c59bf97f` (Eltern `1b63c8af` + `59bbbff4`) auf `origin/main` liegt. Kein Re-Merge noetig.
- `git ls-tree -r 59bbbff4 reports/sicht/47-blick-rechts`: 14 Dateien, kein
  `run/hd_state.log`, kein `seq/`. Text-/Logdateien unter dem Pfad: `run.log` 665 Zeilen /
  54992 Byte, `hd_state_auszug.log` 17 Zeilen / 1405 Byte, `meta.json` 37 Zeilen,
  `index.html` 37 Zeilen; keine Textdatei ueber 2000 Zeilen oder 1 MB.
  Sichtartefakte >1 MB sind die unveraenderten Binär-/HTML-Dateien aus `fcb2af1a`:
  `8bit.png` 1407720 B, `hd.png` 1201774 B, `vision_gate/montage.png` 1853095 B,
  `index.html` 4409759 B (keine Rohdumps; so bereits in `merge-1219b-verweigert.md` bewertet).
- `git diff --stat fcb2af1a..59bbbff4`: 3 Dateien, +686/-3, nur
  `reports/sicht/47-blick-rechts/hd_state_auszug.log`, `meta.json`, `run.log`;
  `git diff --name-only fcb2af1a..59bbbff4 | grep -v '^reports/sicht/47-blick-rechts/'`: leer.
- `git diff --stat fcb2af1a..59bbbff4 -- scummvm hd harness`: leer (kein Code/Asset).
- `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp`: 21 (unveraendert wie auf main).
- `reports/sicht/47-blick-rechts/vision_gate/ergebnis.json`: Status `bestanden`, Exit 0,
  Raum 14, Fenster `0,120,1008,640`, beide Modelle einig `nein` (primaer `xiaomi/mimo-v2.6-flash`,
  Gegenprobe `xiaomi/mimo-v2.6-pro`).
- `reports/sicht/47-blick-rechts/ausrichtung.txt`: beginnt mit `sicher`, Korrelation 0,958.
- `reports/sicht/47-blick-rechts/meta.json`: `room` 14, `stand` 2026-12-19, kein `ersatzpaar`.
- `reports/sicht/47-blick-rechts/index.html`: vorhanden (Sicht-HTML fuer Kolja).
- `git diff --check`: rc 0 (Arbeitsbaum; fremde Aenderung `FixFiles.bat` nicht angefasst).

## Merge

- Merge bereits vorhanden: `c59bf97f977a2f3afe4084db5862794875c87974`
  (Merge `1b63c8af` + `59bbbff4`), Dateidiff `1b63c8af..c59bf97f` 14 Dateien +823 nur unter
  `reports/sicht/47-blick-rechts/`, kein Code/Asset, kein `seq/`, kein `getenv`.
- `git merge-base --is-ancestor 59bbbff4 origin/main`: rc 0.
- `git push origin main`: dieser Bericht als naechster Commit auf `origin/main` (nur main).

## Score

- `/opt/data/local/comi-hd-repo/venv/bin/python3 /opt/data/scripts/score_projects.py`:
  COMI 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien; PSP matched 5/5,
  SSIM 0,9922 (nur Kontext). Unveraendert.

Kein Quelltext, keine Assets, kein neuer getenv-Schalter, nichts geloescht, kein Tag/Release,
kein Issue-Kommentar, Issue #47 bleibt OPEN, `decisions/pending/` unberuehrt,
`issue36-brett-text` nicht gemergt.
