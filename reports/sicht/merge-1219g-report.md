# Pruefbericht Build/Emulation: Issue #36 Sichtbeleg hdfontoff=true (1219g)

Stand 2026-12-19, Haupt-Repo `/opt/data/local/comi-hd-repo`, Branch
`build/issue36-hdfontoff-1219` (`8260a4b7`, Basis `812fd86b`). Rolle build.
Kein Quelltext, keine Assets, kein neuer `getenv`-Schalter, nichts geloescht,
nichts verschoben, kein Tag, kein Release, kein Issue-Kommentar, Issue #36
bleibt OPEN, Abnahme bei Kolja.

## Ergebnis: gruen, Sichtbeleg nach main gemergt

Der Branch `build/issue36-hdfontoff-1219` enthielt ausschliesslich den frischen
Sichtbeleg `reports/sicht/36-hdfontoff/` (14 Dateien, 269 Einfuegungen, keine
Loeschungen oder Umbenennungen). Die Regelpruefung gegen `origin/main`
(`812fd86b`) war gruen; der Branch wurde mit `--no-ff` nach main gemergt.

Merge-Commit: `30ef99a6dc8652cae3f279dba22031a6ffb4f5e1`
("Merge branch 'build/issue36-hdfontoff-1219': Sicht #36 frischer
8-Bit-Sichtlauf Raum 9 mit hdfontoff=true"), Autor harrytyp, Eltern
`812fd86b` und `8260a4b7`.

## Pruefzeilen

- `git fetch origin`; `origin/main` vor Merge `812fd86b`, Branch-Kopf
  `8260a4b7`; `git log --oneline origin/main..HEAD --stat` nur
  `reports/sicht/36-hdfontoff/`.
- `git diff --name-status origin/main...build/issue36-hdfontoff-1219`: 14x `A`,
  kein `D`, kein `R`, keine Pfade unter `scummvm/`, `harness/` oder `hd/`.
- `git diff --check origin/main...build/issue36-hdfontoff-1219`: rc 0.
- `seq/` nicht enthalten; kein Rohdump; `index.html` ist der erlaubte
  Sicht-HTML-Beleg.
- `meta.json`: `issue` 36, `room` 9, `stand` 2026-12-19, Lauf mit
  `hdfontoff=true` (Zeilen 8/17 in `laufconfig.ini`, `fontMgr=1/0`).
- `vision_gate/ergebnis.json`: Status `bestanden`, beide Modelle `ja`,
  `best_raum` 9; Fenster `[400,760,480,120]` wie im Auftrag.
- `ausrichtung.txt`: `sicher`, Korrelation 0.962; `messung.txt`: Abweichung
  182068 Pixel; `textpixel_messung.txt`: HD 1860, 8-Bit 640.
- Merge `git -c user.name=harrytyp ... merge --no-ff
  build/issue36-hdfontoff-1219`: konfliktfrei, rc 0.
- `git diff --check HEAD^1 HEAD`: rc 0; `git diff --name-only HEAD^1 HEAD`:
  nur die 14 Belegdateien unter `reports/sicht/36-hdfontoff/`.
- `git diff --check` vor dem Berichts-Commit: rc 0.
- Kein Code, kein `hd/`, kein `scummvm/`, kein neuer `getenv`-Schalter in
  diesem Merge oder Bericht.
