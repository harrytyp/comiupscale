# Einstellungen: Werte aus dem State-Dokument

Stand: 17.12.2026, Branch `settings-state`, Basis `ab1172d7`.

## Aenderungen

- `launcher/src/app.rs:1549` `SettingsUi` mit acht String-Feldern:
  `channel`, `install_dir`, `game_dir`, `hd_path`, `hd_base`,
  `package_cache`, `last_check`, `official_build`.
- `launcher/src/app.rs:1567` `settings_ui_from_doc(Option<&StateDoc>)`:
  leere/Leerzeichen-Felder bzw. `None` -> `"unbekannt"`; `official_build`
  wird als `"ja"` / `"nein"` ausgegeben; fehlendes/ungueltiges Dokument
  (`None`) -> `"nicht installiert"` fuer alle acht Werte.
- `launcher/src/app.rs:1596` `settings_ui_from_path`: liest
  `comi-hd-state.json` ueber `services::state::read_state`; fehlende Datei und
  ungueltiges JSON ergeben `None` -> `"nicht installiert"`, kein Panic.
- `launcher/src/app.rs:1601` `SettingsUi::production()` liest
  `install_dir/comi-hd-state.json` (Ordner der laufenden exe) einmal beim
  Start wie `HomeUi::production()`; `SettingsUi::demo()` bleibt ohne
  Dateisystem.
- `launcher/src/app.rs:1783` `State.settings: SettingsUi`, verdrahtet in
  `Default` (`:1803`) und `demo` (`:1826`).
- `launcher/src/screens.rs:292` `screen_for` fuehrt `Page::Settings` auf die
  neue Funktion `settings()` (`launcher/src/screens.rs:960`) statt in den
  Fallthrough.
- `settings()` zeigt die acht Werte in `state-card` mit den Keys
  `settings-channel`, `settings-install-dir`, `settings-game-dir`,
  `settings-hd-path`, `settings-hd-base`, `settings-package-cache`,
  `settings-last-check`, `settings-official-build`; `state-message` und
  `state-card` bleiben. Die Spezifikation `SETTINGS` (`screens.rs:131-153`)
  bleibt unveraendert; ihre statischen `details` (`HD-Grafik`, `CD-Musik`)
  werden nicht mehr gerendert.

## Test

`launcher/tests/settings_state.rs` (Fixture-`StateDoc` im tempdir, kein Netz,
keine Engine):

- `full_state_doc_shows_all_eight_settings_values` (`:105`): schreibt volles
  Dokument mit `write_state_atomic`, prueft Lesepfad und alle acht Keys.
- `empty_or_none_fields_fall_back_to_unknown` (`:139`): `None`/leere/Whitespace-
  Felder -> `"unbekannt"`, `official_build=false` -> `"nein"`, kein leerer Wert.
- `missing_file_or_invalid_json_falls_back_to_not_installed` (`:177`): fehlende
  Datei und kaputtes JSON -> `"nicht installiert"` fuer alle acht Keys, kein
  Panic.

## Umfang

Diff: `launcher/src/app.rs`, `launcher/src/screens.rs`,
`launcher/tests/settings_state.rs`, `reports/launcher/settings-state-report.md`.
`launcher/src/services/` unveraendert; kein neues `getenv`, kein neues `-D`.

## Hinweis fuer den Builder

- `cargo check` im Launcher.
- `cargo test --test settings_state`.
- Optional Regression: `cargo test --test home_status`, `cargo test --test smoke`.
- Der Settings-Snapshot `launcher/tests/snapshots/settings-640x400.png` kann
  sich durch die neuen Werte und den Wegfall der statischen Detailzeilen
  aendern; Baseline wurde absichtlich nicht angefasst (Diff-Umfang).
