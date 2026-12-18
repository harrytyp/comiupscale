# tests-fix-magenta-mask Report

Datum: 2026-12-18
Branch: `tests-fix-magenta-mask`
Basis: `2c268e74`

## Ergebnis

- Neue Testdatei: `tests/test_fix_magenta_mask.py` (stdlib `unittest`, `numpy`, `PIL`)
- `scripts/fix_magenta_mask.py` unveraendert
- 14 neue `def test_...`-Methoden, alle gruen

## Testmethoden

`TestMagentaAmount`:
- `test_typical_magenta_returns_minus_green`
- `test_green_larger_than_channels_clips_to_zero`
- `test_mixed_pixel_returns_thirty`
- `test_full_magenta_returns_255`

`TestClean`:
- `test_dry_run_reports_magenta_and_keeps_file_bytes`
- `test_apply_writes_transparency_and_preserves_other_pixels`
- `test_plain_background_is_sauber_without_pixel_geaendert`
- `test_pale_magenta_over_green_plus_40_is_detected`
- `test_pale_magenta_at_exact_green_plus_40_is_not_detected`
- `test_gold_brown_is_not_magenta`
- `test_fully_transparent_pixels_do_not_count_as_opaque`

`TestMain`:
- `test_dry_run_with_backup_dir_flag_creates_no_backup`
- `test_apply_without_backup_dir_writes_without_backup`
- `test_apply_with_backup_dir_creates_backup_and_writes`

Die Tests nutzen `tempfile.TemporaryDirectory(dir="/opt/data/cache/scratch")` mit
synthetischen 1x1- bis 2x2-RGBA-PNGs. `main()` wird nur mit gepatchtem `sys.argv` und
Temp-Ordnern aufgerufen. Es werden keine Dateien aus `hd/`, `release/` oder `assets/`
gelesen.

## Builder-Kommando

```sh
./venv/bin/python3 tests/test_fix_magenta_mask.py
```

Erwartete und mit `/opt/data/local/comi-hd-repo/venv/bin/python3` beobachtete Ausgabe:

```text
..............
----------------------------------------------------------------------
Ran 14 tests in 0.043s

OK
```

## git diff --stat

```text
 reports/launcher/tests-fix-magenta-mask-report.md |  77 ++++++++++++++++
 tests/test_fix_magenta_mask.py                    | 232 ++++++++++++++++++++++++++++
 2 files changed, 309 insertions(+)
```

## Hinweise auf Abweichungen Docstring/Code (nichts geaendert)

- Die Vorgabe nannte das blasse Magenta `(200, 150, 190)` als Treffer mit
  `r > g+40` und `b > g+40`. Im Code gilt aber das strenge `>`: `150 + 40 = 190`,
  also ist `b > g + 40` fuer `190` falsch und der erste Zweig scheitert an
  `g < G_MIN` (150 ist nicht `< 80`). Der Test
  `test_pale_magenta_at_exact_green_plus_40_is_not_detected` haelt dieses
  Grenzverhalten fest; als positiver blasser Magenta-Fall dient `(200, 145, 190)`
  in `test_pale_magenta_over_green_plus_40_is_detected`.
- Der Modulkopf nennt einen Aufruf `--dry-run`, den `main()` per `argparse` nicht
  kennt (nur `--apply` und `--backup-dir`; ohne `--apply` ist `clean` ein Dry-Run).
- Der Modulkopf verspricht "vorher Sicherung anlegen", aber `main()` sichert nur,
  wenn `--apply` UND `--backup-dir` gesetzt sind. Das entspricht den Vorgaben und
  wird in den `TestMain`-Faellen festgehalten.
