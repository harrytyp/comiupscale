# COMI Launcher Phase 5.5: Engine-Versionswechsel und Rollback-Historie

Stand 2026-12-16, Branch `launcher-55` von lokalem `main` (`ecd6a348`, Merge
Phase 5.4). Auftrag Task 5.5 aus `docs/LAUNCHER_PLAN.md:378-381`. Kein Push,
kein Merge, kein Tag, keine Score-Aenderung (weiter 14 offene Issues / 982
HD-Objekte / 0 fehlende State-Dateien).

## Dateien

- `launcher/src/services/state.rs`
  - `StateDoc.engine_file_hashes: BTreeMap<String, String>` (`:15`), Default
    leer (`:29`). Schema bleibt 1.
  - Parser: fehlendes/`null`-Feld ergibt leere Map, alte State-Dateien ohne
    Feld bleiben lesbar (`str_map` ab `:89`, Aufruf `:78`); Objektwerte werden
    als Strings validiert. Unbekannte Felder bleiben toleriert wie bisher.
  - Serialisierung schreibt `engine_file_hashes` als JSON-Objekt (`:147`).
  - Unit-Test deckt Roundtrip, unbekannte Felder, alten State ohne Feld und
    Map-Parsing ab (`:222-245`).
- `launcher/src/services/engine_versions.rs`
  - `switch_engine_with` schreibt nach erfolgreichem Dateitausch `engine_version`
    und `engine_file_hashes` fuer alle Manifest-Dateien in den State
    (`:920-932`). Die Werte sind die geprueften Manifest-SHA-256 der
    installierten Dateien (Installation/Cache/Download). Fehlerfall schreibt
    weiterhin keinen State und rollt die Dateien zurueck (`:913-916`).
- `launcher/src/app.rs`
  - `EngineUi` (`:159`) traegt echten Katalog, Plattform, Engine-/Cache-/State-
    Pfade, installierte/gewaehlte Version, Report und Fehler.
  - `EngineUi::production` (`:183`) laedt `engine_versions.json` aus Cache,
    Installationsordner oder Arbeitsordner ueber
    `engine_versions::load_catalog_file` (`:204`), liest die installierte
    Version aus dem State und waehlt eine auswaehlbare Version vor.
  - `EngineUi::select` (`:276`) und `EngineUi::switch_selected` (`:288`) rufen
    den echten `engine_versions::switch_engine`; der Screen-Action-Handler
    `engine_switch_action` (`:318`) setzt Erfolg/Fehler am Screen.
- `launcher/src/screens.rs`
  - Engine-Fenster (`engine_window`, `:1007`) nutzt nicht mehr `demo_catalog()`
    sondern den Katalog aus `State.engine` und `release_rows` mit installierter/
    gewaehlter Version. Auswaehlbare Zeilen sind per `on_press` klickbar
    (`:1080`).
  - `engine-switch-button` (`:1208`, Builder `:1272`) haengt an
    `engine_switch_action` und startet damit `switch_engine`.
  - Nach dem Wechsel zeigt `engine_report_card` (`:1136`) die Report-Felder:
    `downloaded_files` (`engine-report-downloaded`, `:1164`),
    `installed_files` (`engine-report-installed`, `:1171`),
    `cached_files` (`engine-report-cached`, `:1178`),
    `download_bytes`/`total_bytes` (`engine-report-bytes`, `:1188`) sowie
    `previous_version`/`version`/`platform` (`:1158`). Katalog-/Wechselfehler
    erscheinen in `state-message` bzw. `engine-error`.
- `launcher/tests/engine_rollback.rs` (neu): vier Fixture-Tests ohne Netz,
  gleicher Katalog `tests/data/engine_versions_fixture.json` und derselbe
  `engine_versions`-Mechanismus.
- `launcher/src/services/install.rs`, `catalog.rs`, `updater.rs` sowie
  `launcher/tests/engine_versions.rs`, `launcher/tests/update_rollback.rs`:
  neue State-Feld in bestehenden Konstruktoren ergaenzt (Installation leer,
  HD-/Launcher-Rollback erhalten vorhandene Hashes).

## Tests (Erfolgskriterium)

`engine_rollback` — 4 passed, 0 failed:

1. `roundtrip_reuses_cache_and_downloads_only_missing_files`
   (`launcher/tests/engine_rollback.rs:260`): v1->v2 laedt nur `comi-hd`
   (18 Bytes), `SDL2.dll`/`start.sh` kommen aus der Installation
   (`download_bytes=18`, `total_bytes=67`); v2->v1 kommt aus dem Cache
   (`cached_files=["comi-hd"]`, `download_bytes=0`, 0 Requests); der erneute
   Wechsel v1->v2 ebenfalls 0 Bytes/0 Requests.
2. `hd_files_stay_byte_identical_and_never_requested` (`:302`): drei Wechsel
   (v1->v2->v1->v2), alle HD-/Save-/INI-/Nutzerdateien vorher/nachher
   SHA-256-gleich, 0 HD-Requests (`assert_no_hd_requests`, `:249`).
3. `locked_file_fails_and_restores_previous_files_byte_identical` (`:340`):
   v2-File in gesperrtem Unterordner (`0555`) schlaegt mit Schreibfehler fehl;
   `comi-hd` wird bytegleich auf v1 zurueckgerollt, gesamter Engine-Tree und
   State bytegleich, `engine_version=v0.0.1`, Hash von v1 erhalten.
4. `state_records_engine_version_and_installed_file_hashes` (`:396`): v1/v2
   schreiben `engine_version` und drei korrekte `engine_file_hashes`
   (Manifest-SHA-256 == `sha256_file` der installierten Dateien); JSON enthaelt
   `"engine_file_hashes"`.

Weitere Laeufe:

| Pruefung | Ergebnis |
| --- | --- |
| `./launcher/cargo.sh check` | rc=0 |
| `./launcher/cargo.sh test --bin comi-hd-launcher` | 91 passed, 0 failed |
| `./launcher/cargo.sh test --test engine_rollback` | 4 passed, 0 failed |
| `./launcher/cargo.sh test --test engine_versions` | 3 passed, 0 failed |
| `./launcher/cargo.sh test --test catalog_freshness` | 5 passed, 0 failed |
| `./launcher/cargo.sh test --test update_apply` | 11 passed, 0 failed |
| `./launcher/cargo.sh test --test update_check` | 8 passed, 0 failed |
| `./launcher/cargo.sh test --test update_rollback` | 6 passed, 0 failed |
| `./launcher/cargo.sh test --test version_catalog` | 4 passed, 0 failed |
| `./launcher/cargo.sh test --test versions_sicht` | 1 passed, 0 failed |
| `--dump-tree --page engine --state success` | rc=0, `engine-switch-button`, `engine-list-title`, `engine-scroll`, `engine-row-0`, `engine-installed`, `engine-selected`, `engine-unavailable` vorhanden; Engine-Builds (5) |

Die Headless-Smoke-/Snapshot-Tests (`tests/smoke.rs`, `tests/snapshots.rs`)
scheitern in dieser Umgebung wie bereits in Phase 5.3 dokumentiert am fehlenden
Vulkan-Adapter (`no GPU adapter`, keine ICD-/Lavapipe-Datei vorhanden), nicht an
dieser Aenderung; die dort ungenutzten Demo-Daten des `State::demo` sind
gegenueber dem Snapshot unveraendert (gleiche Texte/Keys/Layout, Zeilen sind
zusätzlich als Button fokussierbar).

## Offene Punkte

- Der Produktionskatalog `engine_versions.json` ist weiterhin nicht erzeugt;
  die UI laedt eine vorhandene Datei aus Cache/Installations-/Arbeitsordner und
  meldet sonst `engine catalog: no engine_versions.json found`. Die Auswahl
  nutzt denselben Katalog wie `engine_versions::switch_engine`; kein zweiter
  Mechanismus.
- Die Engine-Screen-Anbindung wurde ohne echten GUI-Klick getestet (Service-
  und Fixture-Tests plus Elementbaum); der Klickpfad ist als
  `on_press`-Handler verdrahtet und kompiliert, ein interaktiver GUI-Lauf war in
  dieser Umgebung nicht moeglich.
