# State-Felder: Statusmodell-Felder im Launcher-State

Stand 2026-12-17, Branch `state-felder` auf `origin/main` (`3c67473f`).

## Aenderung

`StateDoc` traegt zusaetzlich die sechs optionalen Felder `engine_channel`,
`install_dir`, `game_dir`, `hd_base_version`, `package_cache` und `last_check`
(jeweils `Option<String>`); `SCHEMA` bleibt 1.

- `launcher/src/services/state.rs:11`: `StateDoc` mit 9 + 6 Feldern.
- `launcher/src/services/state.rs:30`: `fresh()` setzt alle sechs auf `None`.
- `launcher/src/services/state.rs:51`: `validate` prueft zusaetzlich
  `engine_channel` (nur `stable`/`beta`); Pflichtfelder unveraendert.
- `launcher/src/services/state.rs:71`: `parse_state` liest fehlende/null-Werte
  als `None`, falsche Typen als Fehler; `install_dir`/`game_dir`/`package_cache`
  normalisieren leere/Whitespace-Strings auf `None`; `engine_channel` akzeptiert
  `stable`/`default` -> `stable` und `beta`/`prerelease`/`pre` -> `beta`
  (wie `updater::Channel::parse`).
- `launcher/src/services/state.rs:368`: `to_json` schreibt alle sechs Felder als
  String oder `null`; `write_state_atomic` (`:408`) nutzt dies unveraendert.

## StateDoc-Literale mitgezogen

`launcher/src/services/install.rs:685`, `:1213`;
`launcher/src/services/engine_versions.rs:924`;
`launcher/src/services/catalog.rs:1301`;
`launcher/src/services/updater.rs:2478`;
`launcher/src/services/state.rs:93` (Parser), `:575` (Test-Helfer);
`launcher/tests/engine_versions.rs:148`;
`launcher/tests/update_rollback.rs:252`;
`launcher/tests/engine_rollback.rs:160`.
`launcher/tests/music.rs:90` nutzt `StateDoc::fresh()`, daher automatisch `None`.
Die Produktions-Literale in `updater.rs`, `catalog.rs` und `engine_versions.rs`
uebernehmen die vorhandenen Werte aus `previous_doc`, statt sie zu verlieren.

## Tests

Neue Datei `launcher/tests/state_fields.rs`:

- `old_state_without_new_fields_parses_as_none` (`:35`): alter State-Text ohne
  die sechs Felder sowie explizite `null`-Werte parsen mit `None`.
- `full_state_roundtrips_all_new_fields` (`:56`): voller State mit allen sechs
  gesetzten Werten wird geschrieben und identisch zurueckgelesen.
- `wrong_types_and_invalid_engine_channel_are_rejected` (`:78`): Zahl/Array/Bool
  an Stringfeldern und ungueltiger `engine_channel` liefern `Err`.
- `empty_paths_normalize_to_none_and_channel_aliases_map_to_canonical` (`:101`):
  leere Pfadfelder -> `None`; `engine_channel` `default` -> `stable`, `beta`
  bleibt `beta`.

Bestehende Tests inhaltlich unveraendert (nur `None`-Felder in den Literalen).

## Diff-Umfang

Nur `launcher/src/services/state.rs`, die oben genannten `StateDoc`-Literaldateien,
`launcher/tests/state_fields.rs` und dieser Bericht. Kein neues `getenv`, kein
neues `-D`, keine Aenderung an `validate`-Pflichtfeldern, kein Schema-Bump.

## Offen fuer den Builder

Kein Build/Test in diesem Coder-Lauf. Bitte ausfuehren:

- `cargo check --manifest-path launcher/Cargo.toml`
- `cargo test --manifest-path launcher/Cargo.toml --test state_fields`
- optional bestehende State-Tests (`state`-Bin-Tests, `videos`, `music`).
