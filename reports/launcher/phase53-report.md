# COMI Launcher Phase 5.3: Rollback auf vorherige Version

Stand 2026-12-16, Branch `launcher-rollback` von `origin/main` (`00e29183`).
Auftrag Task 5.3 aus `docs/LAUNCHER_PLAN.md:370-373`. Kein Push, kein Merge,
keine Issue-Aenderung, keine Aenderung an Assets/generierten Dateien oder
ScummVM-Code.

## Dateien

Neu:

- `launcher/tests/update_rollback.rs` — 6 Fixture-/Integrations-Tests ohne
  Netz: Rollback auf Fixture-Release, State-Wechsel auf alte Version,
  bytegleiche Saves/eigenes `hd/audio`/Videos/unbekannte Nutzerdateien,
  fehlender Hash, Hash-Mismatch und kaputtes ZIP ohne State-Wechsel, bereits
  aktuelle Version ohne Download, Listen stabiler Vortags-Releases inklusive
  fehlender Plattform-Assets sowie Update-Screen-Zustaende im Elementbaum.
- `reports/launcher/phase53-report.md` — dieser Befund.

Geaendert:

- `launcher/src/services/updater.rs` — Rollback-Teil:
  - `RollbackRelease` / `list_rollback_releases_with`: liest stabile
    (`draft`/`prerelease`/Semver-Pre-release gefilterte) GitHub-Releases,
    laedt deren `release.json`, waehlt Launcher- und Engine-Asset je Plattform,
    markiert installierte, aeltere und nicht auswaehlbare Releases sowie
    fehlende/falsche Plattform-Assets mit Grund.
  - `release_manifest_for_tag_with`: laedt das `release.json` eines Ziel-Tags.
  - `RollbackRequest` / `RollbackReport` / `RollbackError` mit Codes
    (`already_current`, `not_older`, `invalid_asset`, `hash_mismatch`,
    `invalid_package`, `missing_platform_asset`, `download`, `aborted`, ...).
  - `rollback_with` / `rollback`: prueft Ziel-Tag/-Version, Stable- und
    Official-Build, Plattform-Assets und SHA-256 vor jedem Download; laedt
    Launcher-Binary und Engine-Paket ins eigene Staging `.comi-rollback` mit
    Lock, verifiziert Groesse und SHA-256 wie beim Self-Update, entpackt Engine-
    ZIP/tar.gz sicher in ein Nachbar-Temp-Verzeichnis und tauscht nur
    Paketdateien aus. Geschuetzte Pfade (`saves`, `hd`, `scummvm.ini`,
    `comi-hd-state.json`) werden nie ueberschrieben; unbekannte Nutzerdateien
    bleiben liegen. Bei Fehler werden getauschte Engine-Dateien und die alte
    Launcher-Binary bytegleich wiederhergestellt; `comi-hd-state.json` wird
    erst atomar geschrieben, nachdem beide Teile erfolgreich sind, und setzt
    `launcher_version`/`engine_version` auf das alte Release, waehrend
    `hd_version`, `hd_path`, `components` und `patches` erhalten bleiben.
- `launcher/src/screens.rs` — Update-Screen zeigt eine Rollback-Karte mit
  frueheren stabilen Versionen, Status fuer verfuegbar, fehlendes
  Plattform-Asset, fehlenden Hash, installiert/aktuell sowie klaren Texten fuer
  Leer-, Lauf-, Fehler-, Ergebnis- und Gesperrt-Zustand; eigener
  `rollback-button` (im Fehlerfall "Rollback erneut versuchen").
- `launcher/src/main.rs` — Layout-Selbsttest behandelt die scrollbare
  Rollback-Liste analog zu den bestehenden Version-/Engine-Scrolllisten.

Keine neuen Cargo-Abhaengigkeiten. Kein neuer ScummVM-`getenv`-Schalter.

## Tests und Build

| Pruefung | Ergebnis |
| --- | --- |
| `./launcher/cargo.sh check` | rc=0 |
| `./launcher/cargo.sh test --test update_rollback` | 6 passed, 0 failed |
| `./launcher/cargo.sh test --bin comi-hd-launcher` | 91 passed, 0 failed |
| `./launcher/cargo.sh test --test update_check` | 8 passed, 0 failed |
| `./launcher/cargo.sh test --test update_apply` | 11 passed, 0 failed |
| `./launcher/cargo.sh test --test engine_versions` | 3 passed, 0 failed |
| `./launcher/cargo.sh test --test version_catalog` | 4 passed, 0 failed |
| `./launcher/cargo.sh test --test versions_sicht` | 1 passed, 0 failed |

Abgedeckte Rollback-Faelle:

- Fixture-Release `v0.1.0` / Engine `v0.0.74` wird gegen `0.1.1` / `v0.0.75`
  geladen und geprueft; State zeigt danach Launcher `0.1.0`, Engine
  `v0.0.74`, HD-Stand bleibt `1.0.11`; Saves, eigenes `hd/audio`, `hd/videos`,
  `scummvm.ini` und unbekannte Nutzerdatei bleiben bytegleich; alte Launcher-
  und Engine-Datei sind ausfuehrbar und starten (Unix-Test).
- Bereits aktuelle Version: `already_current`, kein Fetch, State/Dateien
  unveraendert.
- Fehlender Hash: `invalid_asset` vor jedem Download, State/Dateien unveraendert.
- Hash-Mismatch und kaputtes ZIP mit passendem Hash: `hash_mismatch` bzw.
  `invalid_package`, kein State-Wechsel, Nutzerdateien bytegleich, kein Staging-
  Rest.
- Listing: stabile Vorgaenger sichtbar, Pre-release ausgeblendet, aktueller
  Eintrag als installiert markiert, Release ohne `linux-x64`-Asset nicht
  auswaehlbar mit fehlendem Plattform-Asset.
- UI: Elementbaum des Update-Screens enthaelt Rollback-Karte, Zeilen und
  Zustandstexte fuer alle fuenf Demo-Zustaende.

## Offene Punkte

- Der vollstaendige `cargo test`-Lauf scheitert in dieser Umgebung in den
  bestehenden Headless-Smoke-/Snapshot-Tests an fehlendem Vulkan-Adapter
  (`no GPU adapter`); die Rollback-, Update-, Engine-, Katalog- und
  Launcher-Bin-Tests sowie `check` laufen gruen. Die GPU-Tests sind nicht durch
  diese Aenderung verursacht und wurden hier nicht gemessen.
- Die Live-Anbindung des Update-Screens an `list_rollback_releases_with` /
  `rollback_with` (Knopf startet echten Download) bleibt wie bei Phase 5.1/5.2
  offen; Service-API und Zustands-UI stehen bereit.
- Das Ersetzen einer laufenden Windows-Launcher-exe ist im Rollback-Service als
  atomarer Dateitausch umgesetzt und ueber temporaere Fixture-Pfade getestet,
  nicht auf einem Windows-Rechner; der bestehende Update-Helfer aus Phase 5.2
  bleibt der Weg fuer das laufende Self-Update.
