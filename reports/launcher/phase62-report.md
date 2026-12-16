# Phase 6.2: JSON-Bridge zur bestehenden Pipeline

Stand: launcher-62 auf Basis `8900ebca` (Merge launcher-55). Keine Score-Zahl geaendert.

## Umsetzung

- `setup_wizard/bridge.py:34` — CLI `--config <yaml> --target <dir> --json-events [--abort-file <pfad>]`.
  Argumente werden ueber `argparse` geparst, es gibt keine Shell-Konkatenation und keinen
  `getenv`-Zugriff.
- `setup_wizard/bridge.py:90` — laedt die Config, setzt `install.ziel` auf das absolute Ziel,
  ruft ausschliesslich `pipeline.run(cfg, callbacks=callbacks)` auf und schreibt JSON-Zeilen
  ueber `JsonEmitter` (`setup_wizard/bridge.py:22`).
- Ereignisse: `step_start` (`index`, `name`, `total`), `progress` (`index`, `fraction`),
  `result` (`index`, `status` = `ok`/`skipped`), `log` (`message`), `error` (`message`, `step`)
  und `done` (`status`, `exit`).
- Exit-Codes: `done ok` = 0, `done failed` = 1, `done aborted` = 2.
- Abbruch: `should_abort` prueft die Sentinel-Datei vor jedem Schritt, in `add_task`,
  `update`/`advance` des Fortschritts-Proxy und nach der Schleife; `PipelineAborted` beendet
  den Lauf ohne zweiten Pipeline-Pfad.
- `setup_wizard/config.py:75` — `load(path=None)` nimmt optional einen expliziten YAML-Pfad;
  ein fehlender expliziter Pfad wirft `FileNotFoundError`. Aufrufe ohne Argument bleiben
  unveraendert.
- `setup_wizard/pipeline.py:600` — `run(cfg, callbacks=None)`; ohne Callbacks bleibt das
  Verhalten exakt wie bisher. Callbacks liefern nur Step-/Fortschritts-/Log-/Fehlerereignisse.
  `_ProgressProxy` (`setup_wizard/pipeline.py:543`) berechnet `completed/total` als Fraction.
- UI-Logs (`ui.info/success/warn/error`) werden nur bei gesetztem `log`-Callback zusaetzlich
  weitergereicht; danach werden die Originalfunktionen wiederhergestellt.

## Tests

Datei: `tests/test_launcher_contract.py`

- `test_thirteen_steps_emit_ordered_events_progress_and_logs` (`:129`): 13 monkeygepatchte
  Schritte, Reihenfolge/Indizes/`total=13`, Fortschritt (`0.42`), Logs, `result=skipped`,
  Zielordner und `done ok` mit Exit 0.
- `test_step_failure_emits_error_and_failed_done` (`:176`): Fehler im Schritt -> genau ein
  `error`-Event mit Schrittname, nachfolgender Schritt laeuft nicht, `done failed`, Exit 1.
- `test_abort_sentinel_ends_run_cleanly` (`:198`): Sentinel im laufenden Schritt -> naechster
  Schritt startet nicht, `done aborted`, Exit 2.
- `test_abort_sentinel_present_before_start` (`:223`): Sentinel vor Start -> kein
  `step_start`, `done aborted`, Exit 2.
- `test_existing_pipeline_run_without_callbacks_unchanged` (`:242`): `pipeline.run(cfg)`
  funktioniert weiter, `callbacks` ist optional.
- `test_exactly_one_pipeline_module_exists` (`:260`): genau ein Pipeline-Modul
  (`setup_wizard/pipeline.py`), nur dort wird `PIPELINE_STEPS` definiert.
- `test_bridge_has_no_second_pipeline_or_getenv` (`:292`): Bridge enthaelt keinen zweiten
  Pipeline-Pfad und kein `getenv`.
- `test_setup_version_still_works` (`:300`): `python3 setup.py --version` bleibt Exit 0.

## Was der Builder pruefen muss

1. `python3 tests/test_launcher_contract.py` (erwartet gruen, Exit 0).
2. `python3 setup.py --version` (erwartet `COMI Upscaled v...`, Exit 0).
3. Falls vorhanden: bestehende Pipeline-Aufrufe/Tests unveraendert (Monkeypatch-Test oben
   deckt `pipeline.run(cfg)` ab).

Fuer diesen Coder-Lauf wurden keine Builds, Emulatorlaeufe oder schweren Messlaeufe
ausgefuehrt. Es wurde nur `py_compile` als Syntaxkontrolle genutzt.
