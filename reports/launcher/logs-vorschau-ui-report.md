# Logs-Seite: Vorschau aus `preview_logs`

Stand: 17.12.2026, Branch `logs-vorschau-ui`, Basis `origin/main` = `dbbd3919`.

## Ziel

Die Logs-Seite rendert je der vier Logquellen den Vorschau-Eintrag aus
`services::logpreview::preview_logs` (Name, Zustand, Kuerzungsmarke, redigierter
und auf `MAX_LOG_BYTES` = 64 KiB gedeckelter Inhalt) statt der statischen
`spec.logs`-Demozeilen. Der Vorschau-Stand wird einmal beim Aufbau des
Produktions-States berechnet und im State gehalten; `screens.rs` liest nur
`state.report.logs` ohne Dateizugriff.

## Geaenderte Dateien und Zeilen

- `launcher/src/app.rs:890` `ReportUi.logs: Vec<services::logpreview::LogView>`.
- `launcher/src/app.rs:894` `ReportUi::production()` setzt `logs: Vec::new()`;
  `ReportUi::demo()` (`:916`) setzt danach die deterministischen vier
  Demo-Eintraege aus `demo_log_views()` (`:923`, alle `LogState::Missing`, keine
  `$HOME`- oder Nutzerdateien).
- `launcher/src/app.rs:997` `preview_logs_for(state)` baut die Quellen ueber
  `report_input_for(state)` und ruft
  `preview_logs(&input.sources, &input.redaction, report::MAX_LOG_BYTES)` auf.
- `launcher/src/app.rs:1009` `pub fn refresh_log_preview(state: &mut State)`
  schreibt das Ergebnis nach `state.report.logs`; wird im Produktionsaufbau
  (`State::production()` `app.rs:1841`, aufgerufen aus `Default::default`
  `app.rs:1835`) einmal aufgerufen und steht Fixtures/Tests zur Verfuegung.
- `launcher/src/screens.rs:659` `log_state_label`:
  `Present` -> `"vorhanden"`, `Missing` -> `"fehlend"`,
  `Skipped` -> `"uebersprungen"`.
- `launcher/src/screens.rs:668` `log_preview_window(entries, compact)` rendert
  die Eintraege im vorhandenen Scrollbereich `log-scroll`/`log-card`:
  - Container `log-entry-0` .. `log-entry-3`
  - Name `log-entry-name-0` .. `log-entry-name-3`
  - Zustand `log-entry-state` (je Eintrag, Text `vorhanden`/`fehlend`/`uebersprungen`)
  - Kuerzungsmarke `log-entry-truncated` nur bei `truncated` (Text
    `gekuerzt: <original_len> Bytes Original, Anzeige auf 65536 Bytes begrenzt`)
  - Inhalt `log-entry-content-0` .. `log-entry-content-3` nur bei `Present`
  - leerer Zustand: `log-entry-empty`
- `launcher/src/screens.rs:1225` (compact) und `:1291` (breit) rufen
  `log_preview_window(&state.report.logs, compact)` statt `log_window(spec,
  compact)` auf. Die Spezifikation `LOGS` (`screens.rs:227`) bleibt unveraendert;
  ihre statischen `logs`-Zeilen werden auf der Logs-Seite nicht mehr gerendert.
  `log_window` bleibt fuer die uebrigen Seiten bestehen.

Kein Dateizugriff und kein neues `getenv`/`-D` im Renderpfad; keine Aenderung an
`launcher/src/services/`.

## Tests (`launcher/tests/logs_vorschau_ui.rs`, neu)

Fixture-Logs im tempdir, kein Netz, keine Engine; Elementbaum ueber
`rune::Runtime`/`rt.elements()`, keine Pixelpruefung.

- `all_four_sources_present_are_redacted_and_visible` (`:115`): alle vier
  Quellen vorhanden -> `LogState::Present`, `alice`/`/home/alice` redigiert
  (`<USER>`/`<HOME>`), Inhalt sichtbar; Logdateien werden vor dem Rendern
  geloescht, die Inhalte kommen weiter aus `state.report.logs`; Keys
  `log-entry-0`..`-3`, `log-entry-name-*`, `log-entry-state` (4x `vorhanden`),
  `log-entry-content-*`; keine `log-line-*`-Keys.
- `missing_and_binary_sources_show_their_states` (`:187`): eine Quelle fehlt
  (`Missing`), eine ist binaer mit NUL-Byte (`Skipped`) -> Zustandstexte
  `fehlend`/`uebersprungen`/`vorhanden`, keine Inhaltsknoten fuer die leeren
  Zustaende.
- `oversized_source_is_capped_with_truncated_marker` (`:241`): Quelle groesser
  als 64 KiB -> `truncated = true`, `original_len = raw.len()`,
  `content.len() <= MAX_LOG_BYTES`, Inhalt beginnt mit `[... gekuerzt`,
  Element `log-entry-truncated` enthaelt `gekuerzt` und die Originalgroesse.

## Hinweis fuer den Builder

Im Verzeichnis `launcher/`:

```
cargo check
cargo test --test logs_vorschau_ui
```

- Erwartung: `cargo check` rc=0, `logs_vorschau_ui` 3/3 gruen.
- Betroffene bestehende Pruefungen (Baselines absichtlich nicht angefasst):
  - Snapshot `launcher/tests/snapshots/logs-640x400.png`: Demo-Logs zeigen jetzt
    vier Eintraege aus `state.report.logs` (Name/Zustand `fehlend`) statt zehn
    statischer `spec.logs`-Zeilen.
  - `launcher/tests/smoke.rs` `logs_page_headless_png_and_tree_nodes` erwartet
    noch den entfernten Key `log-line-0` auf der Logs-Seite; auf
    `log-entry-0`/`log-entry-state` umstellen oder als erwartete
    Sicht-Aenderung behandeln.
  - `launcher/src/main.rs`-interne Layoutpruefung (`check_page`, `:475`) nutzt
    `State::demo`: Eintraege liegen im `log-scroll`-Bereich und sind dort von
    der Text-Cut-Pruefung ausgenommen; bei Bedarf mitpruefen.

Kein Build und kein Testlauf in diesem Coder-Lauf ausgefuehrt.
