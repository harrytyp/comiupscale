# tests-dumps: Kopfpruefung, Vergleich und Skalierung in `harness/dumps.py`

## Ergebnis

- Neue Testdatei `tests/test_dumps.py` mit 13 `test_...`-Methoden.
- `harness/dumps.py` bleibt unveraendert.
- Stdlib `unittest` plus `numpy`; PPM-Dateien nur unter `tempfile.TemporaryDirectory()`,
  kein Netz, kein `subprocess`.
- Fixturen sind synthetische PPM-Bytes und kleine `numpy`-Arrays, keine Bilddateien.

## Tests

`load_ppm`:
- `test_load_ppm_reads_synthetic_2x2`
- `test_load_ppm_rejects_p3_magic`
- `test_load_ppm_rejects_short_header`
- `test_load_ppm_rejects_unreadable_dims`
- `test_load_ppm_rejects_missing_pixel_bytes`

`compare`:
- `test_compare_identical_images`
- `test_compare_single_pixel_diff_41`
- `test_compare_diff_40_is_not_strong`
- `test_compare_shape_mismatch_raises`

`scale_to`:
- `test_scale_to_factor_four_yields_1x1`
- `test_scale_to_factor_four_8x8_to_2x2`
- `test_scale_to_same_size_returns_same_object`
- `test_scale_to_non_integer_factor_unchanged`

## Verifikation

Im Lane-Worktree gibt es kein lokales `venv/`; verwendet wurde der vorhandene gemeinsame
venv. Builder-Kommando im Lane (analog `tests/test_alpha_mask.py`):
`venv/bin/python3 tests/test_dumps.py`

Ausgefuehrt:
`/opt/data/local/comi-hd-repo/venv/bin/python3 tests/test_dumps.py`

Ausgabe:

```
.............
----------------------------------------------------------------------
Ran 13 tests in 0.010s

OK
```

## git diff --stat

```
 reports/launcher/tests-dumps-report.md |  56 ++++++++++++++++
 tests/test_dumps.py                    | 113 +++++++++++++++++++++++++++++++++
```
