# HD-Pakete: Werte aus dem State-Dokument

Stand: 17.12.2026, Branch `packs-state`, Basis `origin/main` (`1fc163fa`).

## Aenderungen

- `launcher/src/app.rs:1627` `PacksUi` mit sechs String-Feldern:
  `hd_version`, `hd_base`, `patches`, `components`, `hd_path`,
  `package_cache`.
- `launcher/src/app.rs:1649` `packs_ui_from_doc(Option<&StateDoc>)`:
  leere/Leerzeichen-Felder bzw. `None` -> `"unbekannt"`; `patches` und
  `components` werden als `Anzahl (Name, Name, ...)` ausgegeben, leere Listen
  oder Listen nur aus leeren/Leerzeichen-Eintraegen -> `"unbekannt"`;
  fehlendes/ungueltiges Dokument (`None`) -> `"nicht installiert"` fuer alle
  sechs Werte.
- `launcher/src/app.rs:1670` `packs_ui_from_path`: liest
  `comi-hd-state.json` ueber `services::state::read_state`; fehlende Datei und
  ungueltiges JSON ergeben `None` -> `"nicht installiert"`, kein Panic.
- `launcher/src/app.rs:1676` `PacksUi::production()` liest
  `install_dir/comi-hd-state.json` (Ordner der laufenden exe) einmal beim
  Start wie `HomeUi::production()`; `PacksUi::demo()` (`launcher/src/app.rs:1685`)
  bleibt ohne Dateisystem.
- `launcher/src/app.rs:1856` `State.packs: PacksUi`, verdrahtet in
  `Default` (`:1877`) und `demo` (`:1901`).
- `launcher/src/screens.rs:291` `screen_for` fuehrt `Page::Packs` auf die
  neue Funktion `packs()` (`launcher/src/screens.rs:1064`) statt in den
  Fallthrough.
- `packs()` zeigt die sechs Werte in `state-card` mit den Keys
  `packs-hd-version`, `packs-hd-base`, `packs-patches`, `packs-components`,
  `packs-hd-path`, `packs-package-cache`; `state-message` und `state-card`
  bleiben. Die Spezifikation `PACKS` (`screens.rs:59-81`) bleibt unveraendert;
  ihre statischen `details` (`screens.rs:80`, `Basis`/`Patches`) werden nicht
  mehr als Werte genutzt.

## Test

`launcher/tests/packs_state.rs` (Fixture-`StateDoc` im tempdir, kein Netz,
keine Engine):

- `full_state_doc_shows_all_six_packs_values` (`:108`): schreibt volles
  Dokument mit `write_state_atomic`, prueft Lesepfad und alle sechs Keys.
- `empty_or_none_fields_fall_back_to_unknown` (`:138`): leere/Whitespace-
  Felder und `None`-Felder, leere `patches`, `components` nur aus leeren
  Eintraegen -> `"unbekannt"`, kein leerer Wert.
- `missing_file_or_invalid_json_falls_back_to_not_installed` (`:160`): fehlende
  Datei und kaputtes JSON -> `"nicht installiert"` fuer alle sechs Keys, kein
  Panic.

## Umfang

Diff: `launcher/src/app.rs`, `launcher/src/screens.rs`,
`launcher/tests/packs_state.rs`, `reports/launcher/packs-state-report.md`.
`launcher/src/services/` unveraendert; kein neues `getenv`, kein neues `-D`.

## Hinweis fuer den Builder

- `cargo check` im Launcher.
- `cargo test --test packs_state`.
- Optional Regression: `cargo test --test home_status`, `cargo test --test settings_state`,
  `cargo test --test smoke`.
- Ein Packs-Snapshot (falls vorhanden) kann sich durch die neuen Werte und den
  Wegfall der statischen Detailzeilen aendern; Baseline wurde absichtlich nicht
  angefasst (Diff-Umfang).
