# tests-upscale-costumes

Neue Testdatei `tests/test_upscale_costumes.py` (stdlib `unittest`, `tempfile`,
`unittest.mock`, `io`, `contextlib`). `scripts/upscale_costumes.py` bleibt unveraendert.
Keine Builds, keine Emulation, kein echtes RealESRGAN-Binary; alle Temp-Dateien nur unter
`tempfile.TemporaryDirectory()` (Lauf mit `TMPDIR=/opt/data/cache/scratch`).

Basis-HEAD beim Schreiben: `b436865f` (Branch `tests-upscale-costumes`).

## Testzahl

15 `def test_...`-Methoden, alle gruen (`Ran 15 tests ... OK`).

## Testnamen

UpscaleCostumesTest
- test_empty_src_dir_reports_nothing_to_do_and_creates_dst
- test_only_png_files_are_processed
- test_entries_are_sorted
- test_existing_destination_is_skipped_by_default
- test_mixed_existing_and_missing_only_upscales_missing
- test_limit_one_upscales_single_file
- test_limit_zero_upscales_all_files
- test_limit_counts_upscaled_not_skipped
- test_subprocess_command_argument_order
- test_custom_gpu_and_model_are_forwarded
- test_subprocess_timeout_and_capture_options
- test_nonzero_returncode_is_counted_without_crash
- test_only_first_ten_errors_are_reported
- test_error_stderr_is_truncated_to_200_chars
- test_no_progress_suppresses_progress_bar

## Abweichungen (nur Bericht, Produktionscode unangetastet)

- `--skip-existing` ist `action='store_true'` mit `default=True` (Zeile 31): Das Flag ist
  wirkungslos, ein Ausschalten ist nicht vorgesehen. Test prueft das Default-Ueberspringen.
- Fehlerfall: Auftrag erwartet `0 upscaled | 0 skipped | 1 errors`, der Code erhoeht
  `upscaled` jedoch vor `subprocess.run` (Zeile 87) und meldet deshalb
  `1 upscaled | 0 skipped | 1 errors`. Der Test haelt das tatsaechliche Verhalten fest.
- Docstring nennt `Requires: Pillow, numpy, tqdm`; der Code importiert/benutzt nur `tqdm`.
- `--limit` wird als Anzahl der Versuche gezaehlt (inkl. fehlgeschlagener Laeufe), nicht
  als Anzahl erfolgreicher Upscales.

## git diff --stat

```
 reports/launcher/tests-upscale-costumes-report.md |  75 +++++++
 tests/test_upscale_costumes.py                    | 256 ++++++++++++++++++++++
 2 files changed, 331 insertions(+)
```

## Builder-Kommando und Ausgabe

In diesem Worktree ist `./venv` nicht ausgecheckt; der Builder faehrt im Haupt-Repo bzw.
mit vorhandenem venv:

```
TMPDIR=/opt/data/cache/scratch ./venv/bin/python3 tests/test_upscale_costumes.py
```

Lokaler Lauf (gleiches venv aus `/opt/data/local/comi-hd-repo/venv`):

```
TMPDIR=/opt/data/cache/scratch /opt/data/local/comi-hd-repo/venv/bin/python3 tests/test_upscale_costumes.py
```

Ausgabe:

```
...............
----------------------------------------------------------------------
Ran 15 tests in 0.053s

OK
```
