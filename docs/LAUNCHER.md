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
  700 Punkten Breite (`launcher/src/app.rs:2046-2108`,
  `launcher/src/app.rs:2135-2176`).
- Dienste sind in Schichten getrennt: Manifeste/JSON/State als Grundlage,
  Download/Archiv/Lock als sichere E/A, darauf Installation, Patchkette,
  Packprüfung, Engine, Kataloge, Update/Rollback, Full-Upscaler-Bridge,
  Video-Download, Musik-Import, Log-Vorschau, Selbstbau-Dienst, Fähigkeitsmatrix
  und Report (`launcher/src/services/mod.rs:1-22`,
  `reports/launcher/phase2-services.md:8-21`, `reports/launcher/phase2-patch.md:12-56`).
- Die Log-Vorschau (`launcher/src/services/logpreview.rs:1-4`) liefert die vier
  Logquellen aus `report::log_sources` (`launcher/src/services/report.rs:65-75`)
  redigiert und gedeckelt als Anzeige-Einträge: `LogState` (`Present`, `Missing`,
  `Skipped`, `launcher/src/services/logpreview.rs:9`), `LogView`
  (`launcher/src/services/logpreview.rs:16`) und `preview_logs`
  (`launcher/src/services/logpreview.rs:27`) nutzen die vorhandene Redaktion und
  Kürzung aus `report.rs` mit demselben Deckel `MAX_LOG_BYTES`
  (`launcher/src/services/report.rs:15`, 64 KiB); es entsteht kein ZIP und keine
  Systeminfo. Die Logs-Seite (`logs()`, `launcher/src/screens.rs:1281`) rendert
  je der vier Quellen den Eintrag aus `state.report.logs` über
  `log_preview_window` (`launcher/src/screens.rs:669`, Aufrufe
  `launcher/src/screens.rs:1327` und `launcher/src/screens.rs:1393`); berechnet
  wird die Vorschau einmal beim Aufbau des States durch `refresh_log_preview`
  (`launcher/src/app.rs:1009`). Der statische `LOGS`-Block
  (`launcher/src/screens.rs:227-252`) und `log_window`
  (`launcher/src/screens.rs:627-658`) bleiben für die übrigen Screens bestehen.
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
(`launcher/src/app.rs:11-117`). `Page::available_on` und `Page::all_for` filtern
die Seiten je Plattform (`launcher/src/app.rs:39-53`). `screens::screen` wählt
den Builder je Seite; `screen_for` blendet nicht verfügbare Seiten als
Hinweisscreen aus (`launcher/src/screens.rs:295-323`). Die sechs Zustände
`empty`, `running`, `error`, `success`, `disabled` und `aborted` sind als `Stage`
modelliert (`launcher/src/app.rs:121-176`).

| Page | ID / Titel | Inhalt und Beleg |
| --- | --- | --- |
| `Home` | `home` / "Übersicht" | Startseite mit Hero, Spielen-Knopf (`play-button`) und Statuskarte (`launcher/src/screens.rs:964-1055`). |
| `Setup` | `setup` / "Einrichtung" | Optionale BYOD-Karte (`byod-card`) und Express-Installation (`setup-express-button`, `setup-express-status`) sind an den Screen verdrahtet (`launcher/src/screens.rs:808-967`, `launcher/src/screens.rs:1013-1095`, `launcher/src/app.rs:2224-2234`; Test `express_action_installs_fixture_and_writes_report_and_state` in `launcher/tests/express_setup.rs:308`). |
| `Packs` | `packs` / "HD-Pakete" | Basis-Paket, Patches, Bausteine und SHA256SUMS-Prüfung; Reparaturknopf an `repair_all` verdrahtet, der primäre `action-button` bleibt Demo (`launcher/src/screens.rs:59-81`, `launcher/src/screens.rs:1231-1235`, `launcher/src/app.rs:1199-1237`). |
| `Upscaler` | `upscaler` / "Upscaler" | Full-Lauf mit 13 Schritten, Options-/Vorflugkarte, Fortschritt, Log und Starten/Abbrechen/Wiederaufnehmen (`launcher/src/screens.rs:1878-2265`); Vorflug prüft OS/Architektur, GPU/Vulkan, RAM, Plattenplatz und Komponenten und setzt bei Fehlern `express_offered` (`launcher/src/services/pipeline.rs:640-648`, `launcher/src/services/pipeline.rs:695-720`, `launcher/src/services/pipeline.rs:794-799`). |
| `Extras` | `extras` / "Extras" | 4K-Videos von archive.org mit Liste, Auswahl, Status und Download; Musik-Import mit OST-Pfad, Abdeckung, Status und ffmpeg on demand; Hilfe/Info-Karte (`help-info`) in beiden Layouts (`launcher/src/screens.rs:2296-2771`, `launcher/src/screens.rs:2453-2561`, `launcher/src/screens.rs:2563-2616`). |
| `Settings` | `settings` / "Einstellungen" | HD-Grafik, CD-Musik und HD-Pfad; dient auch als Spec-Fallback für `Home`; der primäre Ablauf bleibt Demo (`launcher/src/screens.rs:131-153`, `launcher/src/screens.rs:254-267`, `launcher/src/screens.rs:1117-1118`). |
| `Update` | `update` / "Update" | Update-Prüfung, Dateihashes, Tausch mit Rollback und Liste früherer stabiler Versionen; Prüfung, Notizen-Link und Rollback sind verdrahtet (`launcher/src/screens.rs:155-177`, `launcher/src/screens.rs:2810-2815`, `launcher/src/screens.rs:2840-2853`, `launcher/src/app.rs:2083-2293`). |
| `Logs` | `logs` / "Logs" | Logs sammeln, redigieren, ZIP-Report, Issue-URL und gedeckelte Vorschau der vier Logquellen (`launcher/src/screens.rs:227-252`, `launcher/src/screens.rs:1295-1408`, `launcher/src/screens.rs:667`). |
| `Versions` | `versions` / "Versionen" | HD-Versionen mit Datum, Notizen, Bausteinen, Größe und Rezept aus dem echten `hd_versions.json`-Katalog (`launcher/src/app.rs:543-613`, `launcher/src/screens.rs:1661-1763`); der Wechselknopf `version-switch-button` ruft `hd_switch_action` auf, das nach Bestätigung `catalog::switch_version` ausführt (`launcher/src/screens.rs:2103-2124`, `launcher/src/app.rs:1016-1087`; Tests `hd_switch_action_without_target_or_confirmation_sets_error_and_never_loads` in `launcher/tests/versions_hd.rs:278` und `switch_report_and_error_are_visible_on_versions_screen` in `launcher/tests/versions_hd.rs:313`). |
| `Engine` | `engine` / "Engine" | Engine-Builds mit Datum, Notizen, Plattform und Dateihashes; lädt den echten `engine_versions.json`-Katalog aus Cache, Installations- oder Arbeitsordner und nutzt `switch_engine` (`launcher/src/screens.rs:203-225`, `launcher/src/app.rs:213-230`, `launcher/src/app.rs:291-332`, `launcher/src/app.rs:486-512`, `launcher/src/screens.rs:1560-1665`). |

- Allgemeine Seite-Screens nutzen `ScreenSpec` mit Texten je Zustand, vier
  Schritten, zehn Demo-Logzeilen und zwei Detailpaaren; `action-button` schaltet
  den Demo-Zustand per `primary_action` auf `running` bzw. bei `error`/`empty`
  auf `running` (`launcher/src/screens.rs:9-33`, `launcher/src/screens.rs:499-540`,
  `launcher/src/screens.rs:878-962`).
- Die Views `logs`, `versions`, `update`, `engine` und `build` haben eigene
  Builder; an echte Dienste verdrahtet sind die Logs-Seite (Report/Issue), der
  Engine-Tab (`switch_engine`), der Build-Screen (`build-preflight-button`,
  `build-start-button`, `build-cancel-button`), die Versionsseite mit echtem
  HD-Katalog und `version-switch-button`, Upscaler, Extras, Setup mit BYOD-Prüfung
  und Express-Installation, der Packs-Reparaturknopf,
  Update-Prüfung/Notizen-Link/Rollback und der Spielen-Knopf auf `Home`; die
  primären `action-button`-Abläufe von `Setup`, `Packs` und `Settings`
  bleiben Demo-Ansichten
  (`launcher/src/screens.rs:295-323`, `launcher/src/app.rs:2693-2860`,
  `launcher/src/app.rs:1459-1480`, `launcher/src/app.rs:1933-1939`,
  `launcher/src/app.rs:2224-2234`, `launcher/src/app.rs:1091-1095`).
- Der Upscaler-Screen zeigt Optionen und Vorflug (`upscaler-options-card`),
  Step-Fortschritt (`upscaler-steps-scroll`), Log (`upscaler-log-scroll`) sowie
  Start/Abbrechen/Wiederaufnehmen; Kaggle bleibt im Standardpfad versteckt
  (`launcher/src/screens.rs:1878-2265`,
  `reports/launcher/phase63-report.md:16-17`).
- Der Vorflug listet Betriebssystem/Architektur gegen `linux-x64`,
  `windows-x64` und `macos-arm64`, außerdem GPU/Vulkan, RAM, Plattenplatz und
  fehlende Komponenten; die Plattform stammt aus `Platform::host().id()`
  (`launcher/src/services/pipeline.rs:640-648`,
  `launcher/src/services/pipeline.rs:695-720`,
  `launcher/src/services/pipeline.rs:883-896`). Bei Fehlern setzt
  `PreflightReport::express_offered` auf `true` und `message()` ergänzt
  „Stattdessen Express anbieten.“ (`launcher/src/services/pipeline.rs:672-688`,
  `launcher/src/services/pipeline.rs:793-799`); die Checks erscheinen in der
  Optionskarte (`launcher/src/screens.rs:1965-1989`). Die
  Express-Umschaltung selbst ist im UI nicht verdrahtet
  (`reports/launcher/vorflug-os-arch-report.md`, Abschnitt
  „Offene Punkte / Builder-Hinweise“).
- Der Extras-Screen zeigt die Video-Liste mit Größe, Auflösung, Auswahl und
  Status, Fortschritt (`video-progress`), Fehler-/Erfolgskarte, SD-Hinweis und
  die Buttons `extras-download-button` und `extras-refresh-button`; darunter
  folgt die Musik-Import-Karte (`music-card`) mit Pfadfeld, Abdeckung, Status
  und `music-import-button` (`launcher/src/screens.rs:2296-2771`,
  `launcher/src/screens.rs:2453-2561`, `launcher/src/app.rs:1637-1661`,
  `reports/launcher/phase71-report.md:60-71`,
  `reports/launcher/phase72-report.md:57-65`).
- Die Extras-Seite enthält außerdem in kompaktem und Desktop-Layout die
  Hilfe/Info-Karte (`help-info`) mit den Abschnitten `help-modes`
  (Express/Full/BYOD), `help-paths` (Saves/Logs), `help-legal` (GPL v3,
  Spieldaten und HD-Assets nicht lizenziert) und `help-contact`
  (`launcher/src/screens.rs:3187-3240`, Aufrufe
  `launcher/src/screens.rs:3332` und `launcher/src/screens.rs:3394`). Die
  i18n-UI ist vorhanden: Seitentitel und Navigation laufen über `i18n::t`
  (`launcher/src/app.rs:110-112`, `launcher/src/app.rs:3613-3636`, Katalog
  `launcher/src/i18n.rs:53-77`, `launcher/src/i18n.rs:247-252`), die Sprachwahl
  im Screen `Settings` schreibt `language` per `language-de-button` /
  `language-en-button` in den StateDoc (`launcher/src/screens.rs:1352-1368`,
  `launcher/src/app.rs:2388-2404`; Tests
  `settings_page_contains_language_buttons` in `launcher/tests/i18n.rs:288`,
  `language_actions_update_state_and_state_doc` in
  `launcher/tests/i18n.rs:309`, `page_titles_and_nav_keys_translate_for_en_and_de`
  in `launcher/tests/i18n.rs:192`). Die Texte der Hilfe/Info-Karte selbst stehen
  aber weiterhin statisch deutsch im Code: `help_info_card(compact)` nimmt keine
  Sprache entgegen und übergibt feste deutsche Zeichenketten
  (`launcher/src/screens.rs:3187-3240`, Abschnitte `:3196-3237`).
- Den Engine-Katalog `engine_versions.json` erzeugt
  `scripts/generate_release_catalog.py` aus GitHub-Releases
  (`scripts/generate_release_catalog.py:2-15`,
  `scripts/generate_release_catalog.py:300`,
  `scripts/generate_release_catalog.py:369-384`); der Release-Workflow ruft den
  Generator mit `--engine-output dist/engine_versions.json` auf
  (`.github/workflows/release.yml:212-219`). Der Engine-Screen liest den echten
  Katalog aus Cache, Installations- oder Arbeitsordner und meldet ein fehlendes
  File mit `engine catalog: no engine_versions.json found`
  (`launcher/src/app.rs:291-332`, `launcher/src/screens.rs:1655-1663`).
  Versionen ohne `files`-Manifest bleiben sichtbar, sind aber nicht auswählbar
  (`launcher/src/services/engine_versions.rs:38-40`,
  `launcher/src/services/engine_versions.rs:596-600`). Der HD-Versionsscreen
  liest dagegen den echten `hd_versions.json`-Katalog aus Cache, Installation
  oder Arbeitsordner und die installierte Version aus StateDoc oder `hd.json`,
  ohne Demo-Fallback (`launcher/src/app.rs:543-613`,
  `launcher/src/screens.rs:1661-1763`; Tests
  `production_catalog_has_nine_versions_three_selectable_six_incomplete` in
  `launcher/tests/versions_hd.rs:102` und
  `missing_catalog_shows_error_with_zero_rows` in
  `launcher/tests/versions_hd.rs:161`).
- Die Reiter `Logs`, `Versions` und `Engine` werden auf anderen Seiten ausgeblendet
  und nur auf der jeweils aktiven Seite gezeigt (`launcher/src/app.rs:2135-2145`).

## Module

`launcher/src/services/mod.rs:1-22` exportiert 22 Module:

| Modul | Aufgabe | Beleg |
| --- | --- | --- |
| `archive` | Sichere ZIP-/tar.gz-Extraktion mit Pfad-, Symlink-, Doppel- und Größenschutz; lehnt Windows-reservierte Namen (`CON`, `PRN`, `AUX`, `NUL`, `COM1`..`COM9`, `LPT1`..`LPT9`, auch mit Suffix) sowie Punkt oder Leerzeichen am Segmentende ab; Umbenennung erst nach Erfolg. | `launcher/src/services/archive.rs:1-2`, `launcher/src/services/archive.rs:12`, `launcher/src/services/archive.rs:28`, `launcher/src/services/archive.rs:38`, `launcher/src/services/archive.rs:167`, `launcher/src/services/archive.rs:278`, `launcher/src/services/archive.rs:474`, `launcher/src/services/archive.rs:501`, `reports/launcher/phase2-archive.md:8-16`, `reports/launcher/archive-reserved-report.md` |
| `build` | Selbstbau der Engine aus lokalem Repo-Ordner: Quell-/Toolchain-Vorflug, Start als eigener Prozessbaum mit Log, Lock und Abbruch, Artefaktprüfung und Rückgabe als lokale Engine-Version (`official_build=false`), ohne Schreiben in die Installation. | `launcher/src/services/build.rs:1-8`, `launcher/src/services/build.rs:191`, `launcher/src/services/build.rs:272`, `launcher/src/services/build.rs:385`, `launcher/src/services/build.rs:602`, `launcher/src/services/build.rs:758`, `reports/launcher/phase74-report.md:11-61` |
| `catalog` | HD-Versionskatalog `hd_versions.json`, Offline-Cache, Delta-Rechnung und Versionswechsel mit Staging/Rollback. | `launcher/src/services/catalog.rs:1-39`, `launcher/src/services/catalog.rs:436-481`, `launcher/src/services/catalog.rs:794-809`, `launcher/src/services/catalog.rs:1048-1066` |
| `components` | On-Demand-Komponenten: Bedarf je Feature, Pipeline-Komponentenmanifest, versionierter Cache, SHA-256-Prüfung, Status und Reparatur. | `launcher/src/services/components.rs:1-2`, `launcher/src/services/components.rs:12-92`, `launcher/src/services/components.rs:126-284`, `launcher/src/services/components.rs:385-458`, `launcher/src/services/components.rs:595-714`, `reports/launcher/phase61-report.md:10-38` |
| `download` | Download mit Plattenplatz-Prüfung vor dem Netzversuch (`check_space`), Größenkontrolle, SHA-256, `.part`-Resume und Retry; Ziel entsteht erst nach Prüfung. | `launcher/src/services/download.rs:1-4`, `launcher/src/services/download.rs:192`, `launcher/src/services/download.rs:208`, `launcher/src/services/download.rs:229`, `launcher/src/services/pipeline.rs:833`, `launcher/tests/download_space.rs:19`, `launcher/tests/download_space.rs:46`, `reports/launcher/phase2-download.md:8-20`, `reports/launcher/download-space-report.md` |
| `engine` | `scummvm.ini` (`[comi]`) lesen/schreiben, Engine starten, Status/Exit/Log und Prozessbaum beenden. | `launcher/src/services/engine.rs:1-2`, `launcher/src/services/engine.rs:210-232`, `launcher/src/services/engine.rs:307`, `launcher/src/services/engine.rs:398` |
| `engine_versions` | Engine-Katalog `engine_versions.json` (erzeugt von `scripts/generate_release_catalog.py` aus GitHub-Releases), Dateihash-Plan und dateiweises Engine-Update mit Rollback. | `launcher/src/services/engine_versions.rs:1-48`, `launcher/src/services/engine_versions.rs:584`, `launcher/src/services/engine_versions.rs:768-786`, `scripts/generate_release_catalog.py:300`, `.github/workflows/release.yml:212-219` |
| `game` | Spielerkennung: Pflichtdateiliste, Validierung, Steam-/GOG-Kandidaten und Pfadnormalisierung. | `launcher/src/services/game.rs:1-13`, `launcher/src/services/game.rs:24-128` |
| `install` | Express-Installation: Spielordner prüfen, Engine und HD-Pakete laden, Pack prüfen, State und INI schreiben. | `launcher/src/services/install.rs:1-2`, `launcher/src/services/install.rs:50-81`, `launcher/src/services/install.rs:435-444`, `launcher/src/services/install.rs:649-653` |
| `json` | Eigener kleiner JSON-Leser/Schreiber ohne zusätzliche Abhängigkeit für Serde. | `launcher/src/services/json.rs:1`, `reports/launcher/phase2-services.md:10-14` |
| `lock` | Lock-Datei pro Arbeitsordner mit Stale-Erkennung und Freigabe beim Drop. | `launcher/src/services/lock.rs:1`, `launcher/src/services/lock.rs:9-54`, `reports/launcher/phase2-archive.md:17-21` |
| `logpreview` | Logquellen redigiert und auf `max_bytes` gedeckelt als `LogView`-Anzeige-Einträge mit Zustand `Present`/`Missing`/`Skipped` liefern, ohne ZIP und ohne Systeminfo. | `launcher/src/services/logpreview.rs:1-4`, `launcher/src/services/logpreview.rs:9`, `launcher/src/services/logpreview.rs:16`, `launcher/src/services/logpreview.rs:27` |
| `manifest` | Parser für `release.json` und `hd_packages.json` mit Schemaversion und Pflichtfeldern. | `launcher/src/services/manifest.rs:1-11`, `launcher/src/services/manifest.rs:229`, `launcher/src/services/manifest.rs:321` |
| `music` | CD-Musik-Import: Cue-Map lesen, OST-Abdeckung zählen, ffmpeg über `Feature::MusicFfmpeg` on demand sicherstellen, `convert_ost.py` ohne Shell als Kindprozess starten und Ergebnis in den State schreiben. | `launcher/src/services/music.rs:1-3`, `launcher/src/services/music.rs:51`, `launcher/src/services/music.rs:69`, `launcher/src/services/music.rs:75`, `launcher/src/services/music.rs:91`, `launcher/src/services/music.rs:104`, `launcher/src/services/music.rs:126`, `launcher/src/services/music.rs:163`, `launcher/src/services/music.rs:214`, `launcher/src/services/music.rs:219`, `launcher/src/services/music.rs:239`, `reports/launcher/phase72-report.md:25-45` |
| `packcheck` | `hd.json` bauen/lesen, Bausteine zählen/prüfen, BYOD-Ordner akzeptieren und Pack gegen Verzeichnis validieren. | `reports/launcher/phase2-patch.md:36-53` |
| `patch` | Patch-Manifest lesen, Paket-SHA prüfen, Patchkette idempotent per `.patches` anwenden und bei Fehler zurückrollen. | `reports/launcher/phase2-patch.md:12-34` |
| `pipeline` | Full-Upscaler-Bridge: Config-Abbild, JSON-Zeilen-Events, Vorflug, Kindprozess mit Argumentliste, Lock, Abbruch nur des eigenen Prozessbaums, Wiederaufnahme und Ergebnisablage. | `launcher/src/services/pipeline.rs:1-3`, `launcher/src/services/pipeline.rs:14-33`, `launcher/src/services/pipeline.rs:285`, `launcher/src/services/pipeline.rs:692`, `launcher/src/services/pipeline.rs:871-884`, `launcher/src/services/pipeline.rs:950`, `launcher/src/services/pipeline.rs:1137`, `launcher/src/services/pipeline.rs:1229-1252`, `reports/launcher/phase63-report.md:7-14` |
| `platform_caps` | Fähigkeitenmatrix je Zielplattform: `Desktop`/`Android`, vier Desktop-Fähigkeiten (`full_upscaler`, `self_build`, `local_videos`, `music_conversion`), Host-Erkennung und `id`. | `launcher/src/services/platform_caps.rs:1-5`, `launcher/src/services/platform_caps.rs:9`, `launcher/src/services/platform_caps.rs:16`, `launcher/src/services/platform_caps.rs:24`, `launcher/src/services/platform_caps.rs:31`, `launcher/src/services/platform_caps.rs:40`, `launcher/src/services/platform_caps.rs:48`, `launcher/src/services/platform_caps.rs:57`, `reports/launcher/phase75-report.md:9-21` |
| `report` | Logquellen sammeln, Benutzer/Home/UNC redigieren, ZIP-Report (64 KiB je Log, 512 KiB ZIP) und Issue-URL bauen. | `launcher/src/services/report.rs:1-5`, `launcher/src/services/report.rs:15-19`, `launcher/src/services/report.rs:419-437`, `launcher/src/services/report.rs:533` |
| `state` | Versionierter State `comi-hd-state.json` (Schema 1), parsen, lesen und atomar schreiben; optionale Video-Statusmap, Musik-Feld und Upscaler-Ergebnisdatei. | `launcher/src/services/state.rs:1`, `launcher/src/services/state.rs:8-21`, `launcher/src/services/state.rs:52-87`, `launcher/src/services/state.rs:126-190`, `launcher/src/services/state.rs:193-300`, `launcher/src/services/state.rs:302-369`, `launcher/src/services/state.rs:371-490` |
| `updater` | Update-Prüfung über GitHub-Redirect/API-Fallback, Self-Update-Helfer, Rollback-Liste und Rollback-Ablauf. | `launcher/src/services/updater.rs:1-12`, `launcher/src/services/updater.rs:221-227`, `launcher/src/services/updater.rs:1346-1427`, `launcher/src/services/updater.rs:1715`, `launcher/src/services/updater.rs:2330` |
| `videos` | 4K-Cutscenes von archive.org (`COMI_4k`): Metadaten holen, auf `source=original` filtern, Name `<SAN>.mp4` prüfen, resume-fähig nach `hd/videos` laden, Größe und optional MD5 prüfen. | `launcher/src/services/videos.rs:1-6`, `launcher/src/services/videos.rs:17-19`, `launcher/src/services/videos.rs:40-49`, `launcher/src/services/videos.rs:136-179`, `launcher/src/services/videos.rs:315-413`, `launcher/src/services/videos.rs:428`, `reports/launcher/phase71-report.md:10-35` |

## State und Pfade

- `comi-hd-state.json` hat Schema 1 und speichert `launcher_version`,
  `engine_version`, `engine_file_hashes`, `hd_version`, `hd_path`, `components`,
  `patches` und `official_build` (`launcher/src/services/state.rs:8-21`,
  `launcher/src/services/state.rs:52-87`, `launcher/src/services/state.rs:310-338`).
  Alte States ohne neue Felder sind lesbar (`reports/launcher/phase55-report.md:12-18`,
  `reports/launcher/phase51-report.md:24-25`).
- Das optionale Feld `videos` (`Dateiname -> geladen|vorhanden`) wird als
  State-Teil gelesen und geschrieben; fehlend/`null` gilt als leere Map, Schema
  und bestehende Felder bleiben erhalten (`launcher/src/services/state.rs:126-190`,
  `reports/launcher/phase71-report.md:37-42`).
- Das optionale Feld `music` (`status`, `covered`, `missing`, `total`,
  `ost_dir`) wird als State-Teil gelesen und geschrieben; fehlend/`null` gilt
  als leer, Schema `1` und alle anderen Felder bleiben erhalten
  (`launcher/src/services/state.rs:193-300`,
  `reports/launcher/phase72-report.md:17-24`).
- Das Upscaler-Ergebnis liegt als eigene atomar geschriebene Datei
  `comi-hd-upscaler.json` neben `comi-hd-state.json`
  (`launcher/src/services/state.rs:371-490`, `reports/launcher/phase63-report.md:15`).
- Geschrieben wird atomar über eine Nachbar-`.tmp`-Datei mit `sync_all` und
  anschließendem Rename (`launcher/src/services/state.rs:340-369`).
- Der Installations-Lock und der Engine-Start-Lock verwenden denselben Pfad
  `<state>.lock` (`launcher/src/services/install.rs:443-444`,
  `launcher/src/services/engine.rs:220-222`,
  `reports/launcher/phase33-engine.md:30-34`).
- Die Fenstergröße liegt in `window.txt` unter
  `$XDG_CONFIG_HOME/comi-hd-launcher` oder `$HOME/.config/comi-hd-launcher`;
  erlaubt sind 420..8192 × 320..8192 Punkte (`launcher/src/app.rs:1968-1999`).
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
  (`launcher/src/app.rs:1961-1966`, `launcher/src/app.rs:2096-2106`).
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

## Musik-Import

- `launcher/src/services/music.rs` liest die Cue→OST-Zuordnung aus
  `tools/music_map/hq_music_map.json` (`MUSIC_MAP_REL_PATH`
  `launcher/src/services/music.rs:13`, `parse_map`
  `launcher/src/services/music.rs:51`, `read_map`
  `launcher/src/services/music.rs:69`); ein Eintrag braucht ein nicht-leeres
  `ost`. `ost_source_for` (`launcher/src/services/music.rs:75`) sucht FLAC/MP3
  mit Unterstrich- und Leerzeichen-Schreibweise, `analyze_coverage`
  (`launcher/src/services/music.rs:91`) zählt `total`, `covered` und `missing`.
- `ensure_ffmpeg` (`launcher/src/services/music.rs:104`) lädt ausschließlich
  über `components::ensure_feature(..., Feature::MusicFfmpeg, ...)` und liefert
  die Cache-Verzeichnisse für den `PATH` des Kindprozesses. `import_ost`
  (`launcher/src/services/music.rs:163`) prüft OST-Ordner, Spielordner und
  `tools/music_map/convert_ost.py` (`CONVERT_SCRIPT_REL_PATH`
  `launcher/src/services/music.rs:14`), berechnet die Abdeckung, startet
  `python3 convert_ost.py <ost_dir> <game_dir>` per `Command` ohne Shell
  (`run_convert_ost` `launcher/src/services/music.rs:126`, `PATH` mit
  ffmpeg-Cache vorne `launcher/src/services/music.rs:128`) und schreibt danach
  `MusicState` mit Status `konvertiert` in den State. `load_ffmpeg_specs`
  (`launcher/src/services/music.rs:214`), `repo_root`
  (`launcher/src/services/music.rs:219`) und `default_python`
  (`launcher/src/services/music.rs:239`) liefern Spec, Repo-Wurzel und
  Python-Namen.
- Der State bleibt Schema `1`; das optionale Feld `music` und seine Typen
  stehen in `launcher/src/services/state.rs:193-300`.
- `ExtrasUi` trägt `music`, `music_path`, `music_report` und `music_error`
  (`launcher/src/app.rs:557-560`), liest das State-Feld in `production`
  (`launcher/src/app.rs:593-597`) und zeigt im Demo-Fall 68 von 125 Cues
  (`launcher/src/app.rs:669-680`). `ExtrasUi::import_music`
  (`launcher/src/app.rs:802-856`) baut die Anfrage, lädt die ffmpeg-Specs aus
  `setup_wizard/pipeline_components.json`, nutzt den Download-Fetcher und
  schreibt Erfolg/Fehler ins UI; `extras_music_action`
  (`launcher/src/app.rs:1466-1472`) setzt den `Stage`.
- `extras_music_card` (`launcher/src/screens.rs:2439-2547`) zeigt Titel,
  Pfadfeld (`music-path-field`), Abdeckung (`music-coverage`), Status
  (`music-status`), optional Report/Fehler sowie `music-import-button`; auf
  Desktop stehen Feld und Knopf in einer Zeile, kompakt untereinander. Die
  Karte hängt in beiden Extras-Layouts hinter der Video-Karte
  (`launcher/src/screens.rs:2636`, `launcher/src/screens.rs:2695`).
- Tests: `launcher/tests/music.rs` enthält fünf Integrationstests
  (`launcher/tests/music.rs:101`, `launcher/tests/music.rs:122`,
  `launcher/tests/music.rs:195`, `launcher/tests/music.rs:235`,
  `launcher/tests/music.rs:252`): Fixture-Abdeckung 2 von 3, echter
  `convert_ost.py` mit Fake-ffmpeg und erhaltenem vorhandenen WAV, fehlende
  ffmpeg-Spec, unveränderte Repo-Map mit 125 Cues und Dump-Tree der
  Musik-Controls. Der Builder-Stand des Berichts nennt 248 bestandene Tests
  (`reports/launcher/phase72-report.md:126-137`).
- Grenze: Der Repo-Eintrag `ffmpeg` in
  `setup_wizard/pipeline_components.json` ist weiterhin unvollständig; ein
  echter Import liefert bis zur Vervollständigung eine klare Fehlermeldung
  und lädt nichts (`reports/launcher/phase72-report.md:108-116`). Die
  Fixture-Tests liefern eine vollständige Spec; ein echter Importlauf mit
  kompletter ffmpeg-Spec und ein interaktiver GUI-Klick sind nicht gemessen.

## Selbstbau-Dienst

- `launcher/src/services/build.rs` ist der Dienst-Kern für einen Selbstbau aus
  einem lokalen Repo-Ordner (`scummvm/fork` und `build/build-all.sh`).
  `BuildSource` (`launcher/src/services/build.rs:32`) und `check_source`
  (`launcher/src/services/build.rs:191`) prüfen die Pfade und lesen Commit-SHA,
  Ref und Dirty-Status per `git` ohne Shell; fehlende Pfade heißen benannt, ein
  nicht-Git-Ordner und lokale Änderungen erzeugen Warnungen.
- `check_toolchain_with_path` (`launcher/src/services/build.rs:272`) und
  `check_toolchain` (`launcher/src/services/build.rs:293`) suchen `gcc` oder
  `clang`, `make`, `cmake`, `pkg-config`, `git` und `bash` im `PATH`; fehlende
  Werkzeuge stehen einzeln in `missing`, es wird nichts nachinstalliert.
  `preflight` (`launcher/src/services/build.rs:304`) liefert Quelle und
  Toolchain-Bericht.
- `start_build` (`launcher/src/services/build.rs:602`) erwirbt den `Lock` auf
  `lock_path`, schreibt stdout/stderr in `log_path` und startet genau
  `bash build/build-all.sh native` mit `current_dir` auf die Quelle, ohne
  Shell und ohne Nutzertext im Kommando; `platform::configure_process_group`
  setzt den eigenen Prozessbaum. `BuildSession`
  (`launcher/src/services/build.rs:594`) bietet `pid`
  (`launcher/src/services/build.rs:649`), `log_path`
  (`launcher/src/services/build.rs:653`), `poll`
  (`launcher/src/services/build.rs:669`), `wait`
  (`launcher/src/services/build.rs:687`) und `cancel`
  (`launcher/src/services/build.rs:700`); `cancel` beendet nur die eigene
  Prozessgruppe (TERM, 2 s Gnade, KILL), `Drop`
  (`launcher/src/services/build.rs:742`) räumt einen laufenden eigenen Baum ab.
  `read_log` (`launcher/src/services/build.rs:537`), `read_log_tail`
  (`launcher/src/services/build.rs:545`) und `read_progress`
  (`launcher/src/services/build.rs:578`) lesen Log und Fortschritt (`Step
  N/M`, Prozent) ohne Sperre.
- `detect_format` (`launcher/src/services/build.rs:309`) erkennt ELF-, PE- und
  Mach-O-Magic (inkl. Fat-Varianten), `parse_version`
  (`launcher/src/services/build.rs:335`) extrahiert eine Version,
  `check_artifact` (`launcher/src/services/build.rs:385`) prüft Datei und
  Format, startet `<artefakt> --version` mit `VERSION_TIMEOUT`
  (`launcher/src/services/build.rs:25`, 10 s) und liefert Größe, Version und
  SHA-256; `default_artifact_path` (`launcher/src/services/build.rs:528`) wählt
  `build/out/scummvm` bzw. `scummvm.exe` auf Windows, `check_build_artifact`
  (`launcher/src/services/build.rs:533`) prüft dieses Standardartefakt.
- `adopt_at` (`launcher/src/services/build.rs:1086`) und `adopt`
  (`launcher/src/services/build.rs:1118`) validieren Commit-SHA, Version und
  SHA-256 und liefern `BuildResult` mit `official_build=false`,
  `engine_version`, `build_time`, `commit_sha`, `ref_name`, Format,
  Artefakt-Hash und -Pfad zurück. Der Dienst `adopt` schreibt selbst nichts in
  die Installation, keine State-Datei und keine `scummvm.ini`; die Übernahme
  erfolgt im App-Layer durch `adopt_build_artifact`
  (`launcher/src/app.rs:3130-3152`), das das geprüfte Artefakt als
  Engine-Binary installiert und `official_build=false`, `engine_version` und
  Dateihash in `comi-hd-state.json` schreibt
  (`persist_adopted_state`, `launcher/src/app.rs:3104-3126`). Der Build-Screen
  ist verdrahtet: Quelle/Vorflug (`build-preflight-button`), Start
  (`build-start-button`) und Abbruch (`build-cancel-button`) hängen an
  `build_preflight_action`, `build_start_action`, `build_cancel_action`
  (`launcher/src/screens.rs:1765-2025`, `launcher/src/app.rs:3213-3341`); nach
  Erfolg adoptiert `apply_build_exit` das Artefakt (`launcher/src/app.rs:3154-3208`,
  Statuszeile `build-adopted` in `launcher/src/screens.rs:1795-1806`). Tests
  dafür: `build_tree_contains_required_keys` in
  `launcher/tests/build_screen.rs:59`,
  `successful_build_adopts_artifact_into_install_and_state` in
  `launcher/tests/build_adopt.rs:165` und
  `missing_or_invalid_artifact_leaves_install_untouched_and_reports_error` in
  `launcher/tests/build_adopt.rs:252`.
- Tests: `launcher/tests/self_build.rs` hat sechs Integrationstests
  (`launcher/tests/self_build.rs:143`, `launcher/tests/self_build.rs:169`,
  `launcher/tests/self_build.rs:212`, `launcher/tests/self_build.rs:249`,
  `launcher/tests/self_build.rs:319`, `launcher/tests/self_build.rs:388`) für
  Quellprüfung, Toolchain, Artefaktformate, Fixture-Build mit `adopt`,
  Abbruch/Lock und fehlschlagenden Build; der Fixture-Build ist auf Linux
  x86_64 beschränkt und nutzt ein eingebettetes ELF-Binary. Der Builder-Stand
  des Berichts nennt 249 bestandene Tests
  (`reports/launcher/phase74-report.md:129-135`). Ein echter Bau über den
  Launcher, PE-/Mach-O-Ausführung und Windows/MSYS2/WSL sind nicht gemessen.
  Remote-Tarball-Quellen (Phase 7.4b) sind vorhanden: `fetch_remote_source`
  (`launcher/src/services/build.rs:531-539`, Implementierung `:475-529`) lädt
  und entpackt den Quell-Tarball, und `build_preflight_action` nutzt den Pfad
  für Remote-Refs (`launcher/src/app.rs:3221-3229`; Tests
  `remote_source_downloads_extracts_builds_and_adopts_tarball` in
  `launcher/tests/self_build.rs:630` und
  `remote_source_reports_missing_script_missing_fork_and_bad_archive` in
  `launcher/tests/self_build.rs:737`).

## Fähigkeitsmatrix

- `launcher/src/services/platform_caps.rs` definiert `Platform`
  (`launcher/src/services/platform_caps.rs:9`) mit `Desktop` (Default,
  `launcher/src/services/platform_caps.rs:11`) und `Android`
  (`launcher/src/services/platform_caps.rs:12`), `host()`
  (`launcher/src/services/platform_caps.rs:16`, per
  `cfg!(target_os = "android")`) und `id()`
  (`launcher/src/services/platform_caps.rs:24`). `Capabilities`
  (`launcher/src/services/platform_caps.rs:40`) führt `full_upscaler`,
  `self_build`, `local_videos` und `music_conversion`;
  `Platform::capabilities` (`launcher/src/services/platform_caps.rs:31`)
  liefert auf Desktop alle vier `true` (`Capabilities::desktop`
  `launcher/src/services/platform_caps.rs:48`) und auf Android alle vier
  `false` (`Capabilities::android` `launcher/src/services/platform_caps.rs:57`).
  Die Kernservices bleiben laut Moduldoku unverändert
  (`launcher/src/services/platform_caps.rs:1-5`).
- `Page::available_on` (`launcher/src/app.rs:39-45`) sperrt `Upscaler` über
  `full_upscaler` und `Extras` über `local_videos || music_conversion`; alle
  anderen Seiten bleiben verfügbar. `Page::all_for`
  (`launcher/src/app.rs:48-53`) filtert `Page::ALL`. `nav_row` delegiert mit
  `Platform::host()` an `nav_row_for` (`launcher/src/app.rs:2131-2135`), das
  über `Page::all_for(platform)` iteriert (`launcher/src/app.rs:2142`). Auf
  Desktop bleibt die Navigation unverändert. Selbstbau hat noch keinen
  eigenen Screen; die Fähigkeit ist nur in der Matrix vorbereitet.
- `screens::screen` (`launcher/src/screens.rs:269-271`) delegiert mit
  `Platform::host()` an `screen_for` (`launcher/src/screens.rs:273-295`), das
  nicht verfügbare Seiten an `unavailable_screen`
  (`launcher/src/screens.rs:298-333`) gibt; für `Extras` erscheint
  `EXTRAS.disabled` (`launcher/src/screens.rs:302`), für `Upscaler` der
  Upscaler-Hinweis (`launcher/src/screens.rs:303`). Auf Desktop bleibt die
  Screen-Auswahl unverändert.
- Tests: das Modul enthält drei Unit-Tests
  (`launcher/src/services/platform_caps.rs:72`,
  `launcher/src/services/platform_caps.rs:79`,
  `launcher/src/services/platform_caps.rs:89`) für Default Desktop, alle vier
  Fähigkeiten auf Desktop und genau vier `false` auf Android; sie laufen in
  Lib und Bin. Der Builder-Stand nennt 260 bestandene Tests, 0 fehlgeschlagen
  (`reports/launcher/phase75-report.md:46-51`). Ein Android-Build,
  Android-Lauf oder eine Emulatorprüfung ist nicht gemessen.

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
  `catalog_freshness`, `download_space`, `versions_sicht`, `pipeline_components`,
  `upscaler`, `videos`, `music` und `self_build` (`reports/launcher/phase55-report.md:81-93`,
  `reports/launcher/phase54-report.md:55-68`,
  `reports/launcher/phase61-report.md:52-58`,
  `reports/launcher/phase63-report.md:22-33`,
  `reports/launcher/phase71-report.md:80-110`,
  `reports/launcher/phase72-report.md:69-93`,
  `reports/launcher/phase74-report.md:63-97`,
  `reports/launcher/phase75-report.md:37-42`).
- Die neuen Dienste haben eigene gezielte Testaufrufe:
  `./launcher/cargo.sh test --test download_space` (Plattenplatz-Prüfung vor
  Download, 2 Fälle) und `./launcher/cargo.sh test --lib services::archive`
  (Archive inklusive Windows-reservierter Namen und Punkt/Leerzeichen am
  Segmentende, 5 Fälle; `launcher/tests/download_space.rs:19`,
  `launcher/tests/download_space.rs:46`, `launcher/src/services/archive.rs:474`,
  `launcher/src/services/archive.rs:501`,
  `reports/launcher/download-space-report.md`,
  `reports/launcher/archive-reserved-report.md`).
- Selftest prüft Elementknoten (`nav-home`, `nav-setup`, `nav-settings`,
  `play-button`) und die Report-Redaktion (`launcher/src/main.rs:159-189`).
- Der Snapshot-Test prüft sechs Seiten mit 1 % Pixeltoleranz
  (`launcher/tests/snapshots.rs:136-160`); die Settings-Baseline
  `settings-640x400.png` wurde auf den aktuellen Render nachgezogen
  (`reports/launcher/build-settings-snapshot-report.md`), die Logs-Baseline
  bleibt dort als offener Punkt benannt.
- Headless benötigt eine Vulkan-ICD; in Umgebungen ohne System-ICD setzt die
  Binary per Re-Exec `VK_ICD_FILENAMES` auf SwiftShader oder Lavapipe, sofern
  vorhanden (`launcher/src/main.rs:191-227`, `launcher/cargo.sh:18`).
- Builder-Nachweis laut Phasenberichten: `launcher/cargo.sh check` Exit 0;
  `launcher/cargo.sh test` Exit 0 mit 260 bestandenen Tests (85 Lib-Unit-Tests,
  96 Bin-Unit-Tests, 0 Tests in `update_helper`, 79 Integrationstests inkl.
  `smoke` 4/4 und `snapshots` 1/1, 0 Doc-Tests; 0 fehlgeschlagen)
  (`reports/launcher/phase75-report.md:44-51`,
  `reports/launcher/phase74-report.md:129-140`,
  `reports/launcher/phase72-report.md:126-137`).
  Headless-Tests liefen mit der vorhandenen SwiftShader-ICD per
  `VK_ICD_FILENAMES`/`LD_LIBRARY_PATH`; das im Sparse-Worktree fehlende
  `LICENSES/` wurde per `git sparse-checkout add LICENSES` materialisiert
  (`reports/launcher/phase71-report.md:137-153`,
  `reports/launcher/phase75-report.md:57-61`).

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
- Die UI ist nur teilweise an die Dienste verdrahtet. Weiterhin offen sind die
  primären `action-button`-Abläufe in `Setup`, `Packs` und `Settings`
  (`launcher/src/screens.rs:1151`, `launcher/src/screens.rs:1354`,
  `launcher/src/screens.rs:1481`). Verdrahtet sind inzwischen die BYOD-Prüfung
  (`launcher/src/screens.rs:1013-1095`, `launcher/src/app.rs:1933-1939`), die
  Express-Installation im Screen `Setup` (`setup-express-button`,
  `setup-express-status` in `launcher/src/screens.rs:834-967`, Aktion
  `setup_express_action` in `launcher/src/app.rs:2224-2234`; Test
  `express_action_installs_fixture_and_writes_report_and_state` in
  `launcher/tests/express_setup.rs:308`), der echte HD-Versionskatalog mit
  `version-switch-button` → `hd_switch_action` → `catalog::switch_version`
  (`launcher/src/app.rs:543-613`, `launcher/src/screens.rs:1661-1763`,
  `launcher/src/screens.rs:2122-2123`, `launcher/src/app.rs:1016-1087`; Tests
  `hd_switch_action_without_target_or_confirmation_sets_error_and_never_loads`
  in `launcher/tests/versions_hd.rs:278` und
  `switch_report_and_error_are_visible_on_versions_screen` in
  `launcher/tests/versions_hd.rs:313`), die i18n-UI mit Seitentiteln/Navigation
  über `i18n::t` und Sprachwahl per `language-de-button`/`language-en-button`
  in den StateDoc (`launcher/src/i18n.rs:53-77`,
  `launcher/src/app.rs:110-112`, `launcher/src/screens.rs:1352-1368`,
  `launcher/src/app.rs:2388-2404`; Tests in `launcher/tests/i18n.rs:192`, `:288`,
  `:309`), der Build-Screen mit `build-preflight-button`/`build-start-button`/
  `build-cancel-button` (`launcher/src/screens.rs:1765-2025`,
  `launcher/src/app.rs:3130-3341`), der Packs-Reparaturknopf
  (`launcher/src/screens.rs:1482-1485`, `launcher/src/app.rs:1459-1480`),
  Update-Prüfung/Notizen-Link/Rollback (`launcher/src/screens.rs:3447-3453`,
  `launcher/src/screens.rs:3477-3490`, `launcher/src/app.rs:2693-2860`) sowie
  die Logs-Seite mit `report-save-button` und `issue-open-button`
  (`launcher/src/screens.rs:1559-1566`, `launcher/src/app.rs:1244-1291`); die
  Log-Vorschau ist verdrahtet: `logs()` (`launcher/src/screens.rs:1545`)
  rendert `state.report.logs` über `log_preview_window`
  (`launcher/src/screens.rs:699`, Aufrufe `launcher/src/screens.rs:1591` und
  `launcher/src/screens.rs:1657`), gespeist aus `refresh_log_preview`
  (`launcher/src/app.rs:1231`).
- Der Upscaler-Screen ist verdrahtet: Start/Wiederaufnehmen prüfen den Vorflug,
  halten das Maschinen-Lock und starten `setup_wizard/bridge.py` als Argumentliste;
  Abbrechen schreibt das Storno-Sentinel und beendet nur den eigenen Prozessbaum
  (`launcher/src/app.rs:1571-1634`, `launcher/src/screens.rs:2125-2265`,
  `reports/launcher/phase63-report.md:7-14`). Der Vorflug prüft
  OS/Architektur, GPU/Vulkan, RAM, Plattenplatz und Komponenten; bei Fehlern
  meldet `message()` „Stattdessen Express anbieten.“ und `express_offered` ist
  gesetzt (`launcher/src/services/pipeline.rs:640-648`,
  `launcher/src/services/pipeline.rs:695-720`,
  `launcher/src/services/pipeline.rs:794-799`); die tatsächliche
  Express-Umschaltung im UI fehlt. Die Tests des Upscaler-Screens nutzen einen
  Fake-Helfer; ein echter GUI-Klicklauf mit der Bridge ist nicht gemessen
  (`reports/launcher/phase63-report.md:18`, `reports/launcher/phase63-report.md:39`,
  `reports/launcher/phase71-report.md:137-153`).
- Der Extras-Screen ist verdrahtet: `extras-refresh-button` holt die
  archive.org-Liste, `extras-download-button` lädt die Auswahl nach `hd/videos`
  und schreibt den Video-Status in den State; die Musik-Import-Karte nutzt
  denselben Extras-Screen und `extras_music_action`
  (`launcher/src/app.rs:1637-1661`, `launcher/src/screens.rs:2648-2771`,
  `reports/launcher/phase71-report.md:60-71`,
  `reports/launcher/phase72-report.md:57-65`). Die i18n-UI ist vorhanden
  (`launcher/src/i18n.rs:53-77`, `launcher/src/app.rs:110-112`), aber die Texte
  der Hilfe/Info-Karte selbst sind noch nicht übersetzt: `help_info_card` nutzt
  feste deutsche Zeichenketten und keine Sprachparameter
  (`launcher/src/screens.rs:3187-3240`, Aufrufe `:3332` und `:3394`; Key-/Texttest
  `help_texts_explain_modes_paths_and_legal` in
  `launcher/tests/hilfe_info.rs:71`). Die echte archive.org-Antwort wurde
  nicht neu abgerufen, und ein interaktiver GUI-Klick wurde nicht ausgeführt
  (`reports/launcher/phase71-report.md:127-133`).
- Der Engine-Tab ist verdrahtet: er lädt den echten Katalog aus Cache,
  Installations- oder Arbeitsordner, liest die installierte Version aus dem State
  und ruft beim Klick `switch_engine` (`launcher/src/app.rs:213-230`,
  `launcher/src/app.rs:291-332`, `launcher/src/app.rs:486-512`,
  `launcher/src/screens.rs:1560-1665`, `reports/launcher/phase55-report.md:25-48`).
- Der Katalog `engine_versions.json` wird inzwischen von
  `scripts/generate_release_catalog.py` aus GitHub-Releases erzeugt
  (`scripts/generate_release_catalog.py:2-15`,
  `scripts/generate_release_catalog.py:300`,
  `scripts/generate_release_catalog.py:369-384`); der Release-Workflow ruft den
  Generator mit `--engine-output dist/engine_versions.json` auf
  (`.github/workflows/release.yml:212-219`). Fehlt die Datei, meldet die UI
  `engine catalog: no engine_versions.json found`
  (`launcher/src/app.rs:322-330`, `launcher/src/screens.rs:1655-1663`). Die
  Katalogeinträge aus der Release-Liste tragen weiterhin leere
  `files`-Manifeste; solche Versionen bleiben sichtbar, sind aber nicht
  auswählbar (`launcher/src/services/engine_versions.rs:38-40`,
  `launcher/src/services/engine_versions.rs:596-600`). Der HD-Versionsscreen
  liest dagegen den echten `hd_versions.json`-Katalog und die installierte
  Version aus StateDoc oder `hd.json`; `version-switch-button` ist über
  `hd_switch_action` an `catalog::switch_version` verdrahtet
  (`launcher/src/app.rs:543-613`, `launcher/src/screens.rs:1661-1763`,
  `launcher/src/screens.rs:2122-2123`, `launcher/src/app.rs:1016-1087`; Tests
  `production_catalog_has_nine_versions_three_selectable_six_incomplete` in
  `launcher/tests/versions_hd.rs:102`,
  `hd_switch_action_without_target_or_confirmation_sets_error_and_never_loads`
  in `launcher/tests/versions_hd.rs:278`).
- Der interaktive GUI-Klickpfad des Engine-Tabs und ein echter GUI-Lauf sind nicht
  getestet; belegt sind Service-, Fixture- und Elementbaumtests
  (`reports/launcher/phase55-report.md:109-112`).
- Der Musik-Import ist an Fixtures und Elementbaum-Tests belegt; ein echter
  Importlauf gegen eine OST-Sammlung sowie ein interaktiver GUI-Klick sind
  nicht gemessen. Der Repo-Eintrag `ffmpeg` in
  `setup_wizard/pipeline_components.json` ist unvollständig und blockiert
  einen echten Import mit klarer Meldung
  (`reports/launcher/phase72-report.md:108-116`,
  `reports/launcher/phase72-report.md:126-137`).
- Der Selbstbau-Dienst prüft Quellen, Toolchain und Artefakt und liefert
  `BuildResult` zurück; der Build-Screen ist über `build_preflight_action`,
  `build_start_action` und `build_cancel_action` angeschlossen, und
  `adopt_build_artifact` installiert das Artefakt und schreibt den State
  (`launcher/src/services/build.rs:1086-1120`,
  `launcher/src/app.rs:3130-3341`, `launcher/src/screens.rs:1765-2025`,
  `reports/launcher/phase74-report.md:157-162`,
  `reports/launcher/build-adopt-report.md:33-44`). Remote-Tarball (7.4b) ist
  über `fetch_remote_source` umgesetzt (`launcher/src/services/build.rs:475-539`,
  `launcher/src/app.rs:3221-3229`, Tests in `launcher/tests/self_build.rs:630`,
  `:737`). Windows/MSYS2/WSL und Toolchain-Nachinstallation sind nicht
  umgesetzt. Ein echter Build über den Launcher und PE-/Mach-O-Ausführung sind
  nicht gemessen (`reports/launcher/phase74-report.md:148-156`).
- Die Fähigkeitsmatrix ist nur in Desktop-Unit-/Bestandstests und im
  Desktop-Screen belegt; ein Android-Build, Android-Lauf oder Emulatorlauf
  fehlt. `Platform::Android` liefert nur die vier `false`-Fähigkeiten,
  `Platform::host()` ist auf dem Entwicklungs-Host Desktop
  (`launcher/src/services/platform_caps.rs:15-37`,
  `reports/launcher/phase75-report.md:62-66`).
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

## Installationsweg und Abdeckung des Launchers (aus README verschoben)

The user path is the one-click Launcher in [`launcher/`](../launcher/); see
[`LAUNCHER.md`](LAUNCHER.md) for screens, services, state and limits. It is the
single visible desktop surface for installation, HD packages, Full upscaling, updates,
repair and the bug report, and it is designed as one download: the Launcher package
contains only the Launcher, while engine, HD packages, pipeline, tools, models and ffmpeg
are loaded on demand as separate components (`docs/LAUNCHER_PLAN.md:7`,
`docs/LAUNCHER_PLAN.md:17-19`). Build the
Launcher from source with `./launcher/cargo.sh`; release artefacts are assembled by
`scripts/release_manifest.py` for `linux-x64`, `windows-x64` and `macos-arm64`
(`scripts/release_manifest.py:30`), and a real tag run on a GitHub runner is not measured
yet (`reports/launcher/phase54-report.md:121-124`).

What the Launcher covers on this stand (services are tested with fixtures; see
`reports/launcher/`):

- **Installation and portable state:** the express service validates game folder and
  lock, loads engine and HD packages, applies patches, checks the pack and writes
  `comi-hd-state.json` plus `scummvm.ini` atomically
  (`launcher/src/services/install.rs:425-445`, `launcher/src/services/install.rs:649-653`,
  `reports/launcher/phase32-bericht.md:14-32`).
  The default install is portable in the chosen folder with the state file next to engine
  and HD; window size (`window.txt`) and the component cache stay under the OS user
  config/cache directories (`launcher/src/services/components.rs:305-320`,
  `launcher/src/app.rs:1153-1181`).
- **HD versions and recipes:** `hd_versions.json` lists the `hd_assets_v*` releases with
  components, size, notes link, `complete` and recipe; `scripts/generate_release_catalog.py`
  builds it from GitHub releases and `scripts/patches_manifest.txt` and marks versions
  with missing assets or recipes as `complete: false`
  (`reports/launcher/phase54-report.md:12-26`, `reports/launcher/phase54-report.md:38-45`).
- **Engine builds:** the Engine tab reads a real `engine_versions.json` from cache,
  install or working folder and switches builds via `switch_engine`, recording
  `engine_version` and `engine_file_hashes`; files already in the installation or cache
  are reused (`launcher/src/services/engine_versions.rs:584`,
  `launcher/src/services/engine_versions.rs:768-786`,
  `launcher/src/services/engine_versions.rs:920-952`,
  `reports/launcher/phase55-report.md:19-24`, `reports/launcher/phase55-report.md:25-48`).
- **Updates and rollback:** update check, self-update helper (staging `.comi-update`,
  SHA-256 checks, backup and rollback on error, result `.comi-update-result.json` read at
  the next start) and rollback to earlier stable launcher/engine combinations; saves,
  `hd/audio`, `hd/videos`, `scummvm.ini` and state stay protected
  (`launcher/src/services/updater.rs:1005`, `launcher/src/services/updater.rs:1346`,
  `launcher/src/services/updater.rs:1421`, `launcher/src/services/updater.rs:1533`,
  `launcher/src/services/updater.rs:2330`, `reports/launcher/phase52-report.md:15-21`,
  `reports/launcher/phase52-report.md:48-61`, `reports/launcher/phase53-report.md:32-43`,
  `reports/launcher/phase53-report.md:67-73`).
- **ScummVM HD tab:** for COMI game domains, the game options gain an "HD" tab with
  `hd_enabled`, `hq_music`, `hd_path` (edit, browse, clear), a status line and the local
  "Check HD Pack" button; it checks the local folder only and does not download or run
  the pipeline (`reports/launcher/phase4-hd-tab.md:18-26`,
  `reports/launcher/phase4-hd-settings.md:6`, `docs/LAUNCHER_PLAN.md:105`,
  `docs/LAUNCHER_PLAN.md:153`).
- **Extras:** 4K cutscenes from archive.org into `hd/videos` with selection, resume,
  MD5 check where provided and state (`launcher/src/services/videos.rs:315`,
  `reports/launcher/phase71-report.md:27-35`); CD music import picks an OST folder,
  counts coverage of the 125 cues, loads ffmpeg on demand and calls
  `tools/music_map/convert_ost.py` (`launcher/src/services/music.rs:104`,
  `launcher/src/services/music.rs:163`, `reports/launcher/phase72-report.md:36-41`,
  `reports/launcher/phase72-report.md:86-96`).
- **Full upscaler:** the Upscaler tab runs the existing Python pipeline through
  `setup_wizard/bridge.py` as an argument list, checks GPU/Vulkan, RAM, disk and
  component status before starting, holds the machine lock, supports resume and aborts
  only its own process tree (`launcher/src/services/pipeline.rs:692`,
  `launcher/src/services/pipeline.rs:950`, `reports/launcher/phase63-report.md:7-16`).

What the Launcher does not cover on this stand:

- **No Android build.** The capability matrix prepares Android only
  (`launcher/src/services/platform_caps.rs:9-64`): on Android the four desktop-only
  capabilities `full_upscaler`, `self_build`, `local_videos` and `music_conversion` are
  all `false`; `Page::available_on` filters Upscaler, Extras and Build out of the
  navigation and those pages show the unavailable notice
  (`launcher/src/app.rs:42-50`, `launcher/src/screens.rs:306-332`). Core services
  (installation, packs, catalog, engine, update, state) stay unrestricted
  (`launcher/src/services/platform_caps.rs:3-6`,
  `reports/launcher/phase75-report.md:12-18`, `reports/launcher/phase75-report.md:41-42`).
- **Self-build runs from the Build screen; switching back is still open.** The Build
  screen starts local preflight/build/cancel via `build_preflight_action`,
  `build_start_action` and `build_cancel_action`
  (`launcher/src/screens.rs:1765`, `launcher/src/app.rs:3213-3232`,
  `launcher/src/app.rs:3276`, `launcher/src/app.rs:3329`); a successful build is
  checked and adopted as `official_build=false`
  (`launcher/src/app.rs:3130-3155`, tests `build_adopt`, `build_screen`). Remote source
  is a GitHub tarball (`launcher/src/services/build.rs:475`,
  `launcher/src/app.rs:3223-3229`), but remote build/adoption and the Windows path are
  not end-to-end tested, and switching from a local build back to the official binary
  (`.official.bak` is only stored) is not wired
  (`reports/launcher/build-adopt-report.md:81-93`). Windows/MSYS2/WSL and on-demand
  toolchain installation are not part of the Build screen
  (`launcher/src/services/build.rs:590-629`,
  `reports/launcher/phase74-report.md:159-162`).
- **Two primary buttons are still demo-only.** Setup, Logs, Versions, Update, Engine,
  Upscaler, Extras and Build call real services or read/write state: Setup checks the
  game folder, checks the BYOD folder, starts Express installation and opens shop links
  (`launcher/src/app.rs:1933`, `:2216-2234`, `:2279-2294`); Packs shows state and
  repairs components (`:1459-1479`); Settings reads state and writes the language
  (`:2388-2403`); Logs shows the log preview and saves the report / opens the issue
  (`:1244-1291`); Versions switches the HD version (`:1016-1088`); Update checks,
  exposes notes and rolls back (`:2693`, `:2824`, `:2847`); Engine, Upscaler, Extras
  and Build call their services (`:1006`, `:1794-1803`, `:1859-1883`, `:3213-3333`).
  Still demo-only are the primary `action-button` handlers on Packs ("Fehlende Pakete
  laden") and Settings ("Einstellungen speichern"): both use `action_button` ->
  `primary_action`, which only changes the local stage
  (`launcher/src/screens.rs:527-529`, `:561-566`, `:1354`, `:1481`).
- **Music import needs a complete ffmpeg spec.** The repo entry `ffmpeg` in
  `setup_wizard/pipeline_components.json:140-156` is `unvollstaendig` (`:155`); a real
  import therefore stops with a clear error and loads nothing until that spec is
  completed (`launcher/src/services/music.rs:214`,
  `launcher/src/services/components.rs:792-801`,
  `reports/launcher/phase72-report.md:108-116`).
- **Engine catalog is generated at release time, not shipped in the repo.** The
  release workflow builds `engine_versions.json` with
  `scripts/generate_release_catalog.py` and uploads it as an artifact
  (`.github/workflows/release.yml:214-231`); no `engine_versions.json` is tracked in
  the repo. If the file is missing at runtime, the Engine tab reports
  `engine catalog: no engine_versions.json found`
  (`reports/launcher/phase55-report.md:104-108`). Interactive GUI clicks and a real
  archive.org request are still not measured
  (`reports/launcher/phase55-report.md:109-112`,
  `reports/launcher/phase71-report.md:127-133`).
- **Full-run components are still incomplete.** Required entries whose manifest spec is
  `unvollstaendig` are refused rather than silently installed
  (`setup_wizard/pipeline_components.json:155`,
  `launcher/src/services/components.rs:792-801`,
  `reports/launcher/phase61-report.md:86-92`).
- **No signing or notarization.** Windows code signing and macOS notarization are not
  set up; systems show SmartScreen/Gatekeeper warnings unless keys or identities are
  provided (`docs/LAUNCHER_PLAN.md:147`).

The Launcher is GPL v3; Rune is MIT, fonts are OFL, tool/model licenses belong in the
manifest, and no game art ships in the Launcher without user data
(`docs/LAUNCHER_PLAN.md:146`). Game data and art remain unlicensed and belong to
LucasArts / Disney (`LICENSING.md`).
