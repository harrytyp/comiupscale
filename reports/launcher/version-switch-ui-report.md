# Bericht: Version wechseln fuehrt echten HD-Versionswechsel aus

Branch `version-switch-ui`, Basis `bd90e393`. Rolle coder: kein Build, kein
`cargo`, keine Emulation, keine Messung.

## Aenderungen (Datei:Zeile)

- `launcher/src/app.rs:547-557`: `HdVersionsUi` erweitert um
  `selected_version: Option<String>`, `report: Option<catalog::SwitchReport>`,
  `error: Option<String>`, `confirmed: bool` sowie `cache_dir: PathBuf`
  (wird fuer `catalog::SwitchRequest.cache_dir` gebraucht).
- `launcher/src/app.rs:561-614`: `HdVersionsUi::load` initialisiert
  `cache_dir`, `selected_version` (Startwert = `installed_version`), `report`,
  `error`, `confirmed`.
- `launcher/src/app.rs:617-633`: neue Methode `HdVersionsUi::select(version)`;
  setzt `selected_version` nur bei auswaehlbarem Katalog-Eintrag und setzt bei
  echtem Zielwechsel `confirmed`, `report` und `error` zurueck.
- `launcher/src/app.rs:645-659`: `HdVersionsUi::demo` initialisiert dieselben
  Felder (`selected_version = Some("1.0.11")`, `report/error = None`,
  `confirmed = false`, `cache_dir = "cache"`).
- `launcher/src/app.rs:1013-1088`: neue Funktion `hd_switch_action(&mut State)`.
  - (a) kein Ziel gewaehlt -> `error`, `stage = Error`, kein Dienstaufruf.
  - (b) Ziel == `installed_version` -> `error`, `stage = Error`, kein Aufruf.
  - (c) Ziel nicht auswaehlbar -> `error`, `stage = Error`, kein Aufruf.
  - (d) Ziel != installiert und `!confirmed` -> setzt nur `confirmed = true`,
    leert `error`/`report`, `stage = Empty`, kein Aufruf.
  - Nur bestaetigt: `SwitchRequest { target_dir, cache_dir, state_path,
    target_version, confirmed: true }` an `catalog::switch_version`; Erfolg
    legt `report` ab und aktualisiert `installed_version`/`selected_version`
    auf `report.version`, Fehler legt `error` ab. Jeweils `confirmed = false`
    und `stage` Success/Error.
- `launcher/src/screens.rs:1661-1730`: `versions_window` ruft
  `version_rows(&ui.catalog, installed, ui.selected_version.as_deref())`;
  Zeilen mit `row.selectable` erhalten
  `.on_press(move |s: &mut State| s.hd_versions.select(&version))` nach dem
  Muster der Engine-Zeile. Nicht auswaehlbare Zeilen erhalten keinen Handler.
- `launcher/src/screens.rs:2031-2101`: neues `versions_feedback`:
  Ergebnisblock mit Key `version-switch-report` (Karte
  `version-report-card`, Zusatzzeilen `version-report-packages`,
  `version-report-details`) und Fehlerblock mit Key `version-switch-error`
  (Karte `version-error-card`).
- `launcher/src/screens.rs:2103-2200`: `versions`:
  `state-message` nennt bei `confirmed` im Klartext das erneute Druecken zur
  Bestaetigung; `version-switch-button` traegt
  `.on_press(crate::app::hd_switch_action)`; Feedback wird in kompakter und
  normaler Ansicht zwischen Liste und Aktionen eingeblendet.

## Neue Keys

- `version-switch-report`
- `version-switch-error`

Zusatzlich (nicht gefordert, nur Zusatzdetails):
`version-report-card`, `version-report-packages`, `version-report-details`,
`version-error-card`.

`state-message` bleibt der bestehende Key und enthaelt bei
Bestaetigungsbedarf: `Wechsel auf Version <ziel> bestätigen: noch einmal
„Version wechseln“ drücken. ...`.

## Tests

`launcher/tests/versions_hd.rs`:

- Bestehender Test `demo_state_keeps_demo_catalog_unchanged` (Z. 200) um
  Assertions fuer die initialisierten neuen Felder erweitert.
- `selectable_row_is_clickable_incomplete_row_is_not` (Z. 220): klickt per
  Rune-Runtime auf eine auswaehlbare Zeile (`selected_version` wechselt) und
  danach auf eine unvollstaendige Zeile (Auswahl bleibt, `version-selected`
  bleibt einmal sichtbar). Kein Netz, kein Dienstaufruf.
- `version_rows_marks_selected_version_as_selected` (Z. 254): setzt
  `selected_version = Some("1.0.9")`, prueft `row.selected` in `version_rows`
  und `version-selected` im gerenderten Screen. Kein Netz.
- `hd_switch_action_without_target_or_confirmation_sets_error_and_never_loads`
  (Z. 278): ohne Ziel -> `error`, `stage != Success`; mit Ziel ohne
  Bestaetigung -> erster Druck setzt nur `confirmed`, kein `report`, kein
  `error`, `stage != Success`, `state-message` nennt `bestätigen`; Ziel ==
  installiert -> `error`, `stage != Success`. Kein Netz.
- `switch_report_and_error_are_visible_on_versions_screen` (Z. 313):
  synthetischer `SwitchReport` erzeugt sichtbaren
  `version-switch-report`-Text; gesetztes `error` erzeugt sichtbaren
  `version-switch-error`-Text. Kein Netz.

Die bestehenden Faelle `version_catalog.rs` bleiben unveraendert. Kein neues
`getenv`/`-D`, keine neue Abhaengigkeit, `launcher/src/services/catalog.rs`
unveraendert.

## Builder-Kommandos (Vorschlag)

```bash
# im Lane-Worktree, ueber den vorhandenen Wrapper:
cd launcher
./cargo.sh test --test versions_hd
./cargo.sh test --test version_catalog
./cargo.sh test --test smoke
./cargo.sh test --test snapshots
```

Zu pruefen:

- `versions_hd` (inkl. neuer Klick-/Bestätigungs-/Feedback-Faelle) gruen.
- `version_catalog` unveraendert gruen (Dienstebene Wechsel/Upgrade/Downgrade).
- `smoke`: Keys `version-switch-button`, `state-message`, `version-selected`,
  `version-unavailable` im `versions`-Dump weiter vorhanden.
- `snapshots`: im Demo-Zustand sind `report`/`error` leer und `confirmed`
  false, `state-message` und Listeninhalt bleiben wie bisher; eine unerwartete
  Bildaenderung bitte im Folgebericht nennen statt Baseline umzuschreiben.
- Ein echter Wechsel mit Download/Netz ist absichtlich nicht in Tests
  enthalten; der bestaetigte Pfad ist durch `version_catalog.rs` auf
  Dienstebene abgedeckt.

## Hinweise

- Fremde Arbeitsbaum-Aenderungen (`opencode.json`, `run/`,
  `scripts/setup_build_env.sh`) wurden nicht angefasst und nicht committet.
- Keine Aenderung an `launcher/src/services/catalog.rs`,
  `engine_versions.rs`, `cargo.sh`, `Cargo.toml`, `Cargo.lock`, `scripts/`,
  `scummvm/`, `hd/`, Sicht-HTML oder Snapshot-Baselines.
