# Testfesthaltung `scripts/comi_mcp.py` (`tests/test_comi_mcp.py`)

Branch: `tests-comi-mcp`
Rolle: coder; `scripts/comi_mcp.py` bleibt unveraendert.

## Testzahl und Testnamen

25 neue `def test_...`-Methoden in `tests/test_comi_mcp.py` (stdlib `unittest`,
`unittest.mock`):

`ToolsTests`:
1. `test_tools_returns_six_unique_names`
2. `test_tools_required_lists_match_schema`

`SendTests`:
3. `test_send_without_writer_returns_error`
4. `test_send_writes_bytes_flushes_and_returns_ok`
5. `test_send_default_wait_sleeps_point_six`

`CallTests`:
6. `test_call_click_uses_send_with_click_command`
7. `test_call_send_forwards_command`
8. `test_call_start_uses_defaults_room_87_seconds_300`
9. `test_call_start_forwards_room_and_seconds`
10. `test_call_unknown_tool_returns_error`

`StartStopTests`:
11. `test_start_already_running_returns_pid`
12. `test_stop_closes_writer_terminates_proc_and_clears_globals`
13. `test_stop_kills_proc_after_wait_timeout`
14. `test_stop_without_running_proc_just_returns_ok`

`StatusTests`:
15. `test_status_without_log_files_returns_empty_lists_and_not_running`
16. `test_status_running_flag_follows_proc_poll`
17. `test_status_reads_last_five_engine_lines_and_cursor_lines`

`MainJsonRpcTests`:
18. `test_main_initialize_response`
19. `test_main_tools_list_returns_six_tools`
20. `test_main_tools_call_stop_returns_json_text_content`
21. `test_main_tools_call_send_without_writer_reports_error`
22. `test_main_notifications_initialized_prints_nothing`
23. `test_main_unknown_method_returns_error_32601`
24. `test_main_broken_json_line_produces_no_output`
25. `test_main_ignores_broken_line_and_answers_next_request`

Isolation: `_proc` und `_writer` werden vor und nach jedem Test auf `None`
gesetzt. `subprocess.Popen`, `os.mkfifo` und `time.sleep` werden nie ausgefuehrt
(Attrappen bzw. `mock.patch`). Fuer `_status` werden `os.path.exists` bzw.
`builtins.open` mit In-Memory-Puffern gepatcht, es entstehen keine Dateien
ausserhalb eines temporaeren Bereichs (im Test sogar gar keine). Kein Netz.

## Erwartung aus dem Code (Abweichung)

Keine inhaltliche Abweichung zwischen Modul-Docstring und Code gefunden. Hinweis:
Der Engine-Logpfad `/opt/data/tmp/comi_mcp_engine.log` ist in `_start` und
`_status` fest verdrahtet und keine Modulkonstante wie `RUN_DIR`/`FIFO`; die
Tests patchen deshalb den Dateizugriff statt eine Konstante umzubiegen. Der
Produktionscode ist unveraendert.

## `git diff --stat`

```
 tests/test_comi_mcp.py | 315 +++++++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 315 insertions(+)
```

Bericht `reports/launcher/tests-comi-mcp-report.md` kommt zusaetzlich als neue
Datei in den Commit.

## Builder-Kommando und Ausgabe

Kommando:

```
./venv/bin/python3 tests/test_comi_mcp.py
```

Beobachtete Ausgabe (hier mit `/opt/data/local/comi-hd-repo/venv/bin/python3`
geprueft, da `venv/` im sparsamen Worktree nicht ausgecheckt ist; der Builder
faehrt das Kommando mit `./venv/bin/python3`):

```
.........................
----------------------------------------------------------------------
Ran 25 tests in 0.006s

OK
```
