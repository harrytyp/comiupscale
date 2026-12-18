# Build-Bericht Testbuendel 1219

Datum: 18.12.2026
Branch: `build/testbuendel-1219` (Basis `origin/main` = `da67b1ac`)
Rolle: build (bauen/testen/mergen, keine Produktionsdatei geaendert)

## Vorarbeit 1218c

- `build/testbuendel-1218c` (`11449058`) vor dem Merge geprueft:
  `git log --oneline origin/main..build/testbuendel-1218c` und
  `git diff --stat origin/main...build/testbuendel-1218c` (48 Dateien,
  nur Tests und Reports).
- `git merge-base --is-ancestor build/testbuendel-1218c origin/main` vor Merge rc 1.
- Merge mit `git merge --no-ff` ohne Konflikt: `9bb59c9e`.
  Enthalten die 12 bereits gruenen Python-Testbranches des 1218c-Buendels
  (u. a. `tests-add-object-alpha-v6`, `tests-add-object-alpha-v7`,
  `tests-bildfolge`, `tests-check-texture-integrity`, `tests-comi-mcp`,
  `tests-compare-upscale-result`, `tests-deploy-hd`, `tests-diagnose`,
  `tests-fix-mask-alpha`, `tests-fix-shipcom-width`, `tests-fix-white-alpha`,
  `tests-hd-manifest-gen`, `tests-issue-autopilot`, `tests-make-patch`,
  `tests-make-zip`, `tests-mask-detect`, `tests-mask-index`, `tests-root-fix`,
  `tests-validate-hd-mod`, `tests-vision-qa`).

## Gepruefte und gemergte Python-Testbranches

Jeweils in einem freien, aus dem Branch per `git archive` entpackten
Verzeichnis unter `/opt/data/cache/scratch/opencode/lane1219/<branch>` mit
`./venv/bin/python3 tests/test_<thema>.py` gefahren (venv-Symlink auf
`/opt/data/local/comi-hd-repo/venv`). Danach `git merge --no-ff` in
`build/testbuendel-1219` und die Testdatei im Merge-Ergebnis erneut
aufgerufen (jeweils `OK`).

| Branch | Testdatei | Tests | Ausgabe-Ende | Merge | Commit (Merge) |
|---|---|---:|---|---|---|
| `tests-check-masks-and-old` | `tests/test_check_masks_and_old.py` | 20 | `OK (20 tests)` | ja | `94f585f6` |
| `tests-count-obim` | `tests/test_count_obim.py` | 13 | `OK (13 tests)` | ja | `8ab6b5e2` |
| `tests-extract-akos` | `tests/test_extract_akos.py` | 17 | `OK (17 tests)` | ja | `7c225abc` |
| `tests-extract-all-raw` | `tests/test_extract_all_raw.py` | 18 | `OK (18 tests)` | ja | `73fae46b` |
| `tests-make-launcher-sicht` | `tests/test_make_launcher_sicht.py` | 21 | `OK (21 tests)` | ja | `db0c6ba7` |
| `tests-merge-sweeps` | `tests/test_merge_sweeps.py` | 16 | `OK (16 tests)` | ja | `fb81f78b` |
| `tests-obim-liste` | `tests/test_obim_liste.py` | 14 | `OK (14 tests)` | ja | `826f732e` |
| `tests-obim-struktur` | `tests/test_obim_struktur.py` | 19 | `OK (19 tests)` | ja | `6a049e32` |
| `tests-raum-ebenen` | `tests/test_raum_ebenen.py` | 13 | `OK (13 tests)` | ja | `7a6955d2` |
| `tests-top-tags` | `tests/test_top_tags.py` | 12 | `OK (12 tests)` | ja | `2e04224a` |
| `tests-upscale-costumes` | `tests/test_upscale_costumes.py` | 15 | `OK (15 tests)` | ja | `60daf303` |

Keine roten Kandidaten; alle 11 hatten mindestens 10 Tests.

## Tabu-Liste (in aktiven Worktrees, nicht gebaut/angefasst)

Stand waehrend des Laufs (Branches bewegten sich in den Slots):

- `comi-w1`: `tests-final-sweep`
- `comi-w2`: `tests-make-steps-image`
- `comi-w3`: `tests-room-by-room`
- `comi-w4`: `tests-sd-report`
- `comi-w5`: `tests-seq-metrics`
- `comi-w6`: `tests-shift-probe`
- `comi-w7`: `tests-steps-diff` (waehrend Lauf auf `d98b2b41` fortgeschritten)
- `comi-w8`: `tests-steps-room`
- zusaetzlich transient: `wtcheck/tests-check-masks-and-old` (locked, detached)

## Nur gelistet / ausgeschlossen

- Rust-Branches (kein `cargo`, nur aufgelistet): `tests-catalog`,
  `tests-engine-versions` (Aenderung in `launcher/src/services/engine_versions.rs`),
  `tests-logpreview-rs`, `tests-music-rs`, `tests-packcheck`,
  `tests-pipeline-rs`.
- `tests-sicht-uebersicht`: nur auflisten; bereits ueber 1218c in HEAD enthalten.
- `tests-check-setup`: ausgeschlossen (nur 9 Tests, < 10).

## Am Ende offen

- Python-Testbranches in aktiven Worktrees (tabu, nicht bearbeitet):
  `tests-final-sweep`, `tests-make-steps-image`, `tests-sd-report`,
  `tests-seq-metrics`, `tests-steps-diff`, `tests-steps-room`.
- Rust-Branches: `tests-catalog`, `tests-engine-versions`,
  `tests-logpreview-rs`, `tests-music-rs`, `tests-packcheck`,
  `tests-pipeline-rs`.
- `tests-check-setup` (bewusst ausgeschlossen, < 10 Tests).
