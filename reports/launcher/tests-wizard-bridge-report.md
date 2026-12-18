# tests-wizard-bridge — JSON-Bridge Testbericht

Stand: 2026-12-18

## Ergebnis

- Neue Testdatei: `tests/test_setup_wizard_bridge.py`
- Testzahl: 16 `def test_...`-Methoden (stdlib `unittest`, keine Netz-/Subprocess-Zugriffe, Dateisystem nur in `tempfile.TemporaryDirectory()`)
- `setup_wizard/bridge.py`: unveraendert
- Keine Builds, keine Emulation, keine Score-Aenderung.

## Testnamen

JsonEmitterTests:
- `test_emit_writes_one_compact_line_with_trailing_newline`
- `test_two_emit_calls_write_two_lines`

ParserTests:
- `test_parser_requires_config_target_and_json_events`
- `test_parser_accepts_complete_args_without_abort_file`

CallbackTests:
- `test_step_start_emits_expected_event`
- `test_progress_emits_expected_event`
- `test_result_emits_expected_event`
- `test_log_emits_expected_event`
- `test_error_emits_expected_event`
- `test_should_abort_without_path_is_false`
- `test_should_abort_follows_path_exists`

MainTests:
- `test_main_success_returns_zero_and_emits_done_ok`
- `test_main_aborted_returns_two_and_emits_aborted`
- `test_main_step_failed_returns_one_and_emits_failed`
- `test_main_generic_exception_returns_one_with_pipeline_error`
- `test_main_config_load_exception_returns_one_with_config_error`

## Import-Falle

Vor dem Import von `setup_wizard.bridge` wird `sys.modules["setup_wizard.ui"]`
durch ein leeres Stub-Modul ersetzt und `setup_wizard.ui` gesetzt, damit
`setup_wizard.pipeline` ohne `pyfiglet` importiert werden kann. `main` patcht
`bridge.config.load` und `bridge.pipeline.run` mit `unittest.mock`.

## git diff --stat

```
 tests/test_setup_wizard_bridge.py | 233 ++++++++++++++++++++++++++++++++++++++
 1 file changed, 233 insertions(+)
```

## Builder-Kommando und Ausgabe

Der Worktree enthaelt kein lokales `venv/`; die Probe lief mit dem venv des
Haupt-Repos. Im Haupt-Repo lautet der Builder-Aufruf:

```
./venv/bin/python3 tests/test_setup_wizard_bridge.py
```

Ausgefuehrte Variante und Ausgabe:

```
$ /opt/data/local/comi-hd-repo/venv/bin/python3 tests/test_setup_wizard_bridge.py
test_error_emits_expected_event (__main__.CallbackTests.test_error_emits_expected_event) ... ok
test_log_emits_expected_event (__main__.CallbackTests.test_log_emits_expected_event) ... ok
test_progress_emits_expected_event (__main__.CallbackTests.test_progress_emits_expected_event) ... ok
test_result_emits_expected_event (__main__.CallbackTests.test_result_emits_expected_event) ... ok
test_should_abort_follows_path_exists (__main__.CallbackTests.test_should_abort_follows_path_exists) ... ok
test_should_abort_without_path_is_false (__main__.CallbackTests.test_should_abort_without_path_is_false) ... ok
test_step_start_emits_expected_event (__main__.CallbackTests.test_step_start_emits_expected_event) ... ok
test_emit_writes_one_compact_line_with_trailing_newline (__main__.JsonEmitterTests.test_emit_writes_one_compact_line_with_trailing_newline) ... ok
test_two_emit_calls_write_two_lines (__main__.JsonEmitterTests.test_two_emit_calls_write_two_lines) ... ok
test_main_aborted_returns_two_and_emits_aborted (__main__.MainTests.test_main_aborted_returns_two_and_emits_aborted) ... ok
test_main_config_load_exception_returns_one_with_config_error (__main__.MainTests.test_main_config_load_exception_returns_one_with_config_error) ... ok
test_main_generic_exception_returns_one_with_pipeline_error (__main__.MainTests.test_main_generic_exception_returns_one_with_pipeline_error) ... ok
test_main_step_failed_returns_one_and_emits_failed (__main__.MainTests.test_main_step_failed_returns_one_and_emits_failed) ... ok
test_main_success_returns_zero_and_emits_done_ok (__main__.MainTests.test_main_success_returns_zero_and_emits_done_ok) ... ok
test_parser_accepts_complete_args_without_abort_file (__main__.ParserTests.test_parser_accepts_complete_args_without_abort_file) ... ok
test_parser_requires_config_target_and_json_events (__main__.ParserTests.test_parser_requires_config_target_and_json_events) ... ok

----------------------------------------------------------------------
Ran 16 tests in 0.007s

OK
```
