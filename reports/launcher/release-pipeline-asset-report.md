# Release-Manifest: Pipeline-Paket je Plattform

Stand: 2026-12-17, Branch `release-pipeline-asset` auf `0a061cff` basiert und auf `origin/main` `aa7334d5` nachgezogen.

Rolle coder: kein Build, kein `cargo`, kein Emulator, keine Messung; nur Skript,
Parser, Tests und dieser Bericht geaendert. Keine Score-Zahl bewegt: COMI 12
offene Issues / 982 HD-Objekte / 0 fehlende State-Dateien (scores.md 21:30Z).

## Ausgangslage

- `docs/LAUNCHER_PLAN.md:85` verlangt ein Pipeline-Paket pro Plattform in der
  Release-Einheit; `:390` und `:64-65` beschreiben das On-Demand-Paket.
- `scripts/release_manifest.py` erwartete bisher nur launcher, helper und engine
  (`expected_files`) und schrieb kein `pipeline_assets`.
- `launcher/src/services/manifest.rs` hatte `LauncherRelease` ohne
  `pipeline_assets`; `parse_helper_assets` war das Muster fuer eine optionale Map.
- `reports/launcher/summary.md` (offene Punkte) fuehrte "Pipeline-/ffmpeg-Specs
  `unvollstaendig`, `release_manifest.py` fuehrt kein Pipeline-Asset".

## Aenderungen

- `scripts/release_manifest.py:8,38-44`: Doku-Kopf auf vier Artefakte je Plattform
  erweitert; `expected_files` um `pipeline: comi-hd-pipeline-<platform>.zip`
  ergaenzt.
- `scripts/release_manifest.py:125-141,157`: `pipeline_assets` je Plattform mit
  denselben Feldern (`url`, `size`, `sha256`) wie die uebrigen Assets geschrieben,
  unter `launcher.pipeline_assets`; `SHA256SUMS.txt` um die Pipeline-Zeilen
  erweitert. Fehlendes Pipeline-Paket laeuft weiter ueber den bestehenden
  `INCOMPLETE.txt`/rc=1-Pfad.
- `launcher/src/services/manifest.rs:73-79`: `LauncherRelease.pipeline_assets`
  (`BTreeMap<String, Asset>`, leer wenn nicht vorhanden).
- `launcher/src/services/manifest.rs:161-190`: `parse_pipeline_assets` analog
  `parse_helper_assets`; akzeptiert `launcher.pipeline_assets`, `launcher.pipeline`,
  top-level `pipeline_assets`/`pipeline`, direkt oder als `{"assets": {...}}`.
- `launcher/src/services/manifest.rs:284-300`: `parse_release` liest die optionale
  Map und validiert sie ueber `check_platform_assets` (http(s)-URL, Groesse > 0,
  64 Hex klein) nur wenn nicht leer; alte Manifeste ohne Feld bleiben gueltig.
- `launcher/src/services/manifest.rs:486-557`: zwei neue Inline-Tests:
  `release_pipeline_assets_are_optional_and_parse` (ohne Feld, unter
  `launcher.pipeline_assets`, top-level gewrappt) und
  `release_pipeline_assets_reject_invalid_sha256_and_size` (ungueltige SHA-256,
  Groesse 0).
- `launcher/src/app.rs:2303`: `pipeline_assets: BTreeMap::new()` im bestehenden
  `LauncherRelease`-Literal, damit der neue Struct-Feld-Baurechner kompiliert
  (bestehende Signatur nicht entfernt, `helper_assets`-Logik unveraendert).
- `tests/test_release_manifest.py` (neu, stdlib unittest, eigene Temp-Ordner):
  `test_complete_set_writes_pipeline_assets_and_checksums` (kompletter Satz ->
  rc=0, `release.json` mit `pipeline_assets` je Plattform, 12 Zeilen
  `SHA256SUMS.txt`) und `test_missing_pipeline_package_refuses_manifest`
  (fehlendes Pipeline-Paket einer Plattform -> `INCOMPLETE.txt`, kein
  `release.json`/`SHA256SUMS.txt`, rc=1).

Nicht angefasst: `tests/data/release_manifest_fixture/`, `tests/test_release_catalog.py`,
`scripts/generate_release_catalog.py`, `.github/workflows/release.yml`,
Fixture-Releases, `hd_versions.json`, `updater.rs`, `install.rs`, `pipeline.rs`,
`scummvm/`, `third_party/`, `psp/`, `src/`, Assets.

## Vom Builder zu pruefen

- `python3 tests/test_release_manifest.py` (erwartet rc=0, 2 Faelle).
- `./launcher/cargo.sh check` (erwartet rc=0).
- `./launcher/cargo.sh test --lib services::manifest` (Inline-Tests inkl. der zwei
  neuen Faelle und `valid_release_and_hd_packages_parse`; ohne `pipeline_assets`
  bleibt gueltig).
- `./launcher/cargo.sh test --test catalog_freshness
  generated_release_manifest_fixture_passes_parse_release` (alte Fixture ohne
  Pipeline bleibt gruen).

## Offene Punkte

- `.github/workflows/release.yml` baut/veroeffentlicht das Pipeline-Paket noch
  nicht (bewusst nicht angefasst); ohne diesen Job fehlt das Artefakt im echten
  Release-Lauf, `release_manifest.py` bricht dann wie gewollt mit
  `INCOMPLETE.txt` ab.
- Echte Release-Kette (Tag, Assets, `release.json`/`SHA256SUMS.txt` gegen GitHub)
  nicht gemessen; `tests/data/release_artifacts/` enthaelt weiter nur die drei
  bisherigen Artefakte und wurde nicht geaendert.
- `reports/launcher/summary.md` wurde nicht aktualisiert; Status bleibt offen,
  bis Workflow und Builder-Laeufe belegt sind.
