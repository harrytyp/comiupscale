# Phase 6.3 – Upscaler-Screen und Laufsteuerung

Stand: 16.12.2026. Rolle: Coder. Kein Build, kein Testlauf und kein Headless-/Emulatorlauf in dieser Rolle; der Builder fuehrt die Pruefung aus.

## Umgesetzt

- `launcher/src/services/pipeline.rs` (neu, in `launcher/src/services/mod.rs` eingetragen):
  - `UpscaleConfig`/`parse_config`/`load_config`: bildet `mode`, `game.path`, `install.ziel`, `upscale.enabled/engine/model/scale/gpu/tile_size/backend/kaggle.*` und `alpha.enabled/filter/edge/keyfill/key_distance/key_transparent` aus `config.yaml` ab (`pipeline.rs:134`).
  - Ereignisvertrag unveraendert: `parse_event` akzeptiert genau `step_start`, `progress`, `result`, `log`, `error`, `done` als JSON-Zeile (`pipeline.rs:285`).
  - `RunPhase`/`RunState` (`pipeline.rs:395`, `pipeline.rs:438`): Zustaende bereit, laufend, Fortschritt je Step, Erfolg, Fehler, abgebrochen.
  - Vorflug `check_preflight` (`pipeline.rs:692`): GPU/Vulkan, RAM, Plattenplatz und Komponentenstatus; Fehler werden vor dem Start geliefert.
  - `BridgeRequest` (`pipeline.rs:871`) und `start_run` (`pipeline.rs:950`): Kindprozess mit Argumentliste (`--config`, `--target`, `--json-events`, `--abort-file`, optional `--resume`), Ausgabe ueber stdout-Zeilen, Logdatei optional, kein Shell-String.
  - Maschinen-Lock ueber `services::lock::Lock`; Abbruch schreibt Storno-Sentinel und beendet die eigene Prozessgruppe (POSIX `process_group(0)` + `kill`, Windows `taskkill /T`), nie fremde Prozesse (`pipeline.rs:1137`).
  - `finish`/`poll` (`pipeline.rs:1229`, `pipeline.rs:1252`): Prozessbaum wird abgewartet, Lock freigegeben, Ergebnis persistiert.
- `launcher/src/services/state.rs`: `UpscalerResult` plus atomare Ablage als State-Teil `comi-hd-upscaler.json` neben `comi-hd-state.json` (`state.rs:192`, `read_upscaler_result` `state.rs:273`, `write_upscaler_result` `state.rs:285`). Der bestehende `StateDoc` blieb unveraendert, damit die nicht freigegebenen Module `engine_versions.rs`, `catalog.rs`, `install.rs`, `updater.rs` nicht angefasst werden mussten.
- `launcher/src/screens.rs`: eigener Upscaler-Screen (`screens.rs:1588`) mit Options-/Vorflugkarte (`screens.rs:1341`), Step-Fortschritt (`screens.rs:1475`), Log (`screens.rs:1545`), Start/Abbrechen/Wiederaufnehmen (`screens.rs:1307`). Kaggle erscheint im Standardpfad nicht als sichtbarer Hauptweg; lokaler Backend-Text ist `lokal`, ein abweichender Backend-Wert nur `optional (versteckt)`.
- `launcher/src/app.rs`: `RunHandle`/`UpscalerUi` (`app.rs:331`, `app.rs:407`), Aktionen `upscaler_start_action`/`upscaler_resume_action`/`upscaler_cancel_action` (`app.rs:642` ff.), Demo-Zustaende (`app.rs:433`) und Poll-Anbindung (`app.rs:814`). Neuer UI-Zustand `Stage::Aborted` (`app.rs:120`), in `main.rs` fuer `--state aborted` und die Layout-Pruefung freigegeben.
- `launcher/tests/upscaler.rs` (neu): Fake-Helfer per `/bin/sh` mit Argumentliste, Ausgabe der JSON-Zeilen.

## Tests (Builder ausfuehren)

Befehl: `cargo test --manifest-path launcher/Cargo.toml`

Neue Tests in `launcher/tests/upscaler.rs`:

- `event_contract_parses_and_ui_states_follow_events` (`upscaler.rs:102`): Ereignisparser, Zustaende bereit/laufend/Fortschritt/Erfolg/Fehler/abgebrochen und ungueltige Zeilen.
- `fake_helper_events_reach_state_and_result_lands_in_state` (`upscaler.rs:228`): Fake-Helfer sendet alle Events, Fortschritt/Log/Steps kommen an, Ergebnis landet im State-Teil.
- `second_start_is_blocked_and_cancel_frees_lock_and_only_own_tree` (`upscaler.rs:275`): zweiter Start blockiert am Lock; Abbrechen schreibt Sentinel, beendet Enkelprozess im eigenen Prozessbaum, laesst fremden Prozess unberuehrt, Lock frei und Ergebnis `aborted`.
- `preflight_errors_appear_before_helper_is_started` (`upscaler.rs:353`): fehlender Plattenplatz, RAM, Komponenten und Vulkan erzeugen Fehler vor dem Spawn; Fake-Helfer-Marker und Lock bleiben unberuehrt.
- `resume_and_bridge_arguments_use_argument_list` (`upscaler.rs:409`): `--resume`, getrennte Argumente fuer Config/Ziel/Events/Cancel.
- `config_options_are_fully_mapped` (`upscaler.rs:438`): vollstaendige Abbildung der Config-Felder inkl. Alpha/Kaggle-Felder im Parser.
- `upscaler_screen_shows_states_options_preflight_and_hides_kaggle` (`upscaler.rs:500`): UI-Baum fuer bereit/laufend/Fortschritt/Erfolg/Fehler/abgebrochen, Options- und Vorflug-Keys, kein sichtbarer Kaggle-Hauptweg.
- `pipeline_events_are_not_shell_concatenated` (`upscaler.rs:574`): Flags und Pfade bleiben getrennte Argumente.

Zusaetzlich betroffen: bestehende `launcher/src/main.rs`-Tests `every_screen_state_and_size_fits_without_overlap` (neuer Zustand `aborted`, Scroll-Ausnahmen fuer `upscaler-options-scroll`/`upscaler-steps-scroll`/`upscaler-log-scroll`) und die unveraenderten Smoke-/Snapshot-Tests.

## Offene Punkte / Builder-Hinweise

- Die echte Bridge aus Task 6.2 ist in diesem Branch noch nicht gemergt; der Test nutzt den Fake-Helfer. Der Screen bindet in Produktion `python3 setup_wizard/bridge.py` als Argumentliste an und meldet fehlende Bridge vor dem Start als fehlende Komponente.
- In diesem Worktree war `setup_wizard/config.yaml` wegen des Sparse-Checkouts nicht sichtbar; der Parser wurde mit einer eingebetteten Config-Fixture geprueft. Der Produktionspfad sucht `setup_wizard/config.yaml`, `config.yaml` und `config.yaml` neben dem Binary.
- Bitte im Build pruefen: `cargo test --manifest-path launcher/Cargo.toml` (inkl. neuer Integrationstest und Layout-Test fuer `upscaler`/`aborted`).
