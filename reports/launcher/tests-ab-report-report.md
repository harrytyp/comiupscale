# Testfesthaltung `harness/ab_report.py` (`tests/test_ab_report.py`)

Branch: `tests-ab-report`
Rolle: coder; `harness/ab_report.py` bleibt unveraendert.

## Testzahl und Testnamen

11 neue `def test_...`-Methoden in `tests/test_ab_report.py` (stdlib `unittest`):

`AbReportLoadTests`:
1. `test_load_missing_path_returns_empty_list`
2. `test_load_reads_semicolon_csv_as_dicts`

`AbReportMainTests`:
3. `test_main_reports_alignment_offsets`
4. `test_main_reports_covered_area_percentage`
5. `test_main_reports_missing_hd_asset_percentage`
6. `test_main_lists_largest_areas_ignoring_dash`
7. `test_main_appends_scroll_camera_fahrt`
8. `test_main_skips_unauffaellig_and_below_minimum`
9. `test_main_skips_unparseable_schwere`
10. `test_main_header_and_indented_room_rows`
11. `test_main_without_befunde_csv_prints_zero_header`

Steuerung: `sys.argv` per `unittest.mock.patch.object`, `stdout` per
`contextlib.redirect_stdout`, alle CSV-Dateien unter `tempfile.TemporaryDirectory()`.
Kein Netz, kein `subprocess`.

## Erwartung aus dem Code (Abweichung)

`harness/ab_report.py` gibt die Raumzeilen in Dateireihenfolge aus, nicht sortiert nach
Schwere. Der Docstring verspricht "sortiert nach Schwere"; die Tests halten das
tatsaechliche Codeverhalten fest. Die Abweichung ist nicht angefasst worden.

## `git diff --stat`

```
 tests/test_ab_report.py | 256 ++++++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 256 insertions(+)
```

Bericht `reports/launcher/tests-ab-report-report.md` kommt zusaetzlich als neue Datei
in den Commit.

## Builder-Kommando und Ausgabe

Kommando:

```
./venv/bin/python3 tests/test_ab_report.py
```

Erwartete/beobachtete Ausgabe (hier mit `python3` 3.14.9 geprueft, da `venv/` im
sparsamen Worktree nicht ausgecheckt ist; der Builder faehrt das Kommando mit
`./venv/bin/python3`):

```
...........
----------------------------------------------------------------------
Ran 11 tests in 0.008s

OK
```
