# tests-merge-sweeps

Ziel: `harness/merge_sweeps.py` mit stdlib-`unittest` festhalten.
Rolle: coder. Kein Build, keine Emulation, keine schwere Messung ausgefuehrt.
`harness/merge_sweeps.py` bleibt unveraendert.

## Testdatei

`tests/test_merge_sweeps.py` — 16 `def test_...`-Methoden, alle gruen.
Alle Testdateien liegen in `tempfile.TemporaryDirectory()`; `sys.argv` wird per
`mock.patch.object(sys, "argv", [...])` gesetzt; `main()` laeuft in-process unter
`contextlib.redirect_stdout(io.StringIO())`. Keine Pfade unter `/opt/data/projects/`.

## Testnamen

1. `test_later_source_wins`
2. `test_missing_source_reported`
3. `test_missing_source_missing_room_absent`
4. `test_blank_and_whitespace_room_skipped`
5. `test_header_and_semicolon_delimiter`
6. `test_values_passed_through_verbatim`
7. `test_sorting_numeric_and_non_numeric`
8. `test_sorting_trims_room_whitespace`
9. `test_progress_line_format_and_cumulative_count`
10. `test_final_line_format`
11. `test_no_sources_writes_header_only`
12. `test_target_is_overwritten_not_appended`
13. `test_main_returns_none_without_system_exit`
14. `test_main_returns_none_without_sources`
15. `test_duplicate_room_within_source_last_row_wins`
16. `test_progress_counts_unique_rooms_after_overwrite`

## git diff --stat

```
 tests/test_merge_sweeps.py | 221 +++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 221 insertions(+)
```

## Builder-Kommando und Ausgabe

Kommando (im Lane-Worktree mit vorhandenem venv):

```
./venv/bin/python3 tests/test_merge_sweeps.py
```

Erwartete Ausgabe (Ende): `Ran 16 tests ... OK`.

Lokal mit `python3` gegengeprueft (kein venv im Worktree vorhanden):

```
$ python3 tests/test_merge_sweeps.py
...
----------------------------------------------------------------------
Ran 16 tests in 0.016s

OK
```

Builder muss mit `./venv/bin/python3 tests/test_merge_sweeps.py` bestaetigen, dass
Ausgabe `OK` und mindestens 10 Tests erscheinen.
