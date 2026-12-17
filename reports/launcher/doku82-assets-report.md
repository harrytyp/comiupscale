# Launcher-Doku Task 8.2: ASSET_PIPELINE und BUILD_MATRIX nachgezogen

Stand 2026-12-17, Branch `launcher-doku-assets` von lokalem `main`
`00140292` (`001402921bc2ba3208c78810bb7afb5b695635d8`); `origin/main` war
beim Start ebenfalls `00140292`. Rolle: coder; keine Builds, keine Tests, keine
Emulator-/Headless-Laeufe ausgefuehrt. Kein Push, kein Merge, kein Tag.

## Geaenderte Abschnitte

- `docs/ASSET_PIPELINE.md`
  - Abschnitt "The rule": Der Desktop-Launcher als Nutzerweg in dieselbe
    Pipeline ergaenzt; `setup_wizard/bridge.py` als duenne CLI um
    `pipeline.run`, JSON-Zeilen, Argumentliste des Launchers, Vorflug und
    Maschinen-Lock vor dem Kindprozess.
  - Abschnitt "Modes": drei Launcher-Zeilen fuer `full`, `bring-your-own` und
    die On-Demand-Komponenten; die bestehenden Modi-Zeilen blieben unveraendert.
  - Abschnitt "Requirements": Full-Lauf-Voraussetzungen des Launchers
    (GPU/Vulkan, 4 GiB RAM, 12 GiB Platte, vollstaendige Komponenten) und der
    Hinweis, dass die Manifest-Eintraege noch `unvollstaendig` sind.
- `docs/BUILD_MATRIX.md`
  - Neuer Abschnitt "Selbstbau im Launcher" nach der Kommando-Tabelle
    ("Einzelne Ziele"). Host-Tabelle, Ergebnis-Tabelle und bestehende Matrix
    selbst sind unveraendert. Quellen: lokaler Repo-Ordner,
    `build/build-all.sh native`-Aufruf ohne Shell-String, Artefaktpruefung,
    `official_build=false`, fehlender Installationsschreibzugriff, Status von
    Remote-Ref, Screen/Uebernahme und Android; Verweis auf
    `docs/LAUNCHER.md`.

## Nachgezaehlte Zeilenangaben

Gegen den Baum auf `main` `00140292` geprueft; `setup_wizard/` ist im
Sparse-Worktree nicht materialisiert und wurde per `git show main:<datei>`
gezaehlt.

- `setup_wizard/bridge.py:22-31` (`JsonEmitter`), `:34-51` (`build_parser`),
  `:90-121` (`main` ruft `config.load`, setzt `install.ziel`, ruft
  `pipeline.run(cfg, callbacks=callbacks)` auf).
- `setup_wizard/pipeline.py:86-90` und `:117-124` (BYOD ueberspringt
  Extraktion und Upscaling).
- `setup_wizard/pipeline_components.json:4-176` (Eintraege Pipeline-Python,
  Pipeline-Code, NUTcracker, RealESRGAN-NCNN-Vulkan, Gewichte, Alpha-Bleed,
  Torch, ffmpeg, optional Kaggle-CLI; alle `status: unvollstaendig`).
- `launcher/src/services/pipeline.rs:14-15` (4 GiB RAM, 12 GiB Platte),
  `:17-31` (13 `DEFAULT_STEPS`), `:692` (`check_preflight`),
  `:871-897` (`BridgeRequest`/`command_args`), `:948-959` (Vorflug, Lock,
  Start ohne Shell).
- `launcher/src/services/packcheck.rs:617-619` (`check_byod_pack`).
- `launcher/src/services/components.rs:1-2` (keine Komponente im
  Launcher-Binary), `:78-91` (`Feature::needs`), `:736-746` (unvollstaendige
  Pflichteintraege verweigern Installation).
- `launcher/src/services/build.rs:24` (Toolchain-Werkzeuge), `:140-167`
  (`build/build-all.sh` und `scummvm/fork`), `:191-221` (`check_source`),
  `:272-296` (`check_toolchain`), `:385` (`check_artifact`), `:528-535`
  (`default_artifact_path`/`check_build_artifact`), `:602-626` (`start_build`
  mit `bash build/build-all.sh native`), `:758-791` (`adopt_at`/`adopt`,
  `official_build=false`).
- `launcher/src/services/platform_caps.rs:31-37` (Faehigkeiten je Plattform),
  `:57-64` (Android alle vier `false`).
- `docs/LAUNCHER_PLAN.md:419-420` (Task 7.4, lokale Quelle und Remote-Ref).
- `reports/launcher/phase61-report.md:88-94` (Komponenten bleiben
  `unvollstaendig`).
- `reports/launcher/phase62-report.md:7-19` (Bridge-Vertrag, Exit-Codes;
  Grundlage des neuen "The rule"-Absatzes).
- `reports/launcher/phase63-report.md:11-13` (Vorflug, Bridge-Argumente,
  Lock, Abbruch nur eigener Prozessbaum).
- `reports/launcher/phase74-report.md:157-162` (`adopt` liefert nur Werte;
  Remote-Tarball, Screen, Windows/MSYS2/WSL und Toolchain-Nachinstallation
  nicht Teil des Dienst-Kerns).
- `reports/launcher/phase75-report.md:29-30` (Selbstbau hat noch keinen
  eigenen Screen), `:46-50` (Teststand 260 bestanden / 0 fehlgeschlagen; nur
  als Kontext notiert, nicht als Doku-Aussage verwendet).

## Nicht aufgenommen und warum

- **Remote-Ref als Source-Tarball nicht als umgesetzt dargestellt.** Der Plan
  nennt ihn (`docs/LAUNCHER_PLAN.md:419-420`), aber `build.rs` enthaelt nur
  den lokalen Ordner und der Phasenbericht nennt ihn ausdruecklich als noch
  nicht umgesetzt (`reports/launcher/phase74-report.md:157-162`). Die Matrix
  nennt ihn deshalb nur als geplant/nicht Teil des Dienstes.
- **Kein eigener Selbstbau-Screen und keine Uebernahme in State oder
  Versionsbildschirm behauptet.** Belegt ist nur der Dienst samt
  `official_build=false`-Ergebnis; Screen und Installation stehen laut
  `phase74-report.md:157-159` und `phase75-report.md:29-30` aus.
- **Komponenten nicht als fertig nachladbar beschrieben.** Alle Eintraege in
  `setup_wizard/pipeline_components.json` stehen auf `unvollstaendig`, und
  `feature_specs` verweigert unvollstaendige Pflichteintraege
  (`components.rs:736-746`, `phase61-report.md:88-94`).
- **BYOD nur auf Dienstebene beschrieben.** Auf main belegt ist
  `packcheck::check_byod_pack`; eine eigene Screen-Verdrahtung ist nicht
  belegt und wurde daher nicht behauptet.
- **Keine neuen Plattformaussagen zu Extraktion/Upscaling.** macOS und
  Windows/MSYS2 bleiben wie in `docs/ASSET_PIPELINE.md` als "untested for
  extraction and upscaling" stehen; Android wird nur ueber die
  Faehigkeitenmatrix (`self_build=false`) erwaehnt.
- **Teststand 260 nicht in die Doku uebernommen.** Er belegt die
  Launcher-Tests, nicht den Doku-Inhalt; in dieser Rolle wurden keine
  Builds/Tests ausgefuehrt.

## Was der Builder pruefen muss

1. Diff nur auf `docs/ASSET_PIPELINE.md`, `docs/BUILD_MATRIX.md` und
   `reports/launcher/doku82-assets-report.md`.
2. Stichprobe der Zeilenangaben gegen `main` `00140292` (insbesondere
   `setup_wizard/bridge.py`, `setup_wizard/pipeline_components.json`,
   `launcher/src/services/build.rs`, `launcher/src/services/pipeline.rs`).
3. Fremde uncommittete Aenderungen (`scripts/setup_build_env.sh`,
   `opencode.json`, `run/`) bleiben unberuehrt.

## Builder-Pruefung (2026-12-17)

- Diff `00140292..423d6259`: genau 3 Dateien, +147/-0
  (`docs/ASSET_PIPELINE.md`, `docs/BUILD_MATRIX.md`,
  `reports/launcher/doku82-assets-report.md`); keine ausfuehrbare Zeile in
  Code oder Konfiguration.
- `./launcher/cargo.sh test` (mit SwiftShader per `VK_ICD_FILENAMES` und
  `LD_LIBRARY_PATH`, fehlende Sparse-Pfade `LICENSES`, `scripts`, `tests`,
  `tools` lokal materialisiert): Exit 0, **260 bestanden, 0 fehlgeschlagen**
  (85 Lib, 96 Bin, 5 `catalog_freshness`, 4 `engine_rollback`, 3
  `engine_versions`, 5 `music`, 6 `pipeline_components`, 6 `self_build`,
  4 `smoke`, 1 `snapshots`, 11 `update_apply`, 8 `update_check`, 6
  `update_rollback`, 8 `upscaler`, 4 `version_catalog`, 1 `versions_sicht`,
  7 `videos`).
- Zeilenangaben der Doku und dieses Berichts gegen `00140292` nachgezaehlt:
  alle oben genannten Referenzen in `setup_wizard/bridge.py`,
  `setup_wizard/pipeline.py`, `setup_wizard/pipeline_components.json`,
  `launcher/src/services/pipeline.rs`, `packcheck.rs`, `components.rs`,
  `build.rs`, `platform_caps.rs`, `docs/LAUNCHER_PLAN.md` und den
  Phasenberichten `phase61`-`phase75` stimmen; keine Abweichung.
- C++-Build `flock /opt/data/projects/comi-hd/autopilot/build.lock make -j1`:
  Exit 0, in `/opt/data/local/comi-hd-repo/scummvm/fork/build-x11` auf `main`
  (Slot-Worktree hat kein `build-x11`; Branch aendert kein C++).
- Freigabe: Doku-Branch `launcher-doku-assets` ist pruefbar und ohne
  Abweichung; Diff bleibt auf die drei Doku-/Berichtsdateien beschraenkt.
