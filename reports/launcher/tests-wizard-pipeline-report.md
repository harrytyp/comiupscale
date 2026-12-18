# tests-wizard-pipeline: Setup-Wizard-Pipeline mit stdlib-unittest festhalten

## Ergebnis

- Neue Testdatei `tests/test_setup_wizard_pipeline.py` mit 14 `def test_...`-Methoden.
- `setup_wizard/pipeline.py` und uebriger Produktionscode bleiben unveraendert.
- Kein Build, kein `cargo`, keine Emulation, kein `subprocess` in den Tests, kein Netz.
- Die Tests schreiben keine Datei; alle Schritte werden durch lokale Funktionen ersetzt.
- UI-Importfalle umgangen: vor dem Import von `setup_wizard.pipeline` liegt ein
  `SimpleNamespace` als `setup_wizard.ui` in `sys.modules` (und am Paket).
- Keine Score-Zahl bewegt: 12 offene Issues / 982 HD-Objekte / 0 fehlende State-Dateien.

## Tests (14)

`ProgressProxyTest` (Fake-Inner, kein UI-Lauf):
- `test_add_task_returns_id_and_registers_task`
- `test_update_reports_fraction_and_clamps`
- `test_advance_accumulates_and_reports_fraction`
- `test_total_zero_emits_no_callback`
- `test_unknown_task_id_emits_no_callback`
- `test_add_task_aborts`
- `test_update_aborts`
- `test_advance_aborts`

`RunTest` (`PIPELINE_STEPS` gepatcht, Fake-Progress und Fake-UI):
- `test_run_true_reports_ok`
- `test_run_false_reports_skipped`
- `test_exception_with_error_callback_raises_pipeline_step_failed`
- `test_abort_before_first_step_no_step_start`
- `test_step_start_gets_index_name_total_in_order`
- `test_log_callback_gets_ui_messages_and_restores_ui`

## Builder-Kommando und Ausgabe

Builder-Kommando im Lane-Worktree (sobald `venv/` vorhanden ist):

```
./venv/bin/python3 tests/test_setup_wizard_pipeline.py
```

Im Lane-Worktree gibt es kein lokales `venv/`; zur Vorabpruefung lief derselbe Test mit
dem gemeinsamen venv des Hauptrepos und `PYTHONDONTWRITEBYTECODE=1`:

```
PYTHONDONTWRITEBYTECODE=1 /opt/data/local/comi-hd-repo/venv/bin/python3 tests/test_setup_wizard_pipeline.py
```

Ausgabe (Auszug, `unittest -v`):

```
Ran 14 tests in 0.002s

OK
```

Alle 14 Tests bestanden (`ok`).

## git diff --stat

```
 reports/launcher/tests-wizard-pipeline-report.md |  72 ++++++
 tests/test_setup_wizard_pipeline.py              | 304 +++++++++++++++++++++++
 2 files changed, 376 insertions(+)
```

## Befund (Code vs. Erwartung)

- Keine Abweichung: `PipelineAborted`, `PipelineStepFailed(step, cause)`,
  `_ProgressProxy` (Klemmen auf 0..1, kein Callback bei `total=0` oder unbekannter ID,
  Abbruch vor `add_task`/`update`/`advance`) und `run` (Status `"ok"`/`"skipped"`,
  `error`-Callback, `should_abort` vor dem ersten Schritt, `step_start`-Reihenfolge,
  `log`-Wrapping mit UI-Wiederherstellung im `finally`-Zweig) verhalten sich wie erwartet.
