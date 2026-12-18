# COMI Launcher: HD-Versionsseite an echten Katalog und State

Branch `versions-hd`, Basis `origin/main` `08867b8d`. Rolle coder: kein Build,
kein `cargo check`/`cargo test`/`cargo run`, keine Emulation, keine Messung.
Builder prueft die unten genannten Kommandos.

## Aenderungen

- `launcher/src/app.rs:547-628`: neues `HdVersionsUi` mit `catalog`,
  `catalog_error`, `install_dir`, `state_path`, `installed_version`.
  `HdVersionsUi::load` (`:556`) probiert Kandidaten in dieser Reihenfolge:
  `catalog::cache_file(cache_dir)`, `install_dir/hd_versions.json`,
  `cwd/hd_versions.json`, laedt den ersten existierenden per
  `catalog::load_catalog_file`; Lesefehler landen in `catalog_error` bei leerem
  Katalog. `installed_version` kommt aus
  `catalog::read_installed_version(&install_dir, &state_path)` (StateDoc
  `hd_version`, sonst `hd.json`), ohne Demo-Fallback.
  `HdVersionsUi::production` (`:605`) nutzt wie `EngineUi` Installationsordner,
  `components::default_cache_dir()` und CWD; `demo` (`:616`) setzt
  `demo_catalog()` und `installed_version = Some("1.0.11")`.
- `launcher/src/app.rs:3248,3287,3315`: `State` um `hd_versions` erweitert,
  `State::production` und `State::demo` entsprechend befuellt.
- `launcher/src/screens.rs:312,2023`: `versions` nimmt `&State`; Aufruf nutzt
  `state.hd_versions`.
- `launcher/src/screens.rs:1661-1755`: `versions_window` liest
  `state.hd_versions.catalog` und
  `version_rows(&catalog, installed, installed)`. Bei
  `catalog_error` erscheint der Fehlertext mit Key `version-catalog-error`
  (`:1747`) und 0 Zeilen. Der Knopf `Version wechseln` bleibt unverdrahtet.
- `launcher/tests/versions_hd.rs:89-204`: neue Tests fuer Repo-Katalog
  (9 Zeilen, 3 auswaehlbar `1.0.8`/`1.0.9`/`1.0.10`, 6 unvollstaendig),
  StateDoc-Markierung `1.0.10`, fehlende und kaputte `hd_versions.json`
  (0 Zeilen + sichtbarer Fehlertext) und unveraenderten Demo-Zustand.

## Unberuehrt

`version-switch-button`-Aktion, Engine-Tab, `launcher/src/services/catalog.rs`,
Snapshots, `scummvm/`, `hd/`, Produktionspack, Sicht-HTML. Kein neues
`getenv`/`-D`, keine neue Abhaengigkeit. `--headless`/`--dump-tree` nutzen
weiterhin `State::demo` (`launcher/src/main.rs:240,274`), daher bleibt der
Versions-Snapshot auf dem Demo-Katalog.

## Builder-Kommandos

```
./launcher/cargo.sh check
./launcher/cargo.sh test --test versions_hd
./launcher/cargo.sh test --test snapshots
./launcher/cargo.sh test
```
