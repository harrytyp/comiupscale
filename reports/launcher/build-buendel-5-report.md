# Build-Pruefung Buendel 5: vier Test-Branches auf `main`

Stand 2026-12-18, Branch `build/buendel-5` von `origin/main` `19e8d6c0`.

Rolle: build. Keine Quelltextfixes, nur Merges (`--no-ff`), Testlaeufe und Bericht.
Score-Zahlen unveraendert erwartet (reine Test-Vorarbeit).

## Ausgangszustand

`git status --short` vor den Merges (fremde Aenderungen, unangetastet):

```
 M scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat
?? opencode.json
?? run/
```

## Python-Hinweis

Im frischen Worktree existiert kein `venv/` (nicht versioniert). Die vier
Testdateien importieren nur stdlib; gefahren wurde deshalb der vorhandene
Interpreter des Haupt-Repos
`/opt/data/local/comi-hd-repo/venv/bin/python3` (Symlink auf `/usr/bin/python3`,
Python 3.13.5). Kein `cargo`, kein Netz, kein C++-Build noetig.

## Merges und Testlaeufe (der Reihe nach)

1. `tests-asset-manifest` (`882afe96`): `git merge --no-ff` ohne Konflikt,
   Merge-Commit `e69d7929`.
   `tests/test_asset_manifest.py`: **rc=0, 7 Tests, OK** (`Ran 7 tests in 0.010s`).
   Bericht `reports/launcher/tests-asset-manifest-report.md` vorhanden.
2. `tests-sd-hd-diff` (`b2af8c52`): `git merge --no-ff` ohne Konflikt,
   Merge-Commit `bd5f981d`.
   `tests/test_sd_hd_diff.py`: **rc=0, 9 Tests, OK** (`Ran 9 tests in 0.159s`).
   Bericht `reports/launcher/tests-sd-hd-diff-report.md` vorhanden.
3. `tests-setup-config` (`d9eb4a08`): `git merge --no-ff` ohne Konflikt,
   Merge-Commit `bd9ad69b`.
   `tests/test_setup_config.py`: **rc=0, 20 Tests, OK** (`Ran 20 tests in 0.009s`).
   Bericht `reports/launcher/tests-setup-config-report.md` vorhanden.
4. `tests-paths-py` (`e7204516`, zwei Commits `7189c4c0` + `e7204516`):
   `git merge --no-ff` ohne Konflikt, Merge-Commit `fb08dae3`.
   `tests/test_paths.py`: **rc=0, 7 Tests, OK** (`Ran 7 tests in 0.001s`).
   Bericht `reports/launcher/tests-paths-py-report.md` vorhanden.

Ergebnis: 43 Tests in vier Dateien, alle rc=0 und `OK`. Keine roten Tests, keine
Abschwaechung.

## Merge-Entscheidung je Branch

- `tests-asset-manifest`: **Ja** (7/7 gruen).
- `tests-sd-hd-diff`: **Ja** (9/9 gruen).
- `tests-setup-config`: **Ja** (20/20 gruen).
- `tests-paths-py`: **Ja** (7/7 gruen).

Alle vier Merges konfliktfrei; alle vier Branches werden auf `main` freigegeben.

## Diff-Umfang

`git diff origin/main..HEAD --stat` (ohne diesen Bericht): 8 Dateien, +922:

```
 reports/launcher/tests-asset-manifest-report.md |  54 +++++++
 reports/launcher/tests-paths-py-report.md       |  88 +++++++++++
 reports/launcher/tests-sd-hd-diff-report.md     |  73 +++++++++
 reports/launcher/tests-setup-config-report.md   | 102 +++++++++++++
 tests/test_asset_manifest.py                    | 167 ++++++++++++++++++++
 tests/test_paths.py                             |  85 +++++++++++
 tests/test_sd_hd_diff.py                        | 160 ++++++++++++++++++++++++
 tests/test_setup_config.py                      | 193 ++++++++++++++++++++++++++
 8 files changed, 922 insertions(+)
```

Plus dieser Bericht `reports/launcher/build-buendel-5-report.md` (neu, 9 Dateien).
Nur die vier Testdateien, vier Branch-Berichte und dieser Bericht; keine
Aenderung an `scripts/`, `setup_wizard/`, `launcher/`, `scummvm/`, `src/`,
`hd/`, `third_party/`, `psp/`, `tools/`, keine Assets, kein `getenv`/`-D`,
kein `scummvm/fork/execs`.

## Git-Log

`git log --oneline origin/main..HEAD` enthaelt die vier Branch-Merges
(`e69d7929`, `bd5f981d`, `bd9ad69b`, `fb08dae3`) sowie die vier
Branch-Commits (`882afe96`, `b2af8c52`, `d9eb4a08`, `7189c4c0`, `e7204516`)
und den Berichts-Commit.

## Freigabe

Bei allen gruenen Schritten: `build/buendel-5` auf `main` gemergt/gepusht
(`git push origin main`).
