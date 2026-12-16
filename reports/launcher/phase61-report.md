# COMI Launcher Phase 6.1: Komponentenliste und Bereitstellung

Stand 2026-12-16 auf Branch `launcher-61` (Basis `origin/main` `ecd6a348`;
lokaler `main` `8900ebca` enthaelt zusaetzlich launcher-55, wurde aber nicht
angefasst). Rolle: coder; keine Builds, keine Tests, keine Emulation
ausgefuehrt.

## Dateien

- `setup_wizard/pipeline_components.json` (neu, Schema 1):
  - `pipeline-python` (Component-Gruppe `pipeline`, Ziel `pipeline/python`)
  - `pipeline-code` (`pipeline`, Ziel `pipeline/code`)
  - `nutcracker` (`pipeline`, Ziel `tools/nutcracker`)
  - `realesrgan-ncnn-vulkan` (`pipeline`, Ziel `tools/realesrgan`, Version
    `0.2.5.0`, Windows/Linux-URLs aus `scripts/fetch_upscaler.sh`, macOS `null`)
  - `realesrgan-model-x4plus` (`pipeline`, Ziel `models`, Datei
    `RealESRGAN_x4plus.pth`, belegter SHA-256)
  - `alpha-bleed-model` (`alpha-bleed`, Ziel `models`, Datei
    `RealESRGAN_x4plus_anime_6B.pth`, belegter SHA-256)
  - `torch` (`alpha-bleed`, Ziel `pipeline/torch`)
  - `ffmpeg` (`ffmpeg`, Ziel `ffmpeg`)
  - `kaggle-cli` (`pipeline`, Ziel `pipeline/kaggle`, `optional: true`)
  - Alle nicht belegten Felder (`version`, `url`, `bytes`, `sha256`,
    `license`) stehen als `null`, jeder Eintrag traegt
    `"status":"unvollstaendig"`. Nichts erfunden.
- `launcher/src/services/components.rs`:
  - `ComponentSpec` (`:95`) um `entry_id` und `target_dir` erweitert;
    `component_path` (`:323`), `status` (`:330`), `status_report` (`:460`)
    nutzen den Eintrags-Schluessel bzw. das Ziel-Unterverzeichnis als
    Cache-Namespace, Fallback bleibt `component.id()`.
  - Neues Manifest-Modell `PipelineEntry` (`:144`), `PipelineManifest`
    (`:243`), Parser/Validator `parse_pipeline_components` (`:595`),
    Dateilader `load_pipeline_components_file` (`:710`).
  - Mapping in `parse_component_name` (im Parser): `pipeline` ->
    `Component::Pipeline`, `alpha-bleed` -> `Component::AlphaBleed`, `ffmpeg`
    -> `Component::Ffmpeg`; `engine`, `hd-express`, `videos` bleiben
    unveraendert. `Engine`/`HdExpress` werden weiter ueber die bestehenden
    Specs aus `install.rs` versorgt.
  - `feature_specs` (`:719`) uebersetzt Manifest-Eintraege in
    `ComponentSpec`s fuer den bestehenden `ensure_feature`-Mechanismus;
    unvollstaendige Pflicht-Eintraege brechen mit Meldung ab, optionale
    Eintraege werden nur bei Bedarf beruecksichtigt. `ensure_feature` (`:385`)
    verarbeitet jetzt mehrere Specs je Component-Gruppe, ohne zweiten
    Download-/Pruefpfad.
  - Validierung: Schema 1, doppelte IDs, Component-Namen, Zielpfade ohne
    `..`/absolute Pfade, SHA-256-Format, HTTP(S)-URLs, positive `bytes`,
    `license_required` (Default `true`) und Status-Konsistenz
    (`vollstaendig` mit fehlenden Pflichtfeldern wird abgelehnt).
- `launcher/src/services/install.rs` (`:457`): `ComponentSpec`-Literal um
  `entry_id: String::new()` und `target_dir: String::new()` ergaenzt, damit
  Engine-Cache-Pfad unveraendert bleibt.
- `launcher/tests/pipeline_components.rs` (neu):
  - `production_manifest_loads_and_marks_incomplete_entries` (`:89`)
  - `wrong_hash_fails_download` (`:146`)
  - `license_required_component_missing_fails` (`:177`)
  - `fixture_download_lands_in_expected_target_dir` (`:217`)
  - `offline_state_reports_missing_components` (`:288`)
  - `incomplete_entry_is_not_silently_installable` (`:320`)

## Builder-Pruefung

Bitte ausfuehren:

    cargo test --manifest-path launcher/Cargo.toml

Erwartung: bestehende Tests gruen, insbesondere
`components::tests::launcher_folder_ships_no_python_tools_models_or_ffmpeg`
(`launcher/src/services/components.rs:925`), plus die sechs neuen Tests in
`launcher/tests/pipeline_components.rs`.

## Belegquellen

- `docs/LAUNCHER_PLAN.md:388-391` (Task 6.1), `:64-65` (On-Demand-Komponenten),
  `:207-212` (Manifest-Eintraege), `:478` (Torch nur fuer Alpha-Bleed)
- `docs/ASSETS.md:15-17` (`.pth`-Dateinamen, Groessenangaben, SHA-256)
- `docs/AGENTS.md:15,19` (NUTcracker-Pfad, RealESRGAN-NCNN-Vulkan-Pfad)
- `setup_wizard/config.yaml` (`upscale.engine`, `upscale.model`,
  `upscale.backend`, `upscale.kaggle.*`, `alpha.*`)
- `setup_wizard/upscale_backend.py:22,26-27` (Alpha-Bleed nutzt
  `RealESRGAN_x4plus_anime_6B.pth`)
- `scripts/fetch_upscaler.sh:24-46` (RealESRGAN-Version `0.2.5.0`,
  Windows/Linux-Archivnamen und URLs; `scripts/upscaler_checksum.txt` fehlt)
- `requirements-full.txt:1-4` (`torch`, `kaggle` ohne Pin)
- `docs/TECHNICAL_REPORT.md:9,34` (NUTcracker, RealESRGAN-NCNN-Vulkan)

## Offene Punkte / Luecken

- Alle neuen Komponenten bleiben bewusst `unvollstaendig`, weil URL, exakte
  Bytes, SHA-256 und/oder Lizenz in den Belegen fehlen. Vor einem echten
  Download muessen diese Werte belegt und der Status auf `vollstaendig`
  gesetzt werden; bis dahin verweigert `feature_specs` die Installation mit
  Meldung.
- RealESRGAN-NCNN-Vulkan hat macOS keine belegte URL; `bytes`, `sha256`,
  `license` fehlen fuer Windows/Linux ebenfalls.
- `scripts/fetch_upscaler.sh` schreibt `scripts/upscaler_checksum.txt` erst
  beim Lauf; im Repo liegt keine Pruefsumme vor.
