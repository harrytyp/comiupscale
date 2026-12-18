# Tests: `scripts/make_launcher_sicht.py`

Branch `tests-make-launcher-sicht`, Stand 2026-12-18.

Neue Testdatei `tests/test_make_launcher_sicht.py` (stdlib `unittest`) mit
**21 Testmethoden**. `scripts/make_launcher_sicht.py` bleibt unveraendert.
Alle Fixture-Dumps, `delta.txt` und `index.html` liegen in
`tempfile.TemporaryDirectory()`; `OUT`/`DUMPS` werden fuer `build_html()` und
`main()` per `unittest.mock.patch.object` auf das Temp-Verzeichnis gebogen.
Es wird nichts aus `reports/`, `hd/`, `release/` oder `assets/` gelesen.

## Testnamen

1. `test_parse_dump_keeps_only_valid_tab_entries`
2. `test_unquote_resolves_quotes_and_escapes`
3. `test_unquote_leaves_plain_text`
4. `test_by_key_first_match_and_text_of_quotes`
5. `test_text_of_missing_key_raises_system_exit`
6. `test_indexed_keys_sorts_numbers_and_ignores_suffix`
7. `test_parse_versions_valid_fixture`
8. `test_parse_versions_rejects_wrong_part_count`
9. `test_parse_versions_rejects_missing_bytes_suffix`
10. `test_parse_versions_rejects_missing_notes_url`
11. `test_parse_versions_requires_rows`
12. `test_parse_engine_valid_fixture`
13. `test_parse_engine_rejects_errors`
14. `test_parse_delta_keine_and_package_list`
15. `test_parse_delta_rejects_invalid_lines`
16. `test_sort_keys_compare_numerically`
17. `test_delta_cell_all_kinds_and_escapes`
18. `test_status_cell_all_states_and_escapes`
19. `test_engine_status_cell_all_states_and_missing_linux`
20. `test_build_html_uses_temp_fixtures_and_escapes`
21. `test_main_writes_html_into_patched_out_dir`

## `git diff --stat`

```
 tests/test_make_launcher_sicht.py | 706 ++++++++++++++++++++++++++++++++++++++
 1 file changed, 706 insertions(+)
```

(Hinweis fuer den finalen Commit: zusaetzlich kommt dieser Bericht hinzu.)

## Builder-Kommando und Ausgabe

Vorgesehenes Builder-Kommando:

```
./venv/bin/python3 tests/test_make_launcher_sicht.py
```

Im Lane-Worktree existiert kein `./venv/bin/python3`; die Testdatei benutzt nur
stdlib und wurde deshalb mit dem System-Python geprueft:

```
$ python3 tests/test_make_launcher_sicht.py
.....................
----------------------------------------------------------------------
Ran 21 tests in 0.014s

OK
```

Builder prueft abschliessend im Bau-/Testlauf mit `./venv/bin/python3`.
