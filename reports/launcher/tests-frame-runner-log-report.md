# Testbericht frame_runner.Log

Stand: 2026-12-18, Branch `tests-frame-runner-log`, Basis `19e8d6c0`.

## Umfang

Neue Testdatei `tests/test_frame_runner_log.py` (stdlib `unittest`, nur temporaere Dateien
unter `tempfile.TemporaryDirectory()`, kein Netz, kein `subprocess`, kein `main`, kein
ScummVM/Display). `tools/frame_runner.py` bleibt unveraendert.

Testzahl: 9

Tests:

- `test_write_no_stamp_exact_line`
- `test_write_no_stamp_rstrip_trailing_newlines`
- `test_write_stamp_prefix_and_suffix`
- `test_mark_first_image_has_frame_runner_name_and_time`
- `test_mark_same_name_keeps_first_timestamp`
- `test_mark_empty_detail_writes_name_line`
- `test_mark_detail_is_written`
- `test_elapsed_nonnegative_and_grows`
- `test_close_closes_file_and_content_has_newlines`

## git diff --stat

```
 reports/launcher/tests-frame-runner-log-report.md | 50 ++++++++++++
 tests/test_frame_runner_log.py                    | 96 +++++++++++++++++++++++
 2 files changed, 146 insertions(+)
```

## Builder-Kommando und Ausgabe

Vorgesehen (Builder, Haupt-Repo mit venv):

```
./venv/bin/python3 tests/test_frame_runner_log.py
```

Erwartete Ausgabe: `OK` mit 9 Tests.

In diesem Worktree ist `./venv/bin/python3` nicht ausgecheckt; die leichte unittest-Laeufigkeit
wurde daher mit `python3 tests/test_frame_runner_log.py -v` geprueft:

```
Ran 9 tests in 0.010s

OK
```
