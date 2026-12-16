# COMI HD Launcher

Betriebs- und Architektur-Dokumentation des Launchers unter `launcher/`. Sie richtet
sich an Entwickler, die neu in den Launcher einsteigen (`launcher/Cargo.toml:1-6`,
`docs/LAUNCHER_PLAN.md:1-9`). Die Planung steht in `docs/LAUNCHER_PLAN.md`; die
Phasenberichte mit Messwerten liegen unter `reports/launcher/`
(`docs/LAUNCHER_PLAN.md:241-440`, `reports/launcher/phase55-report.md:1-6`).

## Zweck

- Der Launcher ist die sichtbare Desktop-Oberfläche des Projekts für Installation,
  HD-Pakete, Upscaling, Updates, Reparatur und Bug-Report; die Planung nennt ihn
  die einzige sichtbare Oberfläche für schwere Arbeit auf Desktop
  (`docs/LAUNCHER_PLAN.md:7`).
- Die Oberfläche ist in Rune geschrieben, die Dienstlogik in Rust 2024
  (`docs/LAUNCHER_PLAN.md:9`, `launcher/Cargo.toml:3-4`).
- Das Launcher-Paket enthält nur den Launcher; Engine, HD-Pakete, Pipeline,
  Werkzeuge, Modelle und ffmpeg werden als separate Komponenten bei Bedarf
  nachgeladen (`docs/LAUNCHER_PLAN.md:19`,
  `launcher/src/services/components.rs:1-2`).
- Der Launcher-Code verbietet unsicheren Rust-Code mit `#![forbid(unsafe_code)]`
  (`launcher/src/lib.rs:1`, `launcher/src/main.rs:1`,
  `launcher/src/bin/update_helper.rs:1`).

## Architektur und Datenfluss

- Die Bibliothekswurzel exportiert nur `platform` und `services`
  (`launcher/src/lib.rs:3-4`). Die GUI-Binary `comi-hd-launcher` bindet
  zusätzlich `app`, `screens` und `theme` als private Module ein
  (`launcher/src/main.rs:12-16`).
- `main.rs` wählt zwischen GUI, `--selftest`, `--headless` (PNG-Render) und
  `--dump-tree` (deterministischer Elementbaum-Dump) (`launcher/src/main.rs:72-153`,
  `launcher/src/main.rs:155-157`).
- Der GUI-Start baut einen Rune-`AppSpec` mit Titel `COMI HD Launcher`, Fonts,
  Poll-Hook und dem View `app::view` und übergibt `app::on_window_geometry` als
  Geometrie-Callback (`launcher/src/main.rs:40-46`, `launcher/src/main.rs:341-348`).
- Der sichtbare Rahmen besteht aus Kopfzeile, Navigationsreitern, Zurück-Knopf
  (außer auf `Home`) und dem aktuellen Screen; kompakte Abstände gelten unter
  700 Punkten Breite (`launcher/src/app.rs:1123-1185`,
  `launcher/src/app.rs:1208-1249`).
- Dienste sind in Schichten getrennt: Manifeste/JSON/State als Grundlage,
  Download/Archiv/Lock als sichere E/A, darauf Installation, Patchkette,
  Packprüfung, Engine, Kataloge, Update/Rollback, Full-Upscaler-Bridge,
  Video-Download und Report (`launcher/src/services/mod.rs:1-18`,
  `reports/launcher/phase2-services.md:8-21`, `reports/launcher/phase2-patch.md:12-56`).
- Der Express-Installationsfluss validiert zuerst Spielordner und Lock, lädt Engine
  und HD-Pakete, wendet Patches an, prüft das Pack und schreibt erst danach State
  und `scummvm.ini` atomar (`launcher/src/services/install.rs:435-444`,
  `launcher/src/services/install.rs:649-653`,
  `reports/launcher/phase32-bericht.md:14-32`).
- Der Full-Upscaler spricht die bestehende Python-Pipeline über
  `setup_wizard/bridge.py` mit Argumentliste und JSON-Zeilen an; kein
  Shell-String, ein Maschinen-Lock und Storno nur für den eigenen Prozessbaum
  (`launcher/src/services/pipeline.rs:1-3`,
  `launcher/src/services/pipeline.rs:871-884`, `reports/launcher/phase62-report.md:7-21`,
  `reports/launcher/phase63-report.md:7-14`).

## Screens

`Page` hat zehn Varianten in `Page::ALL`; jede hat ID, Titel und Navigations-Key
(`launcher/src/app.rs:9-36`, `launcher/src/app.rs:56-100`). `screens::screen` wählt
den Builder je Seite (`launcher/src/screens.rs:268-279`). Die sechs Zustände
`empty`, `running`, `error`, `success`, `disabled` und `aborted` sind als `Stage`
modelliert (`launcher/src/app.rs:103-159`).

| Page | ID / Titel | Inhalt und Beleg |
| --- | --- | --- |
| `Home` | `home` / "Übersicht" | Startseite mit Hero, Spielen-Knopf (`play-button`) und Statuskarte (`launcher/src/screens.rs:690-767`). |
| `Setup` | `setup` / "Einrichtung" | Express-Installation: Spielordner wählen, Engine, HD-Paket, Pack prüfen (`launcher/src/screens.rs:34-56`). |
| `Packs` | `packs` / "HD-Pakete" | Basis-Paket, Patches, Bausteine und SHA256SUMS-Prüfung (`launcher/src/screens.rs:58-80`). |
| `Upscaler` | `upscaler` / "Upscaler" | Full-Lauf mit 13 Schritten, Options-/Vorflugkarte, Fortschritt, Log und Starten/Abbrechen/Wiederaufnehmen (`launcher/src/screens.rs:1342-1729`). |
| `Extras` | `extras` / "Extras" | 4K-Videos von archive.org mit Liste, Auswahl, Status und Download; Musik-Import und eigene HD-Pakete (`launcher/src/screens.rs:1760-2066`). |
| `Settings` | `settings` / "Einstellungen" | HD-Grafik, CD-Musik und HD-Pfad; dient auch als Spec-Fallback für `Home` (`launcher/src/screens.rs:130-152`, `launcher/src/screens.rs:253-266`). |
| `Update` | `update` / "Update" | Update-Prüfung, Dateihashes, Tausch mit Rollback und Liste früherer stabiler Versionen (`launcher/src/screens.rs:154-176`, `launcher/src/screens.rs:304-390`, `launcher/src/screens.rs:2068-2147`). |
| `Logs` | `logs` / "Logs" | Logs sammeln, redigieren, ZIP-Report und Issue-URL (`launcher/src/screens.rs:226-251`, `launcher/src/screens.rs:790-873`). |
| `Versions` | `versions` / "Versionen" | HD-Versionen mit Datum, Notizen, Bausteinen, Größe und Rezept (`launcher/src/screens.rs:178-200`, `launcher/src/screens.rs:962-1022`). |
| `Engine` | `engine` / "Engine" | Engine-Builds mit Datum, Notizen, Plattform und Dateihashes; nutzt den echten Katalog und `switch_engine` (`launcher/src/screens.rs:202-224`, `launcher/src/screens.rs:1212-1287`). |

- Allgemeine Seite-Screens nutzen `ScreenSpec` mit Texten je Zustand, vier
  Schritten, zehn Demo-Logzeilen und zwei Detailpaaren; `action-button` schaltet
  den Demo-Zustand per `primary_action` auf `running` bzw. bei `error`/`empty`
  auf `running` (`launcher/src/screens.rs:8-32`, `launcher/src/screens.rs:445-476`,
  `launcher/src/screens.rs:612-688`).
- Die Views `logs`, `versions`, `update` und `engine` haben eigene Builder; `engine`,
  `upscaler` und `extras` sind an echte Dienste verdrahtet, die übrigen Screens
  bleiben Demo-Ansichten (`launcher/src/screens.rs:268-279`,
  `launcher/src/app.rs:188-321`, `launcher/src/app.rs:811-903`,
  `launcher/src/app.rs:367-584`).
- Der Upscaler-Screen zeigt Optionen und Vorflug (`upscaler-options-card`),
  Step-Fortschritt (`upscaler-steps-scroll`), Log (`upscaler-log-scroll`) sowie
  Start/Abbrechen/Wiederaufnehmen; Kaggle bleibt im Standardpfad versteckt
  (`launcher/src/screens.rs:1342-1729`,
  `reports/launcher/phase63-report.md:16-17`).
- Der Extras-Screen zeigt die Video-Liste mit Größe, Auflösung, Auswahl und
  Status, Fortschritt (`video-progress`), Fehler-/Erfolgskarte, SD-Hinweis und
  die Buttons `extras-download-button` und `extras-refresh-button`
  (`launcher/src/screens.rs:1760-2066`, `launcher/src/app.rs:971-986`,
  `reports/launcher/phase71-report.md:60-71`).
- Die Reiter `Logs`, `Versions` und `Engine` werden auf anderen Seiten ausgeblendet
  und nur auf der jeweils aktiven Seite gezeigt (`launcher/src/app.rs:1208-1219`).

## Module

`launcher/src/services/mod.rs:1-18` exportiert 18 Module:

| Modul | Aufgabe | Beleg |
| --- | --- | --- |
| `archive` | Sichere ZIP-/tar.gz-Extraktion mit Pfad-, Symlink-, Doppel- und Größenschutz; Umbenennung erst nach Erfolg. | `launcher/src/services/archive.rs:1-2`, `launcher/src/services/archive.rs:12`, `launcher/src/services/archive.rs:149`, `launcher/src/services/archive.rs:260`, `reports/launcher/phase2-archive.md:8-16` |
| `catalog` | HD-Versionskatalog `hd_versions.json`, Offline-Cache, Delta-Rechnung und Versionswechsel mit Staging/Rollback. | `launcher/src/services/catalog.rs:1-39`, `launcher/src/services/catalog.rs:436-481`, `launcher/src/services/catalog.rs:794-809`, `launcher/src/services/catalog.rs:1048-1066` |
| `components` | On-Demand-Komponenten: Bedarf je Feature, Pipeline-Komponentenmanifest, versionierter Cache, SHA-256-Prüfung, Status und Reparatur. | `launcher/src/services/components.rs:1-2`, `launcher/src/services/components.rs:12-92`, `launcher/src/services/components.rs:126-284`, `launcher/src/services/components.rs:385-458`, `launcher/src/services/components.rs:595-714`, `reports/launcher/phase61-report.md:10-38` |
| `download` | Download mit Größenkontrolle, SHA-256, `.part`-Resume und Retry; Ziel entsteht erst nach Prüfung. | `launcher/src/services/download.rs:1-4`, `launcher/src/services/download.rs:189`, `reports/launcher/phase2-download.md:8-20` |
| `engine` | `scummvm.ini` (`[comi]`) lesen/schreiben, Engine starten, Status/Exit/Log und Prozessbaum beenden. | `launcher/src/services/engine.rs:1-2`, `launcher/src/services/engine.rs:210-232`, `launcher/src/services/engine.rs:307`, `launcher/src/services/engine.rs:398` |
| `engine_versions` | Engine-Katalog `engine_versions.json`, Dateihash-Plan und dateiweises Engine-Update mit Rollback. | `launcher/src/services/engine_versions.rs:1-48`, `launcher/src/services/engine_versions.rs:584`, `launcher/src/services/engine_versions.rs:768-786` |
| `game` | Spielerkennung: Pflichtdateiliste, Validierung, Steam-/GOG-Kandidaten und Pfadnormalisierung. | `launcher/src/services/game.rs:1-13`, `launcher/src/services/game.rs:24-128` |
| `install` | Express-Installation: Spielordner prüfen, Engine und HD-Pakete laden, Pack prüfen, State und INI schreiben. | `launcher/src/services/install.rs:1-2`, `launcher/src/services/install.rs:50-81`, `launcher/src/services/install.rs:435-444`, `launcher/src/services/install.rs:649-653` |
| `json` | Eigener kleiner JSON-Leser/Schreiber ohne zusätzliche Abhängigkeit für Serde. | `launcher/src/services/json.rs:1`, `reports/launcher/phase2-services.md:10-14` |
| `lock` | Lock-Datei pro Arbeitsordner mit Stale-Erkennung und Freigabe beim Drop. | `launcher/src/services/lock.rs:1`, `launcher/src/services/lock.rs:9-54`, `reports/launcher/phase2-archive.md:17-21` |
| `manifest` | Parser für `release.json` und `hd_packages.json` mit Schemaversion und Pflichtfeldern. | `launcher/src/services/manifest.rs:1-11`, `launcher/src/services/manifest.rs:229`, `launcher/src/services/manifest.rs:321` |
| `packcheck` | `hd.json` bauen/lesen, Bausteine zählen/prüfen, BYOD-Ordner akzeptieren und Pack gegen Verzeichnis validieren. | `reports/launcher/phase2-patch.md:36-53` |
| `patch` | Patch-Manifest lesen, Paket-SHA prüfen, Patchkette idempotent per `.patches` anwenden und bei Fehler zurückrollen. | `reports/launcher/phase2-patch.md:12-34` |
| `pipeline` | Full-Upscaler-Bridge: Config-Abbild, JSON-Zeilen-Events, Vorflug, Kindprozess mit Argumentliste, Lock, Abbruch nur des eigenen Prozessbaums, Wiederaufnahme und Ergebnisablage. | `launcher/src/services/pipeline.rs:1-3`, `launcher/src/services/pipeline.rs:14-33`, `launcher/src/services/pipeline.rs:285`, `launcher/src/services/pipeline.rs:692`, `launcher/src/services/pipeline.rs:871-884`, `launcher/src/services/pipeline.rs:950`, `launcher/src/services/pipeline.rs:1137`, `launcher/src/services/pipeline.rs:1229-1252`, `reports/launcher/phase63-report.md:7-14` |
| `report` | Logquellen sammeln, Benutzer/Home/UNC redigieren, ZIP-Report (64 KiB je Log, 512 KiB ZIP) und Issue-URL bauen. | `launcher/src/services/report.rs:1-5`, `launcher/src/services/report.rs:15-19`, `launcher/src/services/report.rs:419-437`, `launcher/src/services/report.rs:533` |
| `state` | Versionierter State `comi-hd-state.json` (Schema 1), parsen, lesen und atomar schreiben; optionale Video-Statusmap und Upscaler-Ergebnisdatei. | `launcher/src/services/state.rs:1`, `launcher/src/services/state.rs:8-21`, `launcher/src/services/state.rs:52-87`, `launcher/src/services/state.rs:126-191`, `launcher/src/services/state.rs:231-260`, `launcher/src/services/state.rs:264-381` |
| `updater` | Update-Prüfung über GitHub-Redirect/API-Fallback, Self-Update-Helfer, Rollback-Liste und Rollback-Ablauf. | `launcher/src/services/updater.rs:1-12`, `launcher/src/services/updater.rs:221-227`, `launcher/src/services/updater.rs:1346-1427`, `launcher/src/services/updater.rs:1715`, `launcher/src/services/updater.rs:2330` |
| `videos` | 4K-Cutscenes von archive.org (`COMI_4k`): Metadaten holen, auf `source=original` filtern, Name `<SAN>.mp4` prüfen, resume-fähig nach `hd/videos` laden, Größe und optional MD5 prüfen. | `launcher/src/services/videos.rs:1-6`, `launcher/src/services/videos.rs:17-19`, `launcher/src/services/videos.rs:40-49`, `launcher/src/services/videos.rs:136-179`, `launcher/src/services/videos.rs:315-413`, `launcher/src/services/videos.rs:428`, `reports/launcher/phase71-report.md:10-35` |

## State und Pfade

- `comi-hd-state.json` hat Schema 1 und speichert `launcher_version`,
  `engine_version`, `engine_file_hashes`, `hd_version`, `hd_path`, `components`,
  `patches` und `official_build` (`launcher/src/services/state.rs:8-21`,
  `launcher/src/services/state.rs:52-87`, `launcher/src/services/state.rs:201-228`).
  Alte States ohne neue Felder sind lesbar (`reports/launcher/phase55-report.md:12-18`,
  `reports/launcher/phase51-report.md:24-25`).
- Das optionale Feld `videos` (`Dateiname -> geladen|vorhanden`) wird als
  State-Teil gelesen und geschrieben; fehlend/`null` gilt als leere Map, Schema
  und bestehende Felder bleiben erhalten (`launcher/src/services/state.rs:126-191`,
  `reports/launcher/phase71-report.md:37-42`).
- Das Upscaler-Ergebnis liegt als eigene atomar geschriebene Datei
  `comi-hd-upscaler.json` neben `comi-hd-state.json`
  (`launcher/src/services/state.rs:264-381`, `reports/launcher/phase63-report.md:15`).
- Geschrieben wird atomar über eine Nachbar-`.tmp`-Datei mit `sync_all` und
  anschließendem Rename (`launcher/src/services/state.rs:231-260`).
- Der Installations-Lock und der Engine-Start-Lock verwenden denselben Pfad
  `<state>.lock` (`launcher/src/services/install.rs:443-444`,
  `launcher/src/services/engine.rs:220-222`,
  `reports/launcher/phase33-engine.md:30-34`).
- Die Fenstergröße liegt in `window.txt` unter
  `$XDG_CONFIG_HOME/comi-hd-launcher` oder `$HOME/.config/comi-hd-launcher`;
  erlaubt sind 420..8192 × 320..8192 Punkte (`launcher/src/app.rs:1045-1076`).
- Katalog-Caches heißen `hd_versions.json` bzw. `engine_versions.json` im
  Cache-Ordner (`launcher/src/services/catalog.rs:57`,
  `launcher/src/services/catalog.rs:480-481`,
  `launcher/src/services/engine_versions.rs:67`,
  `launcher/src/services/engine_versions.rs:377-378`).
- Self-Update-Staging liegt unter `.comi-update`, das Ergebnis unter
  `.comi-update-result.json`; Rollback-Staging unter `.comi-rollback`
  (`launcher/src/services/updater.rs:1073-1074`,
  `launcher/src/services/updater.rs:1577`). Der nächste Launcher-Start liest und
  räumt das Update-Ergebnis auf und zeigt den Hinweis im Update-Reiter
  (`launcher/src/app.rs:1038-1043`, `launcher/src/app.rs:1173-1184`).
- `scummvm.ini` wird zeilenweise erhalten; nur `hd_enabled`, `hd_path` und
  `hq_music` in `[comi]` werden ersetzt oder ergänzt, fremde Sektionen bleiben
  (`launcher/src/services/engine.rs:107-199`,
  `reports/launcher/phase33-engine.md:15-19`).
- Engine-Log und Statusdatei sind Felder von `EngineRequest` und werden vom
  Aufrufer festgelegt; die Engine-Binary wird mit `--config`, `--path`, Extras und
  `comi` gestartet (`launcher/src/services/engine.rs:210-232`,
  `launcher/src/services/engine.rs:307-326`).
- Der Update-Helfer liegt als eigenes Binary `launcher/src/bin/update_helper.rs`
  bei, wartet auf das Ende des Launchers, sichert die alte Binary unter
  `.comi-update/launcher.backup`, tauscht atomar, prüft SHA-256 und schreibt ein
  JSON-Ergebnis (`launcher/src/bin/update_helper.rs:3-18`,
  `reports/launcher/phase52-report.md:15-21`).

## On-Demand-Komponenten

- Es gibt sechs Komponenten: `engine`, `hd-express`, `full-pipeline`,
  `alpha-bleed`, `ffmpeg`, `videos`; sechs Features (`base-engine`,
  `express-hd`, `full-pipeline`, `alpha-bleed`, `music-ffmpeg`, `videos`) ordnen
  ihnen ihren Bedarf zu (`launcher/src/services/components.rs:12-92`).
- Das Pipeline-Komponentenmanifest `setup_wizard/pipeline_components.json`
  (Schema 1) führt zehn Einträge (u. a. `pipeline-python`, `pipeline-code`,
  `nutcracker`, `realesrgan-ncnn-vulkan`, Modelle, `torch`, `ffmpeg`,
  optionales `kaggle-cli`); unvollständige Pflichteinträge werden nicht
  installiert (`setup_wizard/pipeline_components.json:1-10`,
  `launcher/src/services/components.rs:126-284`,
  `launcher/src/services/components.rs:595-714`,
  `reports/launcher/phase61-report.md:10-48`).
- Keine Komponente liegt im Launcher-Binary oder Release; der Launcher-Ordner
  enthält keine Python-, Modell- oder Werkzeugdateien (`launcher/src/services/components.rs:1-2`,
  `reports/launcher/phase2-components.md:35-36`).
- Der Cache-Pfad ist `<cache>/<target_dir|component>/<version>/<datei>`
  (`launcher/src/services/components.rs:108-124`,
  `launcher/src/services/components.rs:322-328`). Als Cache-Basis dient je nach
  OS `LOCALAPPDATA/comi-hd-launcher/cache`,
  `~/Library/Caches/comi-hd-launcher` oder
  `XDG_CACHE_HOME/comi-hd-launcher` bzw. `~/.cache/comi-hd-launcher`
  (`launcher/src/services/components.rs:305-320`).
- `status` unterscheidet `present`, `missing`, `corrupt` (Größe oder SHA-256
  falsch) und `outdated` (andere Version im Cache)
  (`launcher/src/services/components.rs:287-303`,
  `launcher/src/services/components.rs:330-358`,
  `reports/launcher/phase2-components.md:12-20`).
- `ensure_feature` lädt nur fehlende, korrupte oder veraltete Komponenten über
  einen injizierten Fetcher, prüft Größe und SHA-256 selbst und benennt erst
  danach in den Cache um (`launcher/src/services/components.rs:385-458`,
  `reports/launcher/phase2-components.md:17-20`).
- `usage_bytes` und `status_report` liefern Belegung und Status je Komponente
  (`launcher/src/services/components.rs:360-366`,
  `launcher/src/services/components.rs:460-472`).
- Ohne Netz sind nur bereits installierte Komponenten nutzbar; der Plan verlangt
  klare Anzeige und Retry (`docs/LAUNCHER_PLAN.md:484`,
  `reports/launcher/phase2-components.md:32-33`).

## Bauen und Testen über `launcher/cargo.sh`

- `launcher/cargo.sh` ist der einzige Aufrufweg für Launcher-Builds; der Grund ist
  das OOM-Risiko paralleler Rune-Builds auf dem Host
  (`launcher/cargo.sh:2-5`, `reports/launcher/build-lock.md:3-22`).
- Der Wrapper serialisiert Läufe per `flock` auf
  `$COMI_BUILD_LOCK` (Standard `/opt/data/projects/comi-hd/autopilot/build.lock`),
  nutzt `CARGO_TARGET_DIR=/opt/data/cache/rune-target-launcher`,
  `CARGO_BUILD_JOBS=1`, `CARGO_PROFILE_DEV_DEBUG=0`,
  `CARGO_PROFILE_TEST_DEBUG=0`, `CARGO_INCREMENTAL=0` und setzt
  `VK_ICD_FILENAMES` standardmäßig auf die SwiftShader-ICD
  (`launcher/cargo.sh:7-27`).
- Übliche Kommandos sind `./launcher/cargo.sh check`,
  `./launcher/cargo.sh test --bin comi-hd-launcher`,
  `./launcher/cargo.sh run -- --selftest`,
  `./launcher/cargo.sh run -- --headless --page <id> --state <id> --size WxH --out <png>`,
  `./launcher/cargo.sh run -- --dump-tree --page <id> --state <id>` sowie
  `./launcher/cargo.sh test --test <suite>` (`reports/launcher/build-lock.md:25-27`,
  `reports/launcher/phase55-report.md:81-93`,
  `launcher/src/main.rs:155-157`).
- Die Integrationstest-Suiten unter `launcher/tests/` heißen unter anderem
  `smoke`, `snapshots`, `version_catalog`, `engine_versions`,
  `engine_rollback`, `update_check`, `update_apply`, `update_rollback`,
  `catalog_freshness`, `versions_sicht`, `pipeline_components`, `upscaler` und
  `videos` (`reports/launcher/phase55-report.md:81-93`,
  `reports/launcher/phase54-report.md:55-68`,
  `reports/launcher/phase61-report.md:52-58`,
  `reports/launcher/phase63-report.md:22-33`,
  `reports/launcher/phase71-report.md:80-110`).
- Selftest prüft Elementknoten (`nav-home`, `nav-setup`, `nav-settings`,
  `play-button`) und die Report-Redaktion (`launcher/src/main.rs:159-189`).
- Headless benötigt eine Vulkan-ICD; in Umgebungen ohne System-ICD setzt die
  Binary per Re-Exec `VK_ICD_FILENAMES` auf SwiftShader oder Lavapipe, sofern
  vorhanden (`launcher/src/main.rs:191-227`, `launcher/cargo.sh:18`).
- Builder-Nachweis in dieser Lane: `launcher/cargo.sh check` Exit 0;
  `launcher/cargo.sh test` Exit 0 mit 243 bestandenen Tests (82 Lib-Unit-Tests,
  93 Bin-Unit-Tests, 5 `catalog_freshness`, 4 `engine_rollback`,
  3 `engine_versions`, 6 `pipeline_components`, 4 `smoke`, 1 `snapshots`,
  11 `update_apply`, 8 `update_check`, 6 `update_rollback`, 8 `upscaler`,
  4 `version_catalog`, 1 `versions_sicht`, 7 `videos`; 0 fehlgeschlagen).
  Headless-Tests liefen mit der vorhandenen SwiftShader-ICD per
  `VK_ICD_FILENAMES`/`LD_LIBRARY_PATH`; das im Sparse-Worktree fehlende
  `LICENSES/` wurde per `git sparse-checkout add LICENSES` materialisiert
  (`reports/launcher/phase71-report.md:137-153`).

## Rune-Pin und Plattform-Spike

- Rune ist auf den Commit `10bb7a6ce9b1091a23865652ffe6fefdb19ce8fd` gepinnt;
  der Pin steht in `launcher/RUNE_REV` und im Git-Konstrukt in
  `launcher/Cargo.toml` (`launcher/RUNE_REV:1`, `launcher/Cargo.toml:12`,
  `reports/launcher/phase0-rune-spike.md:3-8`).
- Alle vier `[patch.crates-io]`-Einträge `wgpu`, `wgpu-hal`, `naga` und
  `parley_engine` zeigen auf denselben Rune-Commit
  (`launcher/Cargo.toml:16-20`, `reports/launcher/phase0-rune-spike.md:6`).
- Die Rune-Features sind auf `embedded-fonts` und `json` beschränkt
  (`launcher/Cargo.toml:12`, `reports/launcher/phase0-rune-spike.md:8`); volle
  Default-Features bzw. `devtools` führten auf dem Host zu OOM
  (`reports/launcher/phase0-rune-spike.md:32`).
- Die Rust-Toolchain ist `stable` mit Profil `minimal`
  (`launcher/rust-toolchain.toml:1-3`); Phase 0 maß `rustc 1.100.1`
  (`reports/launcher/phase0-rune-spike.md:7`).

### Plattform-Spike

- Der Headless-Weg nutzt `Gpu::headless()`, `Renderer::new`, `Offscreen::new`,
  `Renderer::render_runtime_to_offscreen`, `Offscreen::read` und
  `render::write_png` (`reports/launcher/phase0-rune-spike.md:12`,
  `launcher/src/main.rs:229-257`).
- Runes `HeadlessStepper` wurde bewusst nicht genutzt: im gepinnten Rev liefert
  die Kombination `debug_assertions + json` ohne `devtools/test` einen Stub, und
  `devtools` führte zu OOM (`reports/launcher/phase0-rune-spike.md:13`).
- Der Elementbaum kommt aus `Runtime::elements()`; `tree_json` ist in diesem Rev
  `pub(crate)`, daher druckt die CLI `index / role / path / rect / key / label /
  text` je Element (`reports/launcher/phase0-rune-spike.md:14`,
  `launcher/src/main.rs:267-338`).
- Phase 0 belegte mit Exit 0: `cargo check`, `cargo test` (5 Unit-Tests plus
  Smoke-Test), `--selftest` (`selftest ok: page=home elements=5`) und
  `--headless` auf `home` in 640x400 mit PNG-Signatur `89504e470d0a1a0a`
  (`reports/launcher/phase0-rune-spike.md:16-28`).
- Ohne System-Vulkan-ICD nutzte Phase 0 SwiftShader per Re-Exec mit
  `VK_ICD_FILENAMES`; das ist ein Host-Workaround, keine UI-Abhängigkeit
  (`reports/launcher/phase0-rune-spike.md:32-33`,
  `launcher/src/main.rs:191-227`).
- Phase 0.3 (Ordnerdialog, Prozessstart/-baum, Tray, URL-Öffnen,
  Benachrichtigungen, Fenstericon) wurde im Spike nicht geprüft; `x11` war aus
  RAM-Gründen nicht aktiviert (`reports/launcher/phase0-rune-spike.md:35-40`).
  Als Platform-Shim existiert inzwischen `platform/mod.rs` mit Prozessgruppe,
  Signalbaum und `process_alive` (`launcher/src/platform/mod.rs:1-66`); der
  Update-Helfer hat eine eigene `process_alive`-Prüfung
  (`launcher/src/bin/update_helper.rs:75-95`). Ordnerdialog, Tray, URL-Öffnen,
  Benachrichtigungen und Fenstericon sind im Launcher-Code nicht belegt.

## Grenzen und Nicht-Ziele

- Nicht-Ziele dieser Runde: kein Android-Build von Engine oder Launcher, kein
  lokaler Full-Upscaler auf Android/iOS, keine Netzwerkfunktionen oder Downloads
  im ScummVM-Tab, keine Aufweichung der Patch-Pflicht und keine
  Monkey-Island-Dateien im Repo (`docs/LAUNCHER_PLAN.md:149-156`).
- Echte GitHub-Antworten, Redirect-Ketten und der Release-Workflow auf einem
  echten Runner sind nicht gemessen; die Tests nutzen Fixtures ohne Netz
  (`reports/launcher/phase51-report.md:90-93`,
  `reports/launcher/phase54-report.md:114-124`).
- Das echte Windows-Verhalten von gesperrter EXE und Tasklist-Prüfung ist nur
  über Test-Hooks simuliert, nicht auf Windows gefahren
  (`reports/launcher/phase52-report.md:103-105`).
- Die UI ist nur teilweise an die Dienste verdrahtet: Express-Installation,
  Update-Prüfung, Self-Update und Rollback haben fertige, getestete Dienste,
  aber die Screens `Setup`, `Packs`, `Settings`, `Logs`, `Versions` und
  `Update` lösen noch keine echten Läufe aus (`reports/launcher/phase32-bericht.md:97-100`,
  `reports/launcher/phase33-engine.md:102-108`,
  `reports/launcher/phase34-report.md:111-121`,
  `reports/launcher/phase51-report.md:82-86`,
  `reports/launcher/phase52-report.md:100-102`,
  `reports/launcher/phase53-report.md:93-95`). Die Log-Buttons sind bewusst
  no-op-Handler (`launcher/src/screens.rs:770-788`,
  `launcher/src/screens.rs:795-800`).
- Der Upscaler-Screen ist verdrahtet: Start/Wiederaufnehmen prüfen den Vorflug,
  halten das Maschinen-Lock und starten `setup_wizard/bridge.py` als Argumentliste;
  Abbrechen schreibt das Storno-Sentinel und beendet nur den eigenen Prozessbaum
  (`launcher/src/app.rs:906-968`, `reports/launcher/phase63-report.md:7-14`).
  Die Tests des Upscaler-Screens nutzen einen Fake-Helfer; ein echter
  GUI-Klicklauf mit der Bridge ist nicht gemessen
  (`reports/launcher/phase63-report.md:18`, `reports/launcher/phase63-report.md:39`,
  `reports/launcher/phase71-report.md:137-153`).
- Der Extras-Screen ist verdrahtet: `extras-refresh-button` holt die
  archive.org-Liste, `extras-download-button` lädt die Auswahl nach `hd/videos`
  und schreibt den Video-Status in den State
  (`launcher/src/app.rs:971-986`, `reports/launcher/phase71-report.md:45-70`).
  Die echte archive.org-Antwort wurde nicht neu abgerufen, und ein interaktiver
  GUI-Klick wurde nicht ausgeführt (`reports/launcher/phase71-report.md:127-133`).
- Der Engine-Tab ist verdrahtet: er lädt den echten Katalog aus Cache,
  Installations- oder Arbeitsordner, liest die installierte Version aus dem State
  und ruft beim Klick `switch_engine` (`launcher/src/app.rs:188-321`,
  `launcher/src/app.rs:294-319`, `reports/launcher/phase55-report.md:25-48`).
- Der Produktionskatalog `engine_versions.json` wird nicht erzeugt; fehlt er,
  meldet die UI `engine catalog: no engine_versions.json found`
  (`reports/launcher/phase55-report.md:104-108`).
- Der interaktive GUI-Klickpfad des Engine-Tabs und ein echter GUI-Lauf sind nicht
  getestet; belegt sind Service-, Fixture- und Elementbaumtests
  (`reports/launcher/phase55-report.md:109-112`).
- Headless-Smoke-/Snapshot-Tests können in Umgebungen ohne Vulkan-Adapter mit
  `no GPU adapter` fehlschlagen (`reports/launcher/phase53-report.md:88-92`,
  `reports/launcher/phase55-report.md:95-100`).
- `build/build-all.sh native` braucht Systempakete wie `libpng-dev` und scheitert
  ohne Root am Paketlisten-Lock; Zeile 94 ruft zudem `error` statt `err`
  (`reports/launcher/phase4-pruef.md:36-49`).
- Release-Signierung (Windows-Codesignatur, macOS-Notarisierung) ist nicht
  eingerichtet und ändert die Systemwarnungen nicht
  (`docs/LAUNCHER_PLAN.md:481`).
- Der HD-Tab in ScummVM hat keine Netzwerk- oder Downloadfunktionen; Schalter und
  lokale Prüfung liegen in `scummvm/fork/engines/scumm/hd_settings.*`
  (`reports/launcher/phase4-hd-settings.md:5-18`,
  `reports/launcher/phase4-hd-tab.md:5-24`).
