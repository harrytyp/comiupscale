# Hilfe/Info-Karte auf der Extras-Seite

## Ausgangslage

- `docs/LAUNCHER_PLAN.md:81` verlangt Kurztexte zu Express/Full/BYOD, Saves-/Logs-Ort und rechtlichen Hinweisen (GPL v3 Code, Spieldaten und HD-Assets nicht lizenziert).
- `reports/launcher/summary.md:107` fuehrt Hilfe/Info als `nicht gemessen`.
- `launcher/src/screens.rs` hatte keine Hilfe-Texte; `launcher/src/screens.rs:2593` baute die Extras-Seite mit `extras_window` und `extras_music_card`, ohne Hilfe-Karte.
- Testmuster fuer UI-Elemente: `launcher/tests/logs_vorschau_ui.rs:85-111` (`rune::Runtime`, `ElementInfo.key`/`.text`).

## Aenderung

- `launcher/src/screens.rs:2563`: neue Funktion `help_info_card(compact: bool) -> El`. Sie baut eine Karte `help-info` mit vier `col()`-Abschnitten; Texte sind mehrzeilig mit `text(...).wrap()`, Farben/Fonts aus `theme::palette()` bzw. `theme::body_style(...)`, Karte ueber `theme::apply_card(...)`.
  - `help-modes` (`screens.rs:2596`): Express/Full/BYOD.
  - `help-paths` (`screens.rs:2601`): Saves- und Logs-Speicherorte.
  - `help-legal` (`screens.rs:2606`): GPL v3, Spieldaten und HD-Assets nicht lizenziert.
  - `help-contact` (`screens.rs:2611`): Kontakt/Issue-Weg.
- `launcher/src/screens.rs:2706`: `help_info_card(compact)` in den kompakten Extras-Pfad eingehaengt.
- `launcher/src/screens.rs:2766`: `help_info_card(compact)` in den Desktop-Extras-Pfad eingehaengt.
- Keine neue Seite, kein neuer Navigationsknopf, `launcher/src/app.rs` unveraendert.

## Keys

- Pflicht-Keys: `help-info`, `help-modes`, `help-paths`, `help-legal`.
- Zusatz: `help-contact` sowie je Abschnitt `-title` und `-body` fuer die Textknoten.

## Tests

Neue Datei `launcher/tests/hilfe_info.rs` (rendert `app::State::demo(app::Page::Extras, app::Stage::Success)` ueber `rune::Runtime`):

- `all_help_keys_present`: alle vier Pflicht-Keys vorhanden.
- `help_texts_explain_modes_paths_and_legal`: zusammengesetzter Karten-Text enthaelt `Express`, `Full`, `BYOD`, `Saves`, `Logs`, `GPL v3`, `nicht lizenziert`.
- `card_renders_in_compact_and_desktop`: alle vier Keys bei 390x844 und 640x400 vorhanden.

## Offene Punkte / Builder-Pruefung

- Build und Tests stehen aus (Rolle coder: kein Build/Testlauf). Der Builder muss `cargo test` fuer den Launcher inkl. `hilfe_info` laufen lassen.
- Hinweis: `app::view` setzt `compact = win_w < 700.0`, damit rendert auch der geforderte 640x400-Fall im kompakten Pfad; beide Groessen werden wie gefordert geprueft.
- Keine i18n-Verdrahtung; Kontakt-/Issue-Text ist ein statischer Kurztext mit Verweis auf die Logs-Seite.
- `reports/launcher/summary.md:107` und `docs/LAUNCHER_PLAN.md:81` wurden in diesem Lauf nicht geaendert.
