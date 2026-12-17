# Startseite: HD-Paket, Engine und Launcher aus dem State-Dokument

Stand: 17.12.2026, Branch `home-status`, Basis `e065fff9`.

## Aenderungen

- `launcher/src/app.rs:1493` `HomeUi` mit `hd_version`, `engine_version`,
  `launcher_version` (Strings).
- `launcher/src/app.rs:1508` `home_ui_from_doc(Option<&StateDoc>)`:
  leere/Leerzeichen-Felder -> `"unbekannt"`, `None` -> `"nicht installiert"`.
- `launcher/src/app.rs:1523` `home_ui_from_path`: liest
  `comi-hd-state.json` ueber `services::state::read_state`; fehlende Datei und
  ungueltiges JSON ergeben `None` -> `"nicht installiert"`, kein Panic.
- `launcher/src/app.rs:1528` `HomeUi::production()` liest
  `install_dir/comi-hd-state.json` (Ordner der laufenden exe) einmal beim Start,
  wie `UpdateUi::production`; `HomeUi::demo()` bleibt ohne Dateisystem.
- `launcher/src/app.rs:1704` `State.home: HomeUi`, in `Default` und `demo`
  verdrahtet.
- `launcher/src/screens.rs:865` `home()` zeigt die Zeilen mit den neuen Keys
  `home-status-hd`, `home-status-engine`, `home-status-launcher`.
  `home-status-title` und `home-status-message` bleiben unveraendert.
  Entscheidung: der fruehere Reiter-Hinweis (`Reiter: Einstellungen, dann HD`)
  entfaellt und wird durch die dritte Statuszeile `Launcher` ersetzt.

## Test

`launcher/tests/home_status.rs` (Fixture-`StateDoc` im tempdir, kein Netz, keine
Engine):

- `full_state_doc_shows_all_three_versions` (Z. 95): schreibt volles Dokument
  mit `write_state_atomic`, prueft Lesepfad und alle drei Keys.
- `empty_version_fields_fall_back_to_unknown` (Z. 112): leere/Whitespace-Felder
  -> `"unbekannt"`, kein leerer Wert in den Keys.
- `missing_file_or_invalid_json_falls_back_to_not_installed` (Z. 128): fehlende
  Datei und kaputtes JSON -> `"nicht installiert"`, kein Panic.

## Umfang

Diff: `launcher/src/app.rs`, `launcher/src/screens.rs`,
`launcher/tests/home_status.rs`, `reports/launcher/home-status-report.md`.
`launcher/src/services/` unveraendert; kein neues `getenv`, kein neues `-D`.

## Hinweis fuer den Builder

- `cargo check` im Launcher.
- `cargo test --test home_status`.
- Optional Regression: `cargo test --test play_button`, `cargo test --test smoke`.
- Der Home-Snapshot `launcher/tests/snapshots/home-640x400.png` kann sich durch
  die dritte Statuszeile (`Launcher: 0.1.0` statt Reiter-Hinweis) pixelweise
  aendern; Baseline wurde absichtlich nicht angefasst (Diff-Umfang).
