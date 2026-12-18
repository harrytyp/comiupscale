# Merge-Pruefung Coder-Branch 1218i (Issue #40 README)

- Stand: 2026-12-18
- Lane-Branch: `build/sichtbranches-1218i` (Report-Commit; Merge-Stand `f7dd46d7` ist auf `origin/main`)
- Gepruefter Branch: `issue40-readme` (`4441c046`)
- Basis: `origin/main` beim Start `4b6592dba5cd96f05b465ccf681dcdbbc9c1090d`
- Arbeitsbaum: `/opt/data/worktrees/comi-build`
- Rolle: build (Pruefung, Merge, Push, Bericht; keine Quelltextfixes)

## Ausgangslage

- `issue40-readme` (`4441c046`) lag im Lane-Worktree `/opt/data/worktrees/comi-build`
  und war einen Commit vor dem damaligen `origin/main` (`4b6592db`).
- `git fetch origin` ergab `origin/main` = `4b6592dba5cd96f05b465ccf681dcdbbc9c1090d`.
- Bericht `reports/konform/issue40/readme_vereinfacht.md` gelesen; die
  Pruefzeilen stimmen mit der Laufmeldung ueberein.
- Fremde Arbeitsbaum-Dateien (`opencode.json`, `run/`) blieben unangetastet und
  uncommittet. Lokaler `main` im Haupt-Repo (`83dd9dad`) wurde nicht
  umgeschaltet und nicht angefasst. `comi-w2` liegt auf `issue40-release-link`
  und wurde nicht bearbeitet.

## Diff-Pruefung `origin/main..issue40-readme`

`git diff --stat 4b6592db..4441c046` (rc=0):

```
 README.md                                     | 628 +++-----------------------
 docs/CD_QUALITY_MUSIC.md                      |  42 ++
 docs/FAQ.md                                   |  23 +
 docs/INSTALL-DETAILS.md                       | 357 +++++++++++++++
 docs/LAUNCHER.md                              | 135 ++++++
 reports/konform/issue40/readme_vereinfacht.md | 115 +++++
 6 files changed, 725 insertions(+), 575 deletions(-)
```

`git diff --name-only 4b6592db..4441c046`:

```
README.md
docs/CD_QUALITY_MUSIC.md
docs/FAQ.md
docs/INSTALL-DETAILS.md
docs/LAUNCHER.md
reports/konform/issue40/readme_vereinfacht.md
```

Genau die 6 erwarteten README-/Docs-/Berichtsdateien; keine Code-, Asset- oder
`hd/`-Pfade, keine Loeschungen.

## Pruefzeilen vor dem Merge

| Pruefung | Ergebnis | rc |
|---|---|---:|
| `git diff --stat 4b6592db..4441c046` | genau 6 erwartete Dateien | 0 |
| `wc -l README.md` | `83 README.md` | 0 |
| `grep -niE 'hd_assets_part|/releases/download/hd_assets|archive\.org/details/COMI_4k' README.md` | 0 Treffer | 1 (erwartet) |
| Linkpruefung `test -f` fuer alle README-Ziele (12 Ziele) | alle `0` | 0 |
| `git diff --check 4b6592db..4441c046` | keine Ausgabe | 0 |
| `git diff --check 4b6592db..f7dd46d7` | keine Ausgabe | 0 |
| `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` | `21` | 0 |
| Score `python3 /opt/data/scripts/score_projects.py` | `COMI: 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien` | 0 |

README-Ziele (`test -f`, alle rc=0):

```
LICENSING.md, build/BUILD.md, docs/ASSET_PIPELINE.md, docs/BUILD.md,
docs/BUILD_MATRIX.md, docs/CD_QUALITY_MUSIC.md, docs/FAQ.md,
docs/INSTALL-DETAILS.md, docs/LAUNCHER.md, docs/OFFENE-FEHLER.md,
docs/RELEASE-PROCESS.md, docs/screenshots/room9.png
```

Kein Quelltext, keine Tests und keine Assets geaendert; ein Build war nicht
erforderlich. Kein neuer `getenv`-Schalter (unveraendert 21).

## Merge, Push, Remote-Pruefung

- Merge `--no-ff` `issue40-readme` -> `build/sichtbranches-1218i`:
  `f7dd46d7412eaee627a8ac8e62b788fc2c2fd578`
  (Eltern `4b6592db` und `4441c046`), Commit als `harrytyp`.
- Push `HEAD:main`: `4b6592db..f7dd46d7  HEAD -> main`.
- `git rev-parse origin/main` = `f7dd46d7412eaee627a8ac8e62b788fc2c2fd578`.
- `git merge-base --is-ancestor 4441c046 origin/main` -> **rc=0**.
- `git merge-base --is-ancestor f7dd46d7 origin/main` -> **rc=0**.
- `main` war damit bereits gepusht; der Sweep-Branch mit diesem Bericht wird
  nicht in `main` gemergt.

## Score-Zeile

`COMI: 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`
