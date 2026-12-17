# Phase 7.3 BYOD: Build- und Merge-Verifikation

Stand: main `58b504a9` plus Merge von launcher-73 (`cf6c9a33`, Merge `8988a754`)
und launcher-74b (`6abfa1f2`, Merge `70b641c8`).

## Pruefung launcher-73 (BYOD eigener HD-Ordner)

- Branch `launcher-73` an `main` gemergt, Konfliktfreiheit mit `launcher-75`
  (bereits auf main) per `git merge-tree` geprueft; Dateien app.rs/main.rs/
  screens.rs/services/install.rs ohne Ueberschreiben fremder GUI-Aenderungen.
- `./launcher/cargo.sh check`: rc=0.
- `./launcher/cargo.sh test` mit SwiftShader-ICD
  (`VK_ICD_FILENAMES`/`LD_LIBRARY_PATH` auf die vorhandene Puppeteer-Chrome-ICD)
  und `git sparse-checkout add LICENSES`: rc=0, 0 failed, 263 passed.
  BYOD-Tests gruen:
  `services::install::tests::byod_check_writes_hd_json_without_any_extraction_or_upscaling`,
  `tests::setup_byod_card_shows_status_and_named_error`.
- C++-Build `flock /opt/data/projects/comi-hd/autopilot/build.lock make -j1`
  im konfigurierten `build-x11` des Haupt-Repos (kein C++-Diff): rc=0.

## Merge-Stand mit launcher-74b

- `./launcher/cargo.sh check`: rc=0.
- `./launcher/cargo.sh test`: rc=0, 0 failed, 268 passed (19 Testbinarys),
  `tests::setup_byod_card_shows_status_and_named_error ... ok`.
- Keine `Cargo.toml`/`Cargo.lock`-Aenderung, kein neuer `getenv`-Schalter in
  beiden Branch-Diffs.

##commits

- launcher-73 Feature: `cf6c9a33`
- launcher-73 Merge: `8988a754`
- launcher-74b Feature: `d0702135`, Report: `6abfa1f2`
- launcher-74b Merge: `70b641c8`
