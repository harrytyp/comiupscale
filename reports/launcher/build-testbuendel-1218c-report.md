# Build-Bericht: Testbuendel 1218c, Python-Testbranches (18.12.2026)

Basis: `origin/main` `b436865f` (Branch `build/testbuendel-1218c`, von `origin/main`).
Vorarbeit `build/testbuendel-1218` (`6a3f6c0b`) konfliktfrei mit `git merge --no-ff`
als `72d75ae6` nach `build/testbuendel-1218c` gemergt.

Testkommando je Branch: `/opt/data/local/comi-hd-repo/venv/bin/python3 tests/test_<thema>.py`
in einem freien Checkout (per `git archive` in `/opt/data/cache/scratch/opencode/bt1218/`),
danach jeweils Kontrollaufruf im Merge-Ergebnis von `build/testbuendel-1218c`.
Alle 11 geprueften Python-Branches endeten mit `OK` und mindestens 10 Tests und wurden
mit `git merge --no-ff` (Commit als harrytyp) gemergt.

| Branch | Testdatei | Tests | Ausgabe-Ende | Merge | Commit |
|---|---|---:|---|---|---|
| `tests-add-object-alpha-v6` | `tests/test_add_object_alpha_v6.py` | 16 | `OK` (`Ran 16 tests`) | ja | `2b7b9462` |
| `tests-add-object-alpha-v7` | `tests/test_add_object_alpha_v7.py` | 21 | `OK` (`Ran 21 tests`) | ja | `8bd6f5dd` |
| `tests-check-texture-integrity` | `tests/test_check_texture_integrity.py` | 12 | `OK` (`Ran 12 tests`) | ja | `2b914e13` |
| `tests-deploy-hd` | `tests/test_deploy_hd.py` | 16 | `OK` (`Ran 16 tests`) | ja | `5ba29d4b` |
| `tests-diagnose` | `tests/test_diagnose.py` | 17 | `OK` (`Ran 17 tests`) | ja | `7e4112d6` |
| `tests-fix-shipcom-width` | `tests/test_fix_shipcom_width.py` | 12 | `OK` (`Ran 12 tests`) | ja | `25430cf7` |
| `tests-fix-white-alpha` | `tests/test_fix_white_alpha.py` | 15 | `OK` (`Ran 15 tests`) | ja | `eb6c4035` |
| `tests-make-patch` | `tests/test_make_patch.py` | 12 | `OK` (`Ran 12 tests`) | ja | `8cb5795e` |
| `tests-make-zip` | `tests/test_make_zip.py` | 11 | `OK` (`Ran 11 tests`) | ja | `be322a06` |
| `tests-root-fix` | `tests/test_root_fix.py` | 11 | `OK` (`Ran 11 tests`) | ja | `2934fd3d` |
| `tests-vision-qa` | `tests/test_vision_qa.py` | 25 | `OK` (`Ran 25 tests`) | ja | `736f46d0` |

## Nachkontrolle im Merge-Ergebnis

Die 11 gemergten Testdateien wurden im Branch `build/testbuendel-1218c` noch einmal
einzeln ausgefuehrt; alle 11 Laeufe meldeten `OK` mit unveraenderten Testzahlen.
Kein `cargo`, kein C++-Build, keine Produktionsdatei geaendert.

## Rot / nicht gemergt

- Keine roten Python-Testbranches in diesem Lauf.
- `tests-check-setup`: nicht geprueft/gemergt (Vorgabe: 9 Tests < Minimum 10).

## Tabu / nur aufgelistet

- Worktree-Branches (nicht angefasst): `tests-add-object-alpha-v4`, `tests-add-object-alpha-v5`,
  `tests-build-object-map`, `tests-check-trns-mask`, `tests-dump-dobj`,
  `tests-extract-costumes-fixed`, `tests-fix-magenta-mask`, `tests-render-cels`,
  `tests-add-costume-alpha` (von `comi-w1` ausgecheckt).
- Rust/nicht-Python (nur aufgelistet, nicht getestet): `tests-catalog`, `tests-packcheck`,
  `tests-engine-versions` (nur Rust-Tests in `launcher/src/services/engine_versions.rs`),
  `tests-logpreview-rs`, `tests-music-rs`, `tests-pipeline-rs`.
- `tests-sicht-uebersicht`: bereits in `origin/main` enthalten (nur aufgelistet).
