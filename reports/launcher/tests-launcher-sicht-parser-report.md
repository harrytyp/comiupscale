# Bericht: Tests fuer den Launcher-Sicht-Parser

Branch `tests-launcher-sicht-parser` (Basis `4e425788`, `origin/main`).
Rolle: coder. Produktionscode `scripts/make_launcher_sicht.py` unveraendert.
Neu: `tests/test_launcher_sicht_parser.py`.

## Ergebnis

- 18 Testmethoden in 6 `TestCase`-Klassen, nur Standardbibliothek (`unittest`,
  `tempfile`, `pathlib`), kein Netz, kein HTML-Build, kein `main`-Aufruf.
- Fixturen liegen als Text in `tempfile.TemporaryDirectory()`; `parse_versions`
  und `parse_engine` laufen ueber `parse_dump` auf den temporaeren Dumps.
- Keine neue Abhaengigkeit, keine Aenderung ausser Testdatei und Bericht.

## Testnamen

1. `CellTest.test_delta_cell_examples`
2. `CellTest.test_status_cell_examples`
3. `EscAndSortTest.test_engine_sort_key_strips_v_and_compares_numerically`
4. `EscAndSortTest.test_esc_escapes_special_characters`
5. `EscAndSortTest.test_version_sort_key_numeric_parts`
6. `IndexedKeysTest.test_indexed_keys_sorted_ignores_foreign_prefixes_and_dedupes`
7. `ParseDeltaTest.test_parse_delta_invalid_line_raises_system_exit`
8. `ParseDeltaTest.test_parse_delta_packages_and_keine`
9. `ParseDumpTest.test_parse_dump_valid_lines_skips_lines_without_tab_and_bare_flag`
10. `ParseEngineTest.test_parse_engine_row_and_platforms`
11. `ParseVersionsTest.test_parse_versions_full_row`
12. `ParseVersionsTest.test_parse_versions_missing_notes_url_raises_system_exit`
13. `ParseVersionsTest.test_parse_versions_without_rows_raises_system_exit`
14. `ParseVersionsTest.test_parse_versions_wrong_field_count_raises_system_exit`
15. `UnquoteAndLookupTest.test_by_key_finds_entry_and_returns_none_for_missing_key`
16. `UnquoteAndLookupTest.test_text_of_unquotes_and_missing_key_raises_system_exit`
17. `UnquoteAndLookupTest.test_unquote_escapes`
18. `UnquoteAndLookupTest.test_unquote_strips_quotes_and_whitespace`

## git diff --stat

```
tests/test_launcher_sicht_parser.py | 296 ++++++++++++++++++++++++++++++++++++
1 file changed, 296 insertions(+)
```

## Builder-Kommando und Ausgabe

Kommando im Lane-Verzeichnis:

```
venv/bin/python3 tests/test_launcher_sicht_parser.py
```

Die Lane hat kein eigenes `venv/`; der Lauf erfolgte mit dem Interpreter des
Haupt-Repos (`/opt/data/local/comi-hd-repo/venv/bin/python3`, symlink auf
`/usr/bin/python3`):

```
$ /opt/data/local/comi-hd-repo/venv/bin/python3 tests/test_launcher_sicht_parser.py -v
...
Ran 18 tests in 0.010s

OK
```

Ausgabe ohne `-v`:

```
----------------------------------------------------------------------
Ran 18 tests in 0.010s

OK
```
