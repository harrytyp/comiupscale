# Packs-Reparaturknopf — Bericht

Lane `packs-repair-knopf` von `main` (`4c31b8de`, Merge `components-repair`).
Nur Quelltext, Test und Doku geaendert; kein Build, kein `cargo check`/`cargo test`,
keine Emulation, keine Messung (Builder-Lauf im Folgelauf).

## Ausgangslage

- `launcher/src/services/components.rs:460-501`: `RepairReport { repaired, skipped,
  bytes_on_disk }` und `repair_all(cache_dir, specs, fetch)` pruefen alle sechs
  Features aus `Feature::ALL`; heile Komponenten werden nicht geladen.
- `launcher/src/screens.rs:1159` (`fn packs`, jetzt `:1175`): Aktionsreihe trug nur
  den primaeren `action-button`; kein Element `repair-button`, kein Aufruf von
  `repair_all`. Muster fuer Nebenknopf: `report_button` (`:1276`), Einbindung auf
  der Logs-Seite.
- `launcher/src/app.rs:1669-1676` (`PacksUi`, jetzt `:1858-1867`): nur Anzeigefelder,
  kein Status fuer eine Reparatur; Handler-Muster `report_save_action`/
  `issue_open_action` legen Meldung/Fehler im State ab.
- Engine-Spec-Muster: `launcher/src/services/install.rs:544-553`; Manifest-/Spec-
  Aufbereitung: `load_pipeline_components_file`/`feature_specs`
  (`components.rs:753`, `:762`).

## Aenderungen

- `launcher/src/screens.rs:1197-1217`: `PacksUi`-Status (`repair_error` vor
  `repair_message`) wird als Text mit Key `repair-status` in der Zustandskarte
  gerendert.
- `launcher/src/screens.rs:1232-1235`: Nebenknopf `report_button("Reparieren",
  "repair-button", compact)` mit `.on_press(crate::app::repair_action)` neben dem
  `action-button`.
- `launcher/src/app.rs:1862-1867` (`PacksUi`): neue Felder `repair_message:
  Option<String>`, `repair_error: Option<String>`, `repair_report:
  Option<RepairReport>`; alle Konstruktoren (`packs_ui_from_doc`, `demo`) setzen
  sie leer.
- `launcher/src/app.rs:1071-1255`: Reparaturpfad.
  - `repair_action_with(state, cache_dir, specs, fetch)` ist der oeffentliche,
    UI-freie Kern: ruft `components::repair_all` auf, legt `RepairReport` und
    Status (`"Reparatur abgeschlossen: N repariert (...), M uebersprungen (...),
    B Bytes im Cache."`) bzw. Fehler (`repair_error` + `"Reparatur
    fehlgeschlagen: ..."`) in `PacksUi` ab; kein Panic.
  - `repair_action_with_spec_result(...)` nimmt ein `Result<Vec<ComponentSpec>,
    String>` entgegen und legt Spec-/Manifest-Fehler im selben Statusfeld ab,
    ohne `fetch` zu rufen (testbarer Manifest-Fehlerpfad).
  - `repair_specs_from_manifest(manifest_path, platform, engine_spec)` laedt
    `pipeline_components.json` ueber `load_pipeline_components_file`, ruft
    `feature_specs` fuer jede `Feature` aus `Feature::ALL` mit der Engine-Spec als
    Basis und dedupliziert nach Komponente/Key. Unvollstaendige Pflichteintraege
    liefern den vorhandenen `feature_specs`-Fehler (`unvollstaendig ... refusing
    to install`).
  - `production_engine_spec` baut die Engine-Spec aus dem Engine-Katalog des
    States (`installed_version`/`selected_version`/neueste auswaehlbare Version,
    Plattform-Asset) mit `url`, `size`, `sha256`, Dateiname aus URL wie
    `install.rs:544-553`.
  - `repair_action` ist der UI-Handler: nimmt `state.engine.cache_dir`,
    `production_repair_specs(state)` (Engine-Spec + Manifest-Helfer ueber
    `music::repo_root().join("setup_wizard/pipeline_components.json")`) und
    `download::download_to` mit `DownloadOptions::default()` als Fetch-Adapter.
    Spec-Fehler landen direkt in `PacksUi`, ohne Fetch.
- `launcher/tests/repair_button.rs` (neu): Fixture-Specs ueber
  `parse_pipeline_components`/`complete_specs("linux")` fuer alle sechs
  Komponenten, Payload-Map, Fetch-Zaehler, Rune-Baumpruefung. Tests:
  - `packs_tree_has_focusable_wired_repair_button`: `repair-button` ist
    fokussierbar, Rolle `button`, nicht disabled, Text `"Reparieren"`; ein
    `rt.click("repair-button")` ruft `app::repair_action` auf und schreibt Status
    plus Fehler (Produktionsmanifest ist unvollstaendig) in `PacksUi`, sichtbar
    unter `repair-status`.
  - `corrupt_file_is_repaired_once_and_status_reports_bytes`: sechs gesunde
    Cache-Dateien, eine (ffmpeg) bytegleich korrumpiert -> 1 Fetch-Aufruf,
    `repaired == [Ffmpeg]`, `skipped == 5`, `bytes_on_disk == 95`, Status nennt
    `"1 repariert"`, `ffmpeg` und die Bytes; zweiter Lauf: 0 Fetch-Aufrufe,
    `repaired` leer, `skipped == 6`, Status `"0 repariert"`.
  - `missing_specs_or_incomplete_manifest_report_error_without_fetch`: leere
    Spec-Liste -> Fehler `engine`, 0 Fetch; echtes
    `setup_wizard/pipeline_components.json` -> `repair_specs_from_manifest`
    liefert `unvollstaendig`/`pipeline-python`, Status im `PacksUi` und
    `repair-status` sichtbar, 0 Fetch; fehlender Manifest-Pfad -> Fehler mit
    `pipeline_components.json`.

Kein neues `getenv`, kein neues `-D`, kein neues Cargo-Paket,
`services/components.rs`/`theme.rs`/`state.rs`/andere Screens/Snapshots/
`scummvm/`/`third_party/`/`psp/`/Assets/`docs/LAUNCHER.md` unveraendert.
Fremde Arbeitsbaum-Aenderungen (`opencode.json`, `run/`) stehen gelassen.

## Builder-Pruefung

Vorgesehen im Folgelauf:

- `./launcher/cargo.sh check`
- `./launcher/cargo.sh test --test repair_button`
- `./launcher/cargo.sh test --test component_repair`
- `./launcher/cargo.sh test --test logs_vorschau_ui`

## Offene Punkte

- Produktionsmanifest `setup_wizard/pipeline_components.json` fuehrt alle
  Pflichteintraege als `unvollstaendig`; der Knopf zeigt dort bewusst die
  `feature_specs`-Fehlermeldung und laedt nichts. Sobald das Manifest vollstaendig
  ist, fehlen weiterhin Quellen fuer `hd-express`- und `videos`-Specs ausserhalb
  des Manifests; `repair_all` meldet das dann als `no spec for component ...`.
- Sichtpruefung des Knopfs in Demo-/Produktions-State-Bindung und Snapshot der
  Packs-Seite mit sichtbarer Statuszeile stehen aus (Builder/Folgelauf).
