# tests-hd-diagnose report

## Testzahl

12 `def test_...`-Methoden in `tests/test_hd_diagnose.py`, alle bestanden (`OK`).

## Testnamen

- `test_parse_log_reads_all_nine_patterns`
- `test_hddbg_lines_with_same_room_count_frames_and_unique_room`
- `test_missing_patterns_keep_defaults`
- `test_empty_file_gives_defaults_and_zero_frames`
- `test_diagnose_healthy_stand_contains_alles_ok`
- `test_diagnose_reports_no_hd_costume_count`
- `test_diagnose_reports_load_fail_count`
- `test_diagnose_reports_issue_count`
- `test_diagnose_output_contains_filename`
- `test_diagnose_reports_missing_background`
- `test_diagnose_reports_zero_font_chars`
- `test_diagnose_lists_unique_hits_and_misses`

## git diff --stat

```
 reports/launcher/tests-hd-diagnose-report.md |  43 +++++
 tests/test_hd_diagnose.py                    | 233 +++++++++++++++++++++++++++
 2 files changed, 276 insertions(+)
```

## Builder-Kommando und Ausgabe

```
$ ./venv/bin/python3 tests/test_hd_diagnose.py
............
----------------------------------------------------------------------
Ran 12 tests in 0.007s

OK
```

Lokal mit `/opt/data/local/comi-hd-repo/venv/bin/python3 tests/test_hd_diagnose.py` im Lane-Worktree
verifiziert; keine Netz-, Subprocess- oder echten Logdateien verwendet, alle Fixtures liegen in
`tempfile.TemporaryDirectory()`.
