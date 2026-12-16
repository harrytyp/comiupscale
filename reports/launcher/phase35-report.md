# COMI Launcher Phase 3.5: HD-Versionskatalog, Rezepte und Versionswechsel

Stand 2026-12-16, auf `origin/main` (`d9725130`), Branch `launcher-versionen`.
Task 3.5 aus `docs/LAUNCHER_PLAN.md:326-329`.

## Katalogformat (`hd_versions.json`)

Das Format ist im Modulkopf `launcher/src/services/catalog.rs:1-31` dokumentiert.
`hd_versions.json` hat `schema: 1` und eine Liste `versions`. Jeder Eintrag traegt
`version`, `tag` (`hd_assets_v<version>`), `date` (`YYYY-MM-DD`), `notes_url`,
`components`, `size`, `complete` und ein geordnetes `recipe` (Basis zuerst, dann
Patches). Ein Rezeptpaket hat `id`, `kind` (`base`/`patch`), `patch_from` (bei
Patches), optional `package_version` (sonst aus `id` abgeleitet), `filename`,
`url`, `size` und `sha256`. Unbekannte Felder werden toleriert. `complete: false`
macht eine Version sichtbar, aber nicht auswaehlbar.

Es wurde kein Produktionskatalog und kein Generator angelegt (Task 5.4 bleibt
offen); die Testfixture liegt unter `tests/data/hd_versions_fixture.json` und
spiegelt die drei Zeilen der vorhandenen Rezeptdatei
`scripts/patches_manifest.txt` (`hd_assets_v1.0.8` bis `hd_assets_v1.0.10`; auf
`d9725130` sind es drei Zeilen, die im Auftrag genannte v1.0.11-Zeile ist im
Repo nicht vorhanden und wurde nicht angefasst) plus eine unvollstaendige
Version.

## Dateien

- `launcher/src/services/catalog.rs` (neu):
  - Schema/Parser: `parse_catalog` (`:436`), `load_catalog_file` (`:474`),
    `Catalog`, `CatalogVersion::selectable` (`:79`), `RecipePackage` (`:91`).
  - Offline-Cache: `cache_file` (`:480`), `CacheMode` (`:485`),
    `load_catalog_cached` (`:534`) mit `Offline`, `PreferCache` (Cache-Treffer
    ruft `fetch` nicht auf) und `Refresh` (atomarer Cache, Fallback auf Cache
    bei Netzfehler).
  - Anzeige: `version_rows` (`:171`) liefert alle Versionen mit Markierungen
    `installed`, `selected`, `selectable`; `status_labels` (`:156`) markiert
    installiert/gewaehlt/nicht auswaehlbar. `demo_catalog` (`:1355`) liefert
    die offline Demo-Liste 1.0.3 bis 1.0.11 fuer die UI ohne Netz/Dateisystem.
  - Delta: `compare_versions` (`:283`), `delta_packages` (`:715`) als reine
    Funktion aus installiertem Stand, `.patches` und Rezept, `plan_delta`
    (`:764`) ergaenzt Cache-Treffer und Downloadgroesse. Update filtert Pakete
    ueber der installierten Version (1.0.10 -> 1.0.11 nur 1.0.11-Patch),
    Downgrade nutzt die volle Zielkette, aber gecachte Pakete werden nicht
    geladen.
  - Versionswechsel: `SwitchRequest` (`:794`), `switch_version` (`:1048`),
    `switch_version_with` (`:1066`). Aufrufer sind die bestehenden Dienste:
    `download::download_to` bzw. uebergebener `Fetch`, `archive::extract_zip`
    (`:923`), `patch::apply_chain` (`:1223`), `packcheck::write_hd_json` /
    `check_pack` (`:1259`), `state::write_state_atomic` (`:1317`),
    `Lock` (`:1097`). Staging liegt als Nachbarordner, bestehender Stand wird
    vorher vollstaendig hineinkopiert, `hd/audio`, `hd/videos` und unbekannte
    Dateien werden per SHA-256 vor/nach dem Anwenden geprueft
    (`verify_preserved`, `:1009`). Vor dem Tausch wird der alte Stand als
    Backup umbenannt; bei Fehler nach dem Tausch wird das Backup
    zurueckbenannt. Ein Wechsel mit existierendem Ziel verlangt
    `confirmed: true`; sonst bricht er vor jeder Aenderung mit
    `confirmation required` ab, geloescht wird nur nach Bestaetigung.
- `launcher/src/services/mod.rs:2`: `pub mod catalog;` (eine Zeile).
- `launcher/src/lib.rs` (neu): `pub mod platform; pub mod services;`, damit
  der Integrationstest die Dienste direkt nutzen kann.
- `launcher/src/app.rs`: `Page::Versions` (`:19`), `ALL` mit 9 Seiten (`:25`),
  Parser `"versions"` (`:45`), `id`/`title`/`nav_key` (`:62`, `:76`, `:90`),
  `nav_row` (`:327`) blendet `Logs`/`Versions` auf anderen Seiten aus, damit
  bestehende Seiten und Snapshots pixelgleich bleiben.
- `launcher/src/screens.rs`: `VERSIONS`-Spec (`:177`), Routing in `spec`
  (`:237`) und `screen` (`:246`), `versions_window` (`:725`) und
  `versions` (`:812`) mit Listen- und Card-Bausteinen. Stabile Keys:
  `nav-versions`, `version-switch-button`, `state-message`,
  `version-list-title`, `version-scroll`, `version-row-*`, `version-meta-*`,
  `version-installed`, `version-selected`, `version-unavailable`.
  Keine Netzwerkaufrufe.
- `launcher/src/main.rs`: Usage um `versions` ergaenzt; Layouttest prueft
  `nav-versions` nur auf der Versionsseite und erlaubt Textclipping im
  `version-scroll` wie bei `log-scroll`.
- `launcher/tests/smoke.rs:122`: neuer Test
  `versions_page_headless_png_and_tree_nodes` (Dump-Tree-Knoten, Headless-PNG
  mit Signatur `89 50 4e 47 0d 0a 1a 0a`).
- `launcher/tests/snapshots.rs:158`: neuer Snapshot-Vergleich
  `versions-640x400.png`; neue Bilddatei
  `launcher/tests/snapshots/versions-640x400.png` (1024556 Bytes). Kein
  bestehendes Snapshot-Bild geaendert oder geloescht.
- `launcher/tests/version_catalog.rs` (neu): lokaler HTTP-Server und
  Fixture-Katalog; 4 Integrationstests:
  `catalog_loads_all_versions_offline_cache_and_errors` (`:382`),
  `update_1_0_10_to_1_0_11_downloads_only_new_patch_and_preserves_user_files`
  (`:458`),
  `downgrade_uses_cached_packages_and_downloads_only_missing_path` (`:513`),
  `wrong_hash_cancel_and_missing_confirmation_restore_previous_state` (`:563`).
  Deckt Cache/Offline/Fehler, alle Versionen mit Datum/Notes/Bausteinen/
  Groesse/Rezept, Markierungen, unvollstaendige Version, nur neuer Patch,
  Cache-Nutzung beim Downgrade, bytegleiche Hashes von `hd/audio`,
  `hd/videos` und unbekannter Datei, falscher Hash, Abbruch, fehlende
  Bestaetigung und unveraenderte vorherige Dateien ab.
- `tests/test_release_catalog.py` (neu, `tests/` existiert bereits im Repo,
  daher wie im Plan genannt abgelegt): 4 Offline-Tests fuer Form und
  Konsistenz von `scripts/patches_manifest.txt` und der Fixture-Katalogdatei
  `tests/data/hd_versions_fixture.json`.
- `tests/data/hd_versions_fixture.json` (neu): Fixture-Katalog passend zur
  vorhandenen Rezeptdatei plus unvollstaendige Version 1.0.6.

## Tests und Gates

Zahlen vorher/nachher:
- `#[test]` gesamt (`grep -rn '#\[test\]' launcher/src launcher/tests | wc -l`):
  83 -> 95 (7 Katalog-Unit-Tests, 1 Smoke, 4 Integrationstests).
- Tests im Binary (`./launcher/cargo.sh test --bin comi-hd-launcher`):
  80 -> 87 passed, 0 failed.
- `launcher/tests/version_catalog.rs`: 4 passed, 0 failed.
- `tests/test_release_catalog.py`: 4 Tests OK.
- Score bleibt 14 / 982 / 0 (Launcher wird vom Score nicht gemessen).

Laeufe:
1. `./launcher/cargo.sh check`: rc=0.
2. `./launcher/cargo.sh test --bin comi-hd-launcher`: 87 passed, 0 failed.
3. `./launcher/cargo.sh run -- --selftest`: rc=0, `selftest ok: page=home elements=34`.
4. `./launcher/cargo.sh test --test smoke`: 3 passed, 0 failed.
5. `./launcher/cargo.sh test --test snapshots`: 1 passed, 0 failed (alle alten
   Snapshots unveraendert, neuer Versions-Snapshot passt).
6. `./launcher/cargo.sh test --test version_catalog`: 4 passed, 0 failed.
7. `python3 tests/test_release_catalog.py`: 4 Tests OK, ohne Netzwerk.
8. `./launcher/cargo.sh run -- --headless --page versions --state success --size
   640x400 --out launcher/tests/snapshots/versions-640x400.png`: rc=0, PNG
   1024556 Bytes, Signatur `89 50 4e 47 0d 0a 1a 0a`.
9. `./launcher/cargo.sh run -- --dump-tree --page versions --state success`:
   enthaelt `nav-versions`, `version-switch-button`, `state-message`,
   `version-list-title`, `version-scroll`, `version-row-0`, `version-installed`,
   `version-selected`, `version-unavailable`.

## Offene Punkte

- UI-Anbindung an Express-Install, Engine-Start und Versionswechsel bleibt wie
  bei 3.2/3.3/3.4 offen: die Versionsseite zeigt die offline Demo-Liste und den
  Button `version-switch-button`, ruft aber noch keinen echten Katalogabruf,
  Auswahldialog oder `switch_version` auf.
- Der Produktionskatalog `hd_versions.json` und
  `scripts/generate_release_catalog.py` sind nicht Teil dieses Auftrags (Task
  5.4); die Fixture-Dateien in `tests/` dokumentieren das Format.
- Die vorhandene Rezeptdatei `scripts/patches_manifest.txt` hat auf `d9725130`
  drei Eintraege (1.0.8 bis 1.0.10); die im Auftrag erwaehnte v1.0.11-Zeile
  fehlt dort und wurde nicht ergaenzt, weil der Generator/CI-Job erst 5.4 ist.
- Eine automatische Bereinigung alter, nicht mehr zur Zielversion gehoerender
  verwalteter Dateien beim Downgrade ist nicht eingebaut; unbekannte Dateien
  und Nutzerordner werden bewusst nie geloescht. Die Bestaetigung schuetzt den
  Austausch insgesamt.

Naechster Schritt: Task 3.7 (Sichtpruefung Versionsbildschirm) bzw. die
UI-Verdrahtung der vorhandenen Dienste; danach Task 3.6 (Engine-Build-Katalog).
