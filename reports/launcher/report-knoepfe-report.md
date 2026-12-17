# Report-Knoepfe: Report bauen und Issue-URL oeffnen

## Verdrahtung

- `launcher/src/app.rs:883`: `ReportUi` haelt Redaction, letzten Report,
  Report-Pfad, Issue-URL sowie Status-/Fehlerzeile. Logs werden neben
  `EngineUi::state_path` gesucht (`launcher.log`, `pipeline.log`,
  `hd_state.log`, `engine.log`); das ZIP landet im selben Ordner.
- `launcher/src/app.rs:927`: `report_input_for` baut `ReportInput` aus
  `State` (Logquellen via `services::report::log_sources`, Versionen aus
  `comi-hd-state.json` mit Rueckfall auf `CARGO_PKG_VERSION` bzw.
  `installed_version`), ohne neue Umgebungsvariablen.
- `launcher/src/app.rs:980`: `report_save_action` baut das ZIP ueber
  `services::report::build_report` und schreibt es als
  `comi-hd-report-<Datum>.zip`; Fehler werden in `ReportUi::error`/`message`
  gelegt statt zu paniken.
- `launcher/src/app.rs:1016`: `issue_open_action` erzeugt die vorausgefuellte
  URL ueber `services::report::issue_url` mit `ISSUE_TITLE` und legt sie in
  `ReportUi::issue_url` sowie `message` ab.
- `launcher/src/screens.rs:978,982`: `report-save-button` und
  `issue-open-button` rufen die Handler per `on_press` (Muster `play_action`);
  der leere Handler in `report_button` (`screens.rs:944`) ist entfernt.
- `launcher/src/screens.rs:285,963`: Logs-Seite bekommt `State` und zeigt
  `ReportUi::error`/`message` als Statuszeile (`report-status`).
- `version-switch-button` (`screens.rs:1174`, Aufruf unveraendert) bleibt
  unangetastet.

## Tests

`launcher/tests/report_buttons.rs` (Fixture-Dateien, keine Engine, kein Netz):

1. `report_save_action_writes_one_redacted_zip` (Zeile 105): 1 Handler-Aufruf
   erzeugt genau 1 ZIP `comi-hd-report-<Datum>.zip`, 4 vorhandene Quellen,
   0 Treffer fuer Benutzername/Home-Pfad im entpackten ZIP.
2. `report_save_action_survives_missing_log_sources` (Zeile 142): 0 Logdateien
   -> Report existiert, 0 vorhandene / 4 fehlende Quellen, 1 ZIP, kein Fehler.
3. `issue_open_action_exposes_prefilled_url` (Zeile 162): 1 URL im State mit
   `github.com/harrytyp/comiupscale/issues/new` und kodiertem Titel.

## Diff-Umfang

`launcher/src/app.rs`, `launcher/src/screens.rs`,
`launcher/tests/report_buttons.rs`, `reports/launcher/report-knoepfe-report.md`.
Keine Aenderung in `launcher/src/services/`, `scummvm/`, Assets oder Config.

## Builder-Auftrag

1. `./launcher/cargo.sh check`
2. `./launcher/cargo.sh test --test report_buttons`
3. `./launcher/cargo.sh run -- --selftest`
4. `./launcher/cargo.sh run -- --dump-tree --page logs --state success`
   (muss `report-save-button`, `issue-open-button` enthalten)
5. Falls vorhanden gesamt: `./launcher/cargo.sh test` bzw.
   `./launcher/cargo.sh test --bin comi-hd-launcher`; Snapshots pruefen
   (Statuszeile erscheint nur, wenn `ReportUi::message`/`error` gesetzt ist,
   der Logs-Snapshot im Leerlauf bleibt unveraendert).
