# COMI Launcher Phase 3.6: Engine-Build-Katalog und dateiweises Engine-Update

Stand 2026-12-16, Branch `launcher-engine` von `origin/main` (`62e66ae6`).
Task 3.6 aus `docs/LAUNCHER_PLAN.md:331-333`, Engine-Update `:90`, State-Modell
`:45`, Dateiliste `:199`, Task 5.4 bleibt draussen (`:374`).

## Abweichung Dateiliste

Der Plan nennt `launcher/src/screens/versions.rs`. Auf `62e66ae6` liegen alle
Screens in einer Datei `launcher/src/screens.rs`; ein `screens/`-Verzeichnis
gibt es nicht. Der Engine-Tab ist deshalb dort ergaenzt. Wie in Task 3.5 ist er
ein eigener Reach-Punkt `Page::Engine` (`--page engine`, key `nav-engine`), der
in der Navigation nur auf der eigenen Seite sichtbar ist. Dadurch bleiben
alle bestehenden Seiten und Keys unveraendert pixelgleich.

## Katalog- und Manifestformat

Dokumentiert im Modulkopf `launcher/src/services/engine_versions.rs:1-46`.

- Katalog `engine_versions.json`: `schema: 1`, Liste `releases`. Jede Version
  traegt `version` (`v0.0.x`), `tag` (`v<version>`), `date` (YYYY-MM-DD),
  `notes_url` und je Plattform ein Asset unter `assets` mit `url`, `size`,
  `sha256` und der Dateihash-Liste `files`.
- Dateihash-Manifest je Plattform-Asset: `files` ist eine Liste aus
  `path` (relativ, `..`/absolut/Backslash/Doppelpunkt verboten), `url`, `size`
  und `sha256`. Dasselbe Manifestformat wird als eigenstaendige Fixture-Datei
  (`schema`, `version`, `platform`, `files`) geparst.
- Unbekannte Felder werden toleriert. Versionen ohne Plattform-Asset oder ohne
  Dateien bleiben sichtbar und werden mit `nicht auswählbar` markiert.
- Wiederverwendet: `json.rs` (`Json`/`parse`) und `manifest.rs`
  (`parse_asset` ist dafuer nur `pub(crate)` geworden, `:64`), Versionsvergleich
  und `CacheMode` aus `catalog.rs`. Kein neues `getenv`, kein neues `-D`, keine
  neue Crate.

## Dateien

- `launcher/src/services/engine_versions.rs` (neu, 1178 Zeilen):
  - Katalog/Parser: `EngineCatalog`/`EngineRelease`/`EngineAsset`/
    `EngineFile`, `parse_catalog` (`:305`), `parse_file_manifest` (`:347`),
    `load_catalog_file` (`:371`).
  - Offline-Cache: `cache_file` (`:377`), `load_catalog_cached` (`:431`) mit
    `CacheMode::Offline`, `PreferCache` (Cache-Treffer ruft `fetch` nicht auf)
    und `Refresh` (atomarer Cache, Fallback auf Cache bei Netzfehler).
  - Anzeige: `release_rows` (`:154`) mit `installed`/`selected`/`selectable`
    und `status_labels`; `release.selectable(platform)`; `demo_catalog`
    (`:963`) liefert fuenf offline Builds inkl. `v0.0.70` ohne Linux-Asset.
  - Plan: `FileSource` (`:493`: `Installed`/`Cache`/`Download`),
    `plan_update` (`:584`) als reine Funktion: Installation und
    content-adressierter Cache (`file_cache_path`, `:561`) werden gegen die
    Manifest-Hashes geprueft; nur fehlende/geaenderte Dateien sind `Download`.
  - Anwenden/Rollback: `EngineSwitchRequest`, `switch_engine` (`:768`),
    `switch_engine_with` (`:786`). Nutzt `download::download_to` bzw.
    `Fetch`, `state::read_state`/`write_state_atomic`, `Lock` und
    `download::sha256_file`. Downloads landen zuerst im Cache und werden vor
    dem ersten Schreibzugriff hashgeprueft. Jede zu ersetzende Datei wird vor
    dem atomaren `.tmp`+Rename gesichert; bei Fehler, Hashfehler, Abbruch oder
    State-Schreibfehler werden alle Zieldateien zurueckgesetzt. Alte
    Zieldateien landen vor dem Ueberschreiben zusaetzlich im Content-Cache,
    damit ein spaeterer Rollback ohne Netz auskommt. Unbeteiligte Dateien
    (`scummvm.ini`, Saves, `hd/**`, unbekannte Dateien) werden nie angefasst.
    `archive.rs`/`packcheck.rs` werden nicht dupliziert und hier nicht
    benoetigt, weil Engine-Assets als Einzeldateien mit Dateihash-Manifest
    geliefert werden.
- `launcher/src/services/mod.rs:6`: `pub mod engine_versions;` (eine Zeile).
- `launcher/src/services/manifest.rs:64`: `parse_asset` `pub(crate)`.
- `launcher/src/app.rs`: `Page::Engine` (`:20`), `ALL` mit 10 Seiten (`:25`),
  Parser `"engine"`, `id`/`title`/`nav_key` (`nav-engine`). `nav_row` blendet
  zusaetzlich `Engine` auf anderen Seiten aus (`hidden_nav`), damit bestehende
  Seiten und Snapshots unveraendert bleiben.
- `launcher/src/screens.rs`: `ENGINE`-Spec (`:201`), Routing (`:262`, `:272`),
  `engine_window` (`:900`) und `engine` (`:995`) nach dem Muster der
  Versionsseite. Neue Keys: `nav-engine`, `engine-switch-button`,
  `state-message`, `engine-list-title`, `engine-card`, `engine-scroll`,
  `engine-row-*`, `engine-meta-*`, `engine-installed`, `engine-selected`,
  `engine-unavailable`. Keine Netzwerkaufrufe im Screen.
- `launcher/src/main.rs`: Usage um `engine` ergaenzt; Layouttest blendet
  `Engine` wie `Logs`/`Versions` aus und erlaubt Textclipping im
  `engine-scroll`.
- `launcher/tests/engine_versions.rs` (neu, 504 Zeilen): lokaler HTTP-Server
  und Fixture-Katalog/Manifeste; 3 Integrationstests decken Kriterien 1 bis 3
  ab.
- `launcher/tests/smoke.rs`: neuer Test `engine_page_headless_png_and_tree_nodes`
  (neue Baumknoten, Headless-PNG mit Signatur `89 50 4e 47 0d 0a 1a 0a`).
- `launcher/tests/snapshots.rs:159`: neuer Snapshot-Vergleich
  `engine-640x400.png`; neue Bilddatei `launcher/tests/snapshots/engine-640x400.png`
  (1024556 Bytes). Kein bestehendes Snapshot-Bild geaendert oder geloescht.
- `tests/data/engine_versions_fixture.json` (neu): Katalog mit `v0.0.1`,
  `v0.0.2` und `v0.0.3` (nur Windows-Asset, auf Linux sichtbar/nicht
  auswaehlbar).
- `tests/data/engine_manifest_v1.json`, `tests/data/engine_manifest_v2.json`
  (neu): Dateihash-Manifeste mit je drei Dateien (Binary `comi-hd`,
  unveraenderte `SDL2.dll`, unveraenderte Startdatei `start.sh`).

## Tests und Gates

Zahlen vorher/nachher:
- `#[test]` gesamt (`grep -rn '#\[test\]' launcher/src launcher/tests | wc -l`):
  95 -> 103 (4 Unit-Tests in `engine_versions.rs`, 3 Integrationstests, 1
  Smoke-Test).
- Tests im Binary (`./launcher/cargo.sh test --bin comi-hd-launcher`):
  87 -> 91 passed, 0 failed.
- `--test smoke`: 3 -> 4 passed.
- `--test engine_versions`: neu, 3 passed.
- `--test snapshots`: 1 Test, jetzt mit 6 Baseline-Bildern (vorher 5) gruen.
- `--test version_catalog`: 4 passed, unveraendert.
- Requests im Update-Test: frisches `v0.0.1` = 3 Dateien; `v0.0.1 -> v0.0.2`
  = genau 1 Anfrage `/files/v2/comi-hd`; zweiter Lauf `v0.0.2` = 0 Anfragen;
  Rollback `v0.0.2 -> v0.0.1` = 0 Anfragen (aus Cache/Installation);
  HD-Anfragen (`hd_assets_*`, `hd/`, `hd_patch`) = 0.
- Score bleibt 14 / 982 / 0 (Launcher wird vom Score nicht gemessen).

Laeufe:
1. `./launcher/cargo.sh check`: rc=0.
2. `./launcher/cargo.sh test --bin comi-hd-launcher`: 91 passed, 0 failed.
3. `./launcher/cargo.sh run -- --selftest`: rc=0, `selftest ok: page=home elements=34`.
4. `./launcher/cargo.sh test --test smoke`: 4 passed, 0 failed.
5. `./launcher/cargo.sh test --test snapshots`: 1 passed, 0 failed.
6. `./launcher/cargo.sh test --test engine_versions`: 3 passed, 0 failed.
7. `./launcher/cargo.sh test --test version_catalog`: 4 passed, 0 failed.
8. `./launcher/cargo.sh run -- --headless --page engine --state success --size
   640x400 --out launcher/tests/snapshots/engine-640x400.png`: rc=0, PNG
   1024556 Bytes, Signatur `89 50 4e 47 0d 0a 1a 0a`.
9. `./launcher/cargo.sh run -- --dump-tree --page engine --state success`:
   enthaelt `nav-engine`, `engine-switch-button`, `state-message`,
   `engine-list-title`, `engine-scroll`, `engine-row-0`, `engine-installed`,
   `engine-selected`, `engine-unavailable`.

## Offene Punkte

- `engine_file_hashes` im State (`docs/LAUNCHER_PLAN.md:45`) wurde nicht
  ergaenzt; der State bleibt beim Schema 1 und speichert `engine_version`.
  Die Dateihashes werden beim Update aus Manifest/Installation/Cache geprueft,
  die persistente Historie ist erst in Task 5.5 (`:381`) Pflicht.
- Der Produktionskatalog `engine_versions.json` und der Generator
  (`scripts/generate_release_catalog.py`, Task 5.4) sind nicht Teil dieses
  Auftrags; die Fixture-Dateien dokumentieren das Format. Echte Releases
  wurden nicht geladen oder angefasst.
- UI-Anbindung an echte Engine-Installation, Katalogabruf, Versionsauswahl und
  Rollback bleibt wie bei 3.2 bis 3.5 offen: der Engine-Tab zeigt die offline
  Demo-Liste und den Button `engine-switch-button`.
- Task 3.7 (Sichtpruefung) und Task 5.5 (Rollback-Historie) wurden nicht
  vorweggenommen.

Naechster Schritt: Task 3.7 (Sichtpruefung Versionsbildschirm mit HD- und Engine-Tab)
oder die UI-Verdrahtung der vorhandenen Katalog- und Update-Dienste.
