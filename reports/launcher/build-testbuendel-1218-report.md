# Build-Bericht: Python-Testbuendel 13 offene `tests-*`-Branches (18.12.2026)

Basis: `origin/main` `a6f4e6db` (Branch `build/testbuendel-1218`).
Testkommando je Branch: `/opt/data/local/comi-hd-repo/venv/bin/python3 tests/test_<thema>.py`
im ausgecheckten Branch, danach jeweils zurueck auf `build/testbuendel-1218`.
Alle 13 Laeufe endeten mit `OK`; `tests-check-setup` hat jedoch nur 9 Tests und
verfehlt damit das erwartete Minimum von 10 Tests und wurde nicht gemergt.

| Branch | Testdatei | Tests | Ausgabe-Ende | Merge |
|---|---|---:|---|---|
| `tests-ab-analyse` | `tests/test_ab_analyse.py` | 15 | `Ran 15 tests ... OK` | ja (`ddc67df3`) |
| `tests-check-setup` | `tests/test_check_setup.py` | 9 | `Ran 9 tests ... OK` | nein (9 < Minimum 10) |
| `tests-issue-autopilot` | `tests/test_issue_autopilot.py` | 16 | `Ran 16 tests ... OK` | ja (`9cf8a0b0`) |
| `tests-ab-compare` | `tests/test_ab_compare.py` | 18 | `Ran 18 tests ... OK` | ja (`4d221826`) |
| `tests-comi-mcp` | `tests/test_comi_mcp.py` | 25 | `Ran 25 tests ... OK` | ja (`69f0d090`) |
| `tests-mask-detect` | `tests/test_mask_detect.py` | 14 | `Ran 14 tests ... OK` | ja (`b9c73cab`) |
| `tests-bildfolge` | `tests/test_bildfolge.py` | 18 | `Ran 18 tests ... OK` | ja (`48b5e966`) |
| `tests-compare-upscale-result` | `tests/test_compare_upscale_result.py` | 11 | `Ran 11 tests ... OK` | ja (`0eb0af45`) |
| `tests-mask-index` | `tests/test_mask_index.py` | 10 | `Ran 10 tests ... OK` | ja (`1e88d487`) |
| `tests-fix-mask-alpha` | `tests/test_fix_mask_alpha.py` | 16 | `Ran 16 tests ... OK` | ja (`305c96ea`) |
| `tests-hd-manifest-gen` | `tests/test_hd_manifest_gen.py` | 10 | `Ran 10 tests ... OK` | ja (`cad2c419`) |
| `tests-sicht-uebersicht` | `tests/test_sicht_uebersicht.py` | 13 | `Ran 13 tests ... OK` | ja (`455340ea`) |
| `tests-validate-hd-mod` | `tests/test_validate_hd_mod.py` | 17 | `Ran 17 tests ... OK` | ja (`a6595695`) |

## Rot / nicht gemergt

- `tests-check-setup`: Testlauf selbst gruen (`Ran 9 tests ... OK`), aber 9 Tests
  unterschreiten das geforderte Minimum von 10 Tests. Branch bleibt ungemergt.

## Nachkontrolle im Merge-Ergebnis

Die 12 gemergten Testdateien wurden nach den Merges im Branch `build/testbuendel-1218`
noch einmal einzeln ausgefuehrt; alle 12 Laeufe meldeten `OK` mit unveraenderten
Testzahlen. `tests/test_check_setup.py` ist im Merge-Ergebnis erwartungsgemaess nicht
enthalten. Kein `cargo`, kein C++-Build, keine Produktionsdatei geaendert.
