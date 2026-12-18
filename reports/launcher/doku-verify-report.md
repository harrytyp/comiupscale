# doku-verify: `docs/VERIFY.md` an Zaehlung und Pruefskript angepasst

Branch `doku-verify`, Basis `origin/main` (`5e7d4cc2`, `git branch --show-current` = `doku-verify`).
Geaendert wurden nur `docs/VERIFY.md` und dieser Bericht. Kein Build, kein Lauf von
`scripts/verify_release.sh`, keine Messung.

## Zaehlbefehle und Ausgabe

Im Worktree ausgefuehrt:

    $ wc -l docs/asset-manifest.txt
    26662 docs/asset-manifest.txt

    $ grep -vc '^#' docs/asset-manifest.txt
    26661

    $ grep -c . docs/asset-manifest.txt
    26662

    $ head -1 docs/asset-manifest.txt
    # Pfad	Groesse	SHA-256  (release/linux/hd)

Damit: 26662 Zeilen der Manifestdatei, davon 1 Kopfzeile (`^#`), 26661 Pfadeintraege/DATEIEN.
`release/linux/hd` ist in diesem Sparse-Worktree nicht ausgecheckt (`ls -d release/linux/hd`:
`No such file or directory`); die Dateizahl 26661 stammt hier aus der Manifestzaehlung.
Die ausfuehrende Pruefung ist `scripts/asset_manifest.py --check` (`scripts/verify_release.sh:49`);
dessen Erfolgstext zaehlt mit `grep -c . docs/asset-manifest.txt` weiterhin 26662 Zeilen
(inklusive Kopfzeile, `scripts/verify_release.sh:50`).

## Geaenderte Zeilen in `docs/VERIFY.md`

Zeile 11, vorher:

    | 2 | HD-Assets gegen `docs/asset-manifest.txt` | 26662 Dateien, keine Abweichung |

Zeile 11, nachher:

    | 2 | HD-Assets gegen `docs/asset-manifest.txt` | 26661 Dateien (26662 Manifestzeilen mit Kopfzeile, 26661 Pfade), keine Abweichung; prueft `scripts/asset_manifest.py --check` |

Zeile 13, vorher:

    | 4 | Raumvergleich, neuestes Ergebnis in `reports/final_save*/` | kein Raum ueber 10 Prozent, Mittel unter 1 Prozent |

Zeile 13, nachher:

    | 4 | Raumvergleich, neuestes `gleicher_frame.csv` unter `reports/*/` (`/opt/data/projects/comi-hd/reports/*/gleicher_frame.csv`) | kein Raum ueber 10 Prozent, Mittel unter 1 Prozent |

Abweichung Punkt 4 belegt: der alte Text nannte nur `reports/final_save*/`. Das Skript
liest tatsaechlich das neueste `gleicher_frame.csv` unter allen
`/opt/data/projects/comi-hd/reports/*/`:

    scripts/verify_release.sh:80:
    CSV="$(ls -t /opt/data/projects/comi-hd/reports/*/gleicher_frame.csv 2>/dev/null | head -1)"

Nur der Kommentarkopf `scripts/verify_release.sh:12` nennt noch
`reports/final_save/gleicher_frame.csv`; das Skript selbst nicht angefasst (auftragsgemäss).

Tabelle und Skriptschritte: `docs/VERIFY.md` fuehrt 1, 1b, 2, 3, 4; die Abschnitte im
Skript sind `echo "== 1. Engine"` (`:25`), `== 1b. Windows-Binary` (`:34`), `== 2. HD-Assets`
(`:48`), `== 3. Texture-Packs` (`:56`), `== 4. Raumvergleich` (`:64`). Reihenfolge und
Anzahl decken sich. (Der Kommentarkopf `scripts/verify_release.sh:7-12` nennt 1b nicht;
nicht Teil dieser Doku-Aenderung.)

## `git diff --stat` (Doku-Aenderung)

    $ git diff --stat -- docs/VERIFY.md
     docs/VERIFY.md | 4 ++--
     1 file changed, 2 insertions(+), 2 deletions(-)

## Fuer den Builder zu pruefen

- `bash scripts/verify_release.sh` mit vorhandenem `release/linux/hd` und Messergebnis;
  erwartet weiterhin Punkt 2 ok mit `26662 Zeilen` (Skriptzaehlung) und Punkt 4 aus
  dem neuesten `gleicher_frame.csv` unter `reports/*/`.
- Sicherstellen, dass in der builder-Umgebung `release/linux/hd` 26661 Dateien enthaelt
  und `scripts/asset_manifest.py --check` sie als 26661 erwartet/26661 vorhanden meldet.
