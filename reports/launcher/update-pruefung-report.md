# COMI Launcher Update-Pruefung: Knopf an Dienstschicht verdrahtet

Stand 2026-12-17, Branch `launcher-update-pruefung` von `origin/main`
(`3c67473f`).

## Dateien

Geaendert:

- `launcher/src/app.rs` — `UpdateUi` (`result`, `installed_launcher`,
  `installed_engine`, `available_launcher`, `available_engine`, `tag`,
  `notes_url`, `official_build`, `message`, `error`) im `State`, mit
  `production()` (Launcher-Version aus `CARGO_PKG_VERSION`, Engine-Version und
  `official_build` aus `comi-hd-state.json`) und `demo()`. Handler
  `update_check_action(&mut State)` nutzt `updater::check_update_with` ueber
  `UreqTransport`; `update_check_with_transport(&mut State, &mut dyn Transport)`
  ist die testbare Variante mit injizierbarem Transport. Der Handler setzt
  `Stage::Running`, danach `Stage::Success` fuer `UpdateAvailable`/`UpToDate`/
  `DevBuild` oder `Stage::Error`. Fehlertexte landen lesbar in `UpdateUi.error`
  (kein Panic); `notes_url` wird als
  `<DEFAULT_GITHUB_BASE>/<DEFAULT_REPO>/releases/tag/<tag>` gebaut.
- `launcher/src/screens.rs` — `update(stage, compact, state)` mit
  `update_feedback`: Statuszeile `update-status-line` (Ergebnis, Fehler oder
  Fallback) und Release-Notes-URL `update-notes-link`; der primaere Knopf
  `action-button` bindet ueber `action_button_with` an
  `crate::app::update_check_action` statt an `primary_action`.
  `rollback-button` bleibt unveraendert an `primary_action`.

Neu:

- `launcher/tests/update_button.rs` — Fixture-Transport ohne Netz:
  `newer_launcher_and_engine_show_available_versions_and_notes_url`,
  `offline_check_reports_error_without_panic`,
  `http_error_check_reports_status_without_panic`, `current_version_is_up_to_date`.

Nicht geaendert: `launcher/src/services/` (Dienst bleibt wie er ist),
`rollback-button`-Verhalten, Assets, Skripte, kein neues `getenv`, kein neues
`-D`.

## Was der Builder ausfuehren soll

```sh
./launcher/cargo.sh check
./launcher/cargo.sh test --test update_button
./launcher/cargo.sh test --test report_buttons
./launcher/cargo.sh test --test update_check
./launcher/cargo.sh test --test update_rollback
```

Erwartung: `check` rc=0; `update_button` 4/4 gruen; die bestehenden Update-,
Rollback- und Report-Knopf-Tests bleiben gruen (Update-Screen-Keys
`action-button` und `rollback-button` weiter vorhanden).

## Offene Punkte

- Echte GitHub-Antworten und der Netzwerkpfad des `UreqTransport` wurden nicht
  ausgefuehrt (kein Build/Test in der Coder-Rolle).
- Der Rollback-Knopf startet weiterhin nicht die Rollback-Dienstschicht; das
  war ausdruecklich nicht Teil dieses Auftrags.
