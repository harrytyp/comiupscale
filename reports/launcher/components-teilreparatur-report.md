# Komponenten-Teilreparatur ausgewaehlter Features — Bericht

Lane `components-teilreparatur` von `main` (`2566b916`). Nur Quelltext und
Doku geaendert; kein Build, kein `cargo check`/`cargo test`, keine Emulation,
keine Messung (Builder prueft).

## Ausgangslage

- `launcher/src/services/components.rs:471-499` (`repair_all`) lief ueber
  `Feature::ALL` und verlangte ueber `ensure_feature` fuer jede der sechs
  Features einen Spec-Satz; `specs_for` lieferte leer -> `no spec for component
  ...` (`:395-398`).
- Offener Punkt in `reports/launcher/components-repair-report.md`.

## Aenderungen

- `launcher/src/services/components.rs:467-502`: neue oeffentliche Funktion
  `repair_features(cache_dir: &Path, features: &[Feature], specs:
  &[ComponentSpec], fetch: &mut dyn FnMut(&ComponentSpec, &Path) ->
  Result<(), String>) -> Result<RepairReport, String>`. Sie enthaelt die
  bisherige Schleife aus `repair_all` unveraendert (inklusive Sortieren,
  Deduplizieren, `repaired`-Vorrang vor `skipped`, `bytes_on_disk` ueber
  `usage_bytes`) und iteriert nur ueber die uebergebenen `features`.
- `launcher/src/services/components.rs:504-514`: `repair_all` delegiert mit
  `&Feature::ALL` an `repair_features`; Signatur und Verhalten bleiben
  unveraendert.
- Keine Signatur-Aenderung an `ensure_feature`, `Feature`, `Component` oder
  `status_report`; keine Aenderung an `app.rs`, `screens.rs`, `install.rs`,
  `build.rs`, `Cargo.toml`, `Cargo.lock` oder `scripts/`.

## Tests (`components.rs`, Modul `tests`)

- `repair_features_music_only_needs_only_ffmpeg_spec` (`:980-999`): Spec-Satz
  nur mit `Component::Ffmpeg`; `repair_features` mit
  `&[Feature::MusicFfmpeg]` liefert `Ok` mit `repaired == [Ffmpeg]`,
  `skipped` leer und `bytes_on_disk == 24`; `repair_all` mit demselben
  Spec-Satz liefert weiterhin `Err` mit `no spec for component engine`.
- `repair_features_sorts_dedupes_and_skips_present_components`
  (`:1001-1045`): zwei Specs in umgekehrter Reihenfolge, Features
  `[ExpressHd, BaseEngine]` -> `repaired == [Engine, HdExpress]` sortiert und
  dedupliziert, `skipped` leer; zweiter Lauf mit gedrehter Feature-Reihenfolge
  -> `repaired` leer, `skipped == [Engine, HdExpress]`, `bytes_on_disk` beider
  Dateien.

## Builder-Pruefung

- `./launcher/cargo.sh test --lib services::components`
- Zusaetzlich unveraendert erwartet: `./launcher/cargo.sh test --test component_repair`
  (bestehende `repair_all`-Integrationstests).
