# Tests fuer scripts/issue_autopilot.py

Branch `tests-issue-autopilot`, neue Datei `tests/test_issue_autopilot.py` (stdlib
`unittest`, `unittest.mock`, kein Netz, kein `subprocess`, alle Dateien unter
`tempfile.TemporaryDirectory()`). `scripts/issue_autopilot.py` bleibt unveraendert.

## Testzahl

16 Tests, alle gruen.

## Testnamen

1. `test_load_done_ohne_datei_leer`
2. `test_load_done_kanonisches_format`
3. `test_load_done_verschachteltes_objekt`
4. `test_load_done_reine_liste`
5. `test_load_done_verschachtelte_liste`
6. `test_load_done_kaputtes_json_wirft_runtimeerror`
7. `test_load_done_text_wirft_runtimeerror`
8. `test_save_done_und_load_done_umkehrbar`
9. `test_save_done_format_indent_und_neuezeile`
10. `test_load_state_ohne_datei_leer`
11. `test_load_state_liefert_dateiinhalt`
12. `test_build_queue_bekannt_vor_neu_perf_zuletzt`
13. `test_build_queue_erledigte_nummern_fehlen`
14. `test_build_queue_ohne_argument_laedt_done`
15. `test_priority_24_eindeutig_und_perf_teilmenge`
16. `test_gh_bin_liefert_string`

`test_build_queue_bekannt_vor_neu_perf_zuletzt` belegt die Reihenfolge aus dem Code:
offene `[(1,"a"), (9,"b"), (31,"c"), (99,"d"), (2,"e")]` mit leerem `done` ergibt
`[31, 1, 99, 2, 9]` (bekannter Code-Issue 31 aus `PRIORITY` zuerst, neue offene 1/99/2 in
gh-Reihenfolge, PERF 9 zuletzt). `done={"31": {}}` entfernt 31.

## git diff --stat

```
 tests/test_issue_autopilot.py | 132 ++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 132 insertions(+)
```

(ohne den neuen Bericht; zusammen mit dem Bericht zwei neue Dateien im Commit).

## Builder-Kommando und Ausgabe

```
./venv/bin/python3 tests/test_issue_autopilot.py
................
----------------------------------------------------------------------
Ran 16 tests in 0.013s

OK
```

Keine Score-Zahl veraendert (COMI 12 offene Issues / 982 HD-Objekte / 0 fehlende
State-Dateien). Kein Build, keine Emulation, keine Messung.
