# Komponenten-Reparaturfluss (`repair_all`) — Bericht

Lane `components-repair` von `main` (`e027e4cf`). Nur Quelltext, Test und Doku
geaendert; kein Build, kein `cargo check`/`cargo test`, keine Emulation, keine
Messung (Builder-Lauf im Folgelauf).

## Ausgangslage

- `launcher/src/services/components.rs:1-2`: Modulkopf nennt Reparatur, eine
  eigene Reparaturfunktion ueber alle Features fehlte.
- `launcher/src/services/components.rs:287-292` (`Status`): `Present`, `Missing`,
  `Corrupt(String)`, `Outdated { have }`.
- `launcher/src/services/components.rs:385-458` (`ensure_feature`): behandelt
  `Missing | Corrupt | Outdated` gleich, laedt genau eine `Feature` (Bedarf
  `Feature::needs`, `:78-91`) und bricht beim ersten Fehler mit `Err` ab; Ziel
  wird erst nach Groessen- und SHA-256-Pruefung per `rename` ersetzt, die
  tmp-Datei `<file>.download` wird vorher entfernt.
- `launcher/src/services/components.rs:57-65` (`Feature::ALL`): alle sechs
  Features; kein Aufrufer startete bisher einen Durchlauf ueber alle Features.
  `reports/launcher/summary.md:206` fuehrte „kein dedizierter Reparaturfluss“ als
  offenen Punkt.
- Bestehende Tests `launcher/tests/pipeline_components.rs` (u. a.
  `wrong_hash_fails_download`, `fixture_download_lands_in_expected_target_dir`,
  `offline_state_reports_missing_components`) bleiben unveraendert.

## Aenderungen

- `launcher/src/services/components.rs:460-501`:
  - `RepairReport { repaired: Vec<Component>, skipped: Vec<Component>,
    bytes_on_disk: u64 }`.
  - `repair_all(cache_dir: &Path, specs: &[ComponentSpec], fetch: &mut dyn
    FnMut(&ComponentSpec, &Path) -> Result<(), String>) -> Result<RepairReport,
    String>` ruft `ensure_feature` fuer jede `Feature` aus `Feature::ALL` auf,
    sammelt und dedupliziert `downloaded`/`skipped` (eine in diesem Lauf
    reparierte Komponente steht danach auf `Present` und landet nicht zusaetzlich
    unter `skipped`), sortiert beide Listen und meldet `bytes_on_disk` ueber
    `usage_bytes`.
  - Kein neuer Schreibpfad: vorhandene tmp+rename-Logik von `ensure_feature`
    bleibt einzige Schreibstelle; keine Datei wird vor erfolgreicher Pruefung
    entfernt. Die oeffentliche Flaeche `status`, `usage_bytes`, `ensure_feature`,
    `status_report` und ihre Semantik sind unveraendert.
- `launcher/tests/component_repair.rs` (neu): Fixture-Muster
  `complete_entry`/`manifest_json` aus `pipeline_components.rs` uebernommen,
  sechs Komponenten-Specs ueber das Manifest (`complete_specs("linux")`), Zaehler
  fuer Fetch-Aufrufe.
  - `corrupt_component_is_repaired_and_second_run_loads_nothing`: alle sechs
    geladen, eine Datei bei gleicher Groesse manipuliert -> nur die korrupte
    Komponente wird ersetzt (`repaired == [Ffmpeg]`, `skipped == 5`,
    Fetch-Aufrufe = 1), fuenf heile Dateien bleiben unberuehrt; zweiter Lauf
    laedt 0 Dateien (`repaired` leer, `skipped == 6`, Aufrufe = 0).
  - `missing_component_is_fetched`: geloeschte `hd-express`-Datei wird mit
    genau einem Fetch-Aufruf wiederhergestellt, Status danach `Present`.
  - `fetch_failure_leaves_corrupt_file_untouched_and_returns_err`: Fetch liefert
    `Err("offline")`; `repair_all` liefert `Err` mit Komponenten-/Feature-Kontext,
    die korrupte Zieldatei bleibt bytegleich auf der Platte (weiter
    `Status::Corrupt`), keine `.download`-Restdatei.

Kein neues `getenv`, kein neues `-D`, kein neues Cargo-Paket, keine Aenderung an
`ensure_feature`/`status`/`status_report`/`usage_bytes`, `screens.rs`, `app.rs`,
`theme.rs`, `state.rs`, `docs/LAUNCHER_PLAN.md`, Snapshots, `scummvm/`,
`third_party/`, `psp/` oder Assets. Fremde Arbeitsbaum-Aenderungen
(`opencode.json`, `run/`, `scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat`,
`reports/konform/issue65b/scummvm_issue65.ini`,
`scripts/patches_manifest.txt`) stehen gelassen.

## Builder-Pruefung (offen, nicht in diesem Lauf ausgefuehrt)

1. `./launcher/cargo.sh check`
2. `./launcher/cargo.sh test --test pipeline_components` (bestehende Faelle
   unveraendert)
3. `./launcher/cargo.sh test --test component_repair` (drei neue Faelle)

## Offene Punkte

- UI-Knopf/Verdrahtung fuer einen „Alles reparieren“-Fluss bleibt ausserhalb
  dieses Auftrags (`screens.rs`/`app.rs` nicht angefasst).
- Ein Aufruf mit einem Spec-Satz, der nicht alle sechs Komponenten aus
  `Feature::ALL` abdeckt, liefert weiterhin `Err("no spec for component ...")`
  aus `ensure_feature`; eine Teilreparatur nur ausgewaehlter Features ist nicht
  Teil dieses Flusses.
- Build-/Testlauf und Sichtpruefung stehen aus (Builder-Lauf); diese Doku
  verspricht keine gruene Kompilierung.
