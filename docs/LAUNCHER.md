# COMI HD Launcher

Operations and architecture documentation of the launcher under `launcher/`. It is
aimed at developers new to the launcher (`launcher/Cargo.toml:1-6`,
`docs/LAUNCHER_PLAN.md:1-9`). The plan is in `docs/LAUNCHER_PLAN.md`; the
phase reports with measurements are under `reports/launcher/`
(`docs/LAUNCHER_PLAN.md:241-440`, `reports/launcher/phase55-report.md:1-6`).

## Purpose

- The launcher is the project's visible desktop surface for installation,
  HD packages, upscaling, updates, repair and bug reports; the plan calls it
  the only visible surface for heavy work on desktop
  (`docs/LAUNCHER_PLAN.md:7`).
- The interface is written in Rune, the service logic in Rust 2024
  (`docs/LAUNCHER_PLAN.md:9`, `launcher/Cargo.toml:3-4`).
- The launcher package contains only the launcher; engine, HD packages, pipeline,
  tools, models and ffmpeg are loaded on demand as separate components
  (`docs/LAUNCHER_PLAN.md:19`,
  `launcher/src/services/components.rs:1-2`).
- The launcher code forbids unsafe Rust with `#![forbid(unsafe_code)]`
  (`launcher/src/lib.rs:1`, `launcher/src/main.rs:1`,
  `launcher/src/bin/update_helper.rs:1`).

## Architecture and data flow

- The library root exports only `platform` and `services`
  (`launcher/src/lib.rs:3-4`). The GUI binary `comi-hd-launcher` additionally
  pulls in `app`, `screens` and `theme` as private modules
  (`launcher/src/main.rs:12-16`).
- `main.rs` chooses between GUI, `--selftest`, `--headless` (PNG render) and
  `--dump-tree` (deterministic element tree dump) (`launcher/src/main.rs:72-153`,
  `launcher/src/main.rs:155-157`).
- The GUI start builds a Rune `AppSpec` with title `COMI HD Launcher`, fonts,
  poll hook and the view `app::view`, and passes `app::on_window_geometry` as
  geometry callback (`launcher/src/main.rs:40-46`, `launcher/src/main.rs:341-348`).
- The visible frame consists of header, navigation tabs, back button
  (except on `Home`) and the current screen; compact spacing applies below
  700 points width (`launcher/src/app.rs:2046-2108`,
  `launcher/src/app.rs:2135-2176`).
- Services are separated in layers: manifests/JSON/state as the foundation,
  download/archive/lock as safe I/O, on top of that installation, patch chain,
  pack check, engine, catalogs, update/rollback, full-upscaler bridge,
  video download, music import, log preview, self-build service, capability matrix
  and report (`launcher/src/services/mod.rs:1-22`,
  `reports/launcher/phase2-services.md:8-21`, `reports/launcher/phase2-patch.md:12-56`).
- The log preview (`launcher/src/services/logpreview.rs:1-4`) delivers the four
  log sources from `report::log_sources` (`launcher/src/services/report.rs:65-75`)
  redacted and capped as display entries: `LogState` (`Present`, `Missing`,
  `Skipped`, `launcher/src/services/logpreview.rs:9`), `LogView`
  (`launcher/src/services/logpreview.rs:16`) and `preview_logs`
  (`launcher/src/services/logpreview.rs:27`) use the existing redaction and
  truncation from `report.rs` with the same cap `MAX_LOG_BYTES`
  (`launcher/src/services/report.rs:15`, 64 KiB); no ZIP and no system info
  is created. The Logs page (`logs()`, `launcher/src/screens.rs:1281`) renders
  for each of the four sources the entry from `state.report.logs` via
  `log_preview_window` (`launcher/src/screens.rs:669`, calls
  `launcher/src/screens.rs:1327` and `launcher/src/screens.rs:1393`); the preview
  is computed once when the state is built through `refresh_log_preview`
  (`launcher/src/app.rs:1009`). The static `LOGS` block
  (`launcher/src/screens.rs:227-252`) and `log_window`
  (`launcher/src/screens.rs:627-658`) remain for the other screens.
- The Express installation flow first validates game folder and lock, downloads engine
  and HD packages, applies patches, checks the pack and only then writes state
  and `scummvm.ini` atomically (`launcher/src/services/install.rs:435-444`,
  `launcher/src/services/install.rs:649-653`,
  `reports/launcher/phase32-bericht.md:14-32`).
- The full upscaler talks to the existing Python pipeline via
  `setup_wizard/bridge.py` with an argument list and JSON lines; no
  shell string, a machine lock and cancellation only for its own process tree
  (`launcher/src/services/pipeline.rs:1-3`,
  `launcher/src/services/pipeline.rs:871-884`, `reports/launcher/phase62-report.md:7-21`,
  `reports/launcher/phase63-report.md:7-14`).

## Screens

`Page` has ten variants in `Page::ALL`; each has ID, title and navigation key
(`launcher/src/app.rs:11-117`). `Page::available_on` and `Page::all_for` filter
the pages per platform (`launcher/src/app.rs:39-53`). `screens::screen` chooses
the builder per page; `screen_for` hides unavailable pages as a
notice screen (`launcher/src/screens.rs:295-323`). The six states
`empty`, `running`, `error`, `success`, `disabled` and `aborted` are modeled as `Stage`
(`launcher/src/app.rs:121-176`).

| Page | ID / Title | Content and evidence |
| --- | --- | --- |
| `Home` | `home` / "Uebersicht" | Start page with hero, play button (`play-button`) and status card (`launcher/src/screens.rs:964-1055`). |
| `Setup` | `setup` / "Einrichtung" | Optional BYOD card (`byod-card`) and Express installation (`setup-express-button`, `setup-express-status`) are wired to the screen (`launcher/src/screens.rs:808-967`, `launcher/src/screens.rs:1013-1095`, `launcher/src/app.rs:2224-2234`; test `express_action_installs_fixture_and_writes_report_and_state` in `launcher/tests/express_setup.rs:308`). |
| `Packs` | `packs` / "HD-Pakete" | Base package, patches, components and SHA256SUMS check; repair button wired to `repair_all`, the primary `action-button` remains demo (`launcher/src/screens.rs:59-81`, `launcher/src/screens.rs:1231-1235`, `launcher/src/app.rs:1199-1237`). |
| `Upscaler` | `upscaler` / "Upscaler" | Full run with 13 steps, options/preflight card, progress, log and start/cancel/resume (`launcher/src/screens.rs:1878-2265`); preflight checks OS/architecture, GPU/Vulkan, RAM, disk space and components and sets `express_offered` on errors (`launcher/src/services/pipeline.rs:640-648`, `launcher/src/services/pipeline.rs:695-720`, `launcher/src/services/pipeline.rs:794-799`). |
| `Extras` | `extras` / "Extras" | 4K videos from archive.org with list, selection, status and download; music import with OST path, coverage, status and ffmpeg on demand; help/info card (`help-info`) in both layouts (`launcher/src/screens.rs:2296-2771`, `launcher/src/screens.rs:2453-2561`, `launcher/src/screens.rs:2563-2616`). |
| `Settings` | `settings` / "Einstellungen" | HD graphics, CD music and HD path; also serves as spec fallback for `Home`; the primary flow remains demo (`launcher/src/screens.rs:131-153`, `launcher/src/screens.rs:254-267`, `launcher/src/screens.rs:1117-1118`). |
| `Update` | `update` / "Update" | Update check, file hashes, swap with rollback and list of earlier stable versions; check, notes link and rollback are wired (`launcher/src/screens.rs:155-177`, `launcher/src/screens.rs:2810-2815`, `launcher/src/screens.rs:2840-2853`, `launcher/src/app.rs:2083-2293`). |
| `Logs` | `logs` / "Logs" | Collect logs, redact, ZIP report, issue URL and capped preview of the four log sources (`launcher/src/screens.rs:227-252`, `launcher/src/screens.rs:1295-1408`, `launcher/src/screens.rs:667`). |
| `Versions` | `versions` / "Versionen" | HD versions with date, notes, components, size and recipe from the real `hd_versions.json` catalog (`launcher/src/app.rs:543-613`, `launcher/src/screens.rs:1661-1763`); the switch button `version-switch-button` calls `hd_switch_action`, which after confirmation executes `catalog::switch_version` (`launcher/src/screens.rs:2103-2124`, `launcher/src/app.rs:1016-1087`; tests `hd_switch_action_without_target_or_confirmation_sets_error_and_never_loads` in `launcher/tests/versions_hd.rs:278` and `switch_report_and_error_are_visible_on_versions_screen` in `launcher/tests/versions_hd.rs:313`). |
| `Engine` | `engine` / "Engine" | Engine builds with date, notes, platform and file hashes; loads the real `engine_versions.json` catalog from cache, install or working folder and uses `switch_engine` (`launcher/src/screens.rs:203-225`, `launcher/src/app.rs:213-230`, `launcher/src/app.rs:291-332`, `launcher/src/app.rs:486-512`, `launcher/src/screens.rs:1560-1665`). |

- Generic page screens use `ScreenSpec` with texts per state, four
  steps, ten demo log lines and two detail pairs; `action-button` toggles
  the demo state via `primary_action` to `running` or on `error`/`empty`
  to `running` (`launcher/src/screens.rs:9-33`, `launcher/src/screens.rs:499-540`,
  `launcher/src/screens.rs:878-962`).
- The views `logs`, `versions`, `update`, `engine` and `build` have their own
  builders; wired to real services are the Logs page (report/issue), the
  Engine tab (`switch_engine`), the Build screen (`build-preflight-button`,
  `build-start-button`, `build-cancel-button`), the Versions page with real
  HD catalog and `version-switch-button`, Upscaler, Extras, Setup with BYOD check
  and Express installation, the Packs repair button,
  Update check/notes link/rollback and the play button on `Home`; the
  primary `action-button` flows of `Setup`, `Packs` and `Settings`
  remain demo views
  (`launcher/src/screens.rs:295-323`, `launcher/src/app.rs:2693-2860`,
  `launcher/src/app.rs:1459-1480`, `launcher/src/app.rs:1933-1939`,
  `launcher/src/app.rs:2224-2234`, `launcher/src/app.rs:1091-1095`).
- The Upscaler screen shows options and preflight (`upscaler-options-card`),
  step progress (`upscaler-steps-scroll`), log (`upscaler-log-scroll`) and
  start/cancel/resume; Kaggle remains hidden on the default path
  (`launcher/src/screens.rs:1878-2265`,
  `reports/launcher/phase63-report.md:16-17`).
- The preflight lists operating system/architecture against `linux-x64`,
  `windows-x64` and `macos-arm64`, plus GPU/Vulkan, RAM, disk space and
  missing components; the platform comes from `Platform::host().id()`
  (`launcher/src/services/pipeline.rs:640-648`,
  `launcher/src/services/pipeline.rs:695-720`,
  `launcher/src/services/pipeline.rs:883-896`). On errors,
  `PreflightReport::express_offered` is set to `true` and `message()` adds
  "Stattdessen Express anbieten." (`launcher/src/services/pipeline.rs:672-688`,
  `launcher/src/services/pipeline.rs:793-799`); the checks appear in the
  options card (`launcher/src/screens.rs:1965-1989`). The
  Express switch itself is not wired in the UI
  (`reports/launcher/vorflug-os-arch-report.md`, section
  "Offene Punkte / Builder-Hinweise").
- The Extras screen shows the video list with size, resolution, selection and
  status, progress (`video-progress`), error/success card, SD hint and
  the buttons `extras-download-button` and `extras-refresh-button`; below that
  follows the music import card (`music-card`) with path field, coverage, status
  and `music-import-button` (`launcher/src/screens.rs:2296-2771`,
  `launcher/src/screens.rs:2453-2561`, `launcher/src/app.rs:1637-1661`,
  `reports/launcher/phase71-report.md:60-71`,
  `reports/launcher/phase72-report.md:57-65`).
- The Extras page also contains in compact and desktop layout the
  help/info card (`help-info`) with the sections `help-modes`
  (Express/Full/BYOD), `help-paths` (saves/logs), `help-legal` (GPL v3,
  game data and HD assets not licensed) and `help-contact`
  (`launcher/src/screens.rs:3187-3240`, calls
  `launcher/src/screens.rs:3332` and `launcher/src/screens.rs:3394`). The
  i18n UI exists: page titles and navigation go through `i18n::t`
  (`launcher/src/app.rs:110-112`, `launcher/src/app.rs:3613-3636`, catalog
  `launcher/src/i18n.rs:53-77`, `launcher/src/i18n.rs:247-252`), the language
  choice in screen `Settings` writes `language` via `language-de-button` /
  `language-en-button` into the StateDoc (`launcher/src/screens.rs:1352-1368`,
  `launcher/src/app.rs:2388-2404`; tests
  `settings_page_contains_language_buttons` in `launcher/tests/i18n.rs:288`,
  `language_actions_update_state_and_state_doc` in
  `launcher/tests/i18n.rs:309`, `page_titles_and_nav_keys_translate_for_en_and_de`
  in `launcher/tests/i18n.rs:192`). The texts of the help/info card itself,
  however, remain statically German in the code: `help_info_card(compact)` takes no
  language and passes fixed German strings
  (`launcher/src/screens.rs:3187-3240`, sections `:3196-3237`).
- The engine catalog `engine_versions.json` is generated by
  `scripts/generate_release_catalog.py` from GitHub releases
  (`scripts/generate_release_catalog.py:2-15`,
  `scripts/generate_release_catalog.py:300`,
  `scripts/generate_release_catalog.py:369-384`); the release workflow calls the
  generator with `--engine-output dist/engine_versions.json`
  (`.github/workflows/release.yml:212-219`). The Engine screen reads the real
  catalog from cache, install or working folder and reports a missing
  file with `engine catalog: no engine_versions.json found`
  (`launcher/src/app.rs:291-332`, `launcher/src/screens.rs:1655-1663`).
  Versions without a `files` manifest remain visible but cannot be selected
  (`launcher/src/services/engine_versions.rs:38-40`,
  `launcher/src/services/engine_versions.rs:596-600`). The HD versions screen,
  in contrast, reads the real `hd_versions.json` catalog from cache, installation
  or working folder and the installed version from StateDoc or `hd.json`,
  without demo fallback (`launcher/src/app.rs:543-613`,
  `launcher/src/screens.rs:1661-1763`; tests
  `production_catalog_has_nine_versions_three_selectable_six_incomplete` in
  `launcher/tests/versions_hd.rs:102` and
  `missing_catalog_shows_error_with_zero_rows` in
  `launcher/tests/versions_hd.rs:161`).
- The tabs `Logs`, `Versions` and `Engine` are hidden on other pages
  and shown only on their respective active page (`launcher/src/app.rs:2135-2145`).

## Modules

`launcher/src/services/mod.rs:1-22` exports 22 modules:

| Module | Task | Evidence |
| --- | --- | --- |
| `archive` | Safe ZIP/tar.gz extraction with path, symlink, duplicate and size protection; rejects Windows-reserved names (`CON`, `PRN`, `AUX`, `NUL`, `COM1`..`COM9`, `LPT1`..`LPT9`, also with suffix) as well as a dot or space at segment end; rename only after success. | `launcher/src/services/archive.rs:1-2`, `launcher/src/services/archive.rs:12`, `launcher/src/services/archive.rs:28`, `launcher/src/services/archive.rs:38`, `launcher/src/services/archive.rs:167`, `launcher/src/services/archive.rs:278`, `launcher/src/services/archive.rs:474`, `launcher/src/services/archive.rs:501`, `reports/launcher/phase2-archive.md:8-16`, `reports/launcher/archive-reserved-report.md` |
| `build` | Self-build of the engine from a local repo folder: source/toolchain preflight, start as its own process tree with log, lock and cancel, artifact check and return as local engine version (`official_build=false`), without writing into the installation. | `launcher/src/services/build.rs:1-8`, `launcher/src/services/build.rs:191`, `launcher/src/services/build.rs:272`, `launcher/src/services/build.rs:385`, `launcher/src/services/build.rs:602`, `launcher/src/services/build.rs:758`, `reports/launcher/phase74-report.md:11-61` |
| `catalog` | HD version catalog `hd_versions.json`, offline cache, delta computation and version switch with staging/rollback. | `launcher/src/services/catalog.rs:1-39`, `launcher/src/services/catalog.rs:436-481`, `launcher/src/services/catalog.rs:794-809`, `launcher/src/services/catalog.rs:1048-1066` |
| `components` | On-demand components: requirement per feature, pipeline component manifest, versioned cache, SHA-256 check, status and repair. | `launcher/src/services/components.rs:1-2`, `launcher/src/services/components.rs:12-92`, `launcher/src/services/components.rs:126-284`, `launcher/src/services/components.rs:385-458`, `launcher/src/services/components.rs:595-714`, `reports/launcher/phase61-report.md:10-38` |
| `download` | Download with disk space check before the network attempt (`check_space`), size check, SHA-256, `.part` resume and retry; target is created only after the check. | `launcher/src/services/download.rs:1-4`, `launcher/src/services/download.rs:192`, `launcher/src/services/download.rs:208`, `launcher/src/services/download.rs:229`, `launcher/src/services/pipeline.rs:833`, `launcher/tests/download_space.rs:19`, `launcher/tests/download_space.rs:46`, `reports/launcher/phase2-download.md:8-20`, `reports/launcher/download-space-report.md` |
| `engine` | Read/write `scummvm.ini` (`[comi]`), start engine, status/exit/log and terminate the process tree. | `launcher/src/services/engine.rs:1-2`, `launcher/src/services/engine.rs:210-232`, `launcher/src/services/engine.rs:307`, `launcher/src/services/engine.rs:398` |
| `engine_versions` | Engine catalog `engine_versions.json` (generated by `scripts/generate_release_catalog.py` from GitHub releases), file hash plan and file-by-file engine update with rollback. | `launcher/src/services/engine_versions.rs:1-48`, `launcher/src/services/engine_versions.rs:584`, `launcher/src/services/engine_versions.rs:768-786`, `scripts/generate_release_catalog.py:300`, `.github/workflows/release.yml:212-219` |
| `game` | Game detection: required file list, validation, Steam/GOG candidates and path normalization. | `launcher/src/services/game.rs:1-13`, `launcher/src/services/game.rs:24-128` |
| `install` | Express installation: check game folder, load engine and HD packages, check pack, write state and INI. | `launcher/src/services/install.rs:1-2`, `launcher/src/services/install.rs:50-81`, `launcher/src/services/install.rs:435-444`, `launcher/src/services/install.rs:649-653` |
| `json` | Own small JSON reader/writer without additional Serde dependency. | `launcher/src/services/json.rs:1`, `reports/launcher/phase2-services.md:10-14` |
| `lock` | Lock file per working folder with stale detection and release on drop. | `launcher/src/services/lock.rs:1`, `launcher/src/services/lock.rs:9-54`, `reports/launcher/phase2-archive.md:17-21` |
| `logpreview` | Deliver log sources redacted and capped at `max_bytes` as `LogView` display entries with state `Present`/`Missing`/`Skipped`, without ZIP and without system info. | `launcher/src/services/logpreview.rs:1-4`, `launcher/src/services/logpreview.rs:9`, `launcher/src/services/logpreview.rs:16`, `launcher/src/services/logpreview.rs:27` |
| `manifest` | Parser for `release.json` and `hd_packages.json` with schema version and required fields. | `launcher/src/services/manifest.rs:1-11`, `launcher/src/services/manifest.rs:229`, `launcher/src/services/manifest.rs:321` |
| `music` | CD music import: read cue map, count OST coverage, ensure ffmpeg on demand via `Feature::MusicFfmpeg`, start `convert_ost.py` without shell as child process and write result into state. | `launcher/src/services/music.rs:1-3`, `launcher/src/services/music.rs:51`, `launcher/src/services/music.rs:69`, `launcher/src/services/music.rs:75`, `launcher/src/services/music.rs:91`, `launcher/src/services/music.rs:104`, `launcher/src/services/music.rs:126`, `launcher/src/services/music.rs:163`, `launcher/src/services/music.rs:214`, `launcher/src/services/music.rs:219`, `launcher/src/services/music.rs:239`, `reports/launcher/phase72-report.md:25-45` |
| `packcheck` | Build/read `hd.json`, count/check components, accept BYOD folders and validate pack against directory. | `reports/launcher/phase2-patch.md:36-53` |
| `patch` | Read patch manifest, check package SHA, apply patch chain idempotently via `.patches` and roll back on error. | `reports/launcher/phase2-patch.md:12-34` |
| `pipeline` | Full upscaler bridge: config mapping, JSON line events, preflight, child process with argument list, lock, cancel only of its own process tree, resume and result storage. | `launcher/src/services/pipeline.rs:1-3`, `launcher/src/services/pipeline.rs:14-33`, `launcher/src/services/pipeline.rs:285`, `launcher/src/services/pipeline.rs:692`, `launcher/src/services/pipeline.rs:871-884`, `launcher/src/services/pipeline.rs:950`, `launcher/src/services/pipeline.rs:1137`, `launcher/src/services/pipeline.rs:1229-1252`, `reports/launcher/phase63-report.md:7-14` |
| `platform_caps` | Capability matrix per target platform: `Desktop`/`Android`, four desktop capabilities (`full_upscaler`, `self_build`, `local_videos`, `music_conversion`), host detection and `id`. | `launcher/src/services/platform_caps.rs:1-5`, `launcher/src/services/platform_caps.rs:9`, `launcher/src/services/platform_caps.rs:16`, `launcher/src/services/platform_caps.rs:24`, `launcher/src/services/platform_caps.rs:31`, `launcher/src/services/platform_caps.rs:40`, `launcher/src/services/platform_caps.rs:48`, `launcher/src/services/platform_caps.rs:57`, `reports/launcher/phase75-report.md:9-21` |
| `report` | Collect log sources, redact user/home/UNC, build ZIP report (64 KiB per log, 512 KiB ZIP) and issue URL. | `launcher/src/services/report.rs:1-5`, `launcher/src/services/report.rs:15-19`, `launcher/src/services/report.rs:419-437`, `launcher/src/services/report.rs:533` |
| `state` | Versioned state `comi-hd-state.json` (schema 1), parse, read and write atomically; optional video status map, music field and upscaler result file. | `launcher/src/services/state.rs:1`, `launcher/src/services/state.rs:8-21`, `launcher/src/services/state.rs:52-87`, `launcher/src/services/state.rs:126-190`, `launcher/src/services/state.rs:193-300`, `launcher/src/services/state.rs:302-369`, `launcher/src/services/state.rs:371-490` |
| `updater` | Update check via GitHub redirect/API fallback, self-update helper, rollback list and rollback flow. | `launcher/src/services/updater.rs:1-12`, `launcher/src/services/updater.rs:221-227`, `launcher/src/services/updater.rs:1346-1427`, `launcher/src/services/updater.rs:1715`, `launcher/src/services/updater.rs:2330` |
| `videos` | 4K cutscenes from archive.org (`COMI_4k`): fetch metadata, filter on `source=original`, check name `<SAN>.mp4`, download resume-capable into `hd/videos`, check size and optional MD5. | `launcher/src/services/videos.rs:1-6`, `launcher/src/services/videos.rs:17-19`, `launcher/src/services/videos.rs:40-49`, `launcher/src/services/videos.rs:136-179`, `launcher/src/services/videos.rs:315-413`, `launcher/src/services/videos.rs:428`, `reports/launcher/phase71-report.md:10-35` |

## State and paths

- `comi-hd-state.json` has schema 1 and stores `launcher_version`,
  `engine_version`, `engine_file_hashes`, `hd_version`, `hd_path`, `components`,
  `patches` and `official_build` (`launcher/src/services/state.rs:8-21`,
  `launcher/src/services/state.rs:52-87`, `launcher/src/services/state.rs:310-338`).
  Old states without new fields are readable (`reports/launcher/phase55-report.md:12-18`,
  `reports/launcher/phase51-report.md:24-25`).
- The optional field `videos` (`filename -> loaded|present`) is read
  and written as part of the state; missing/`null` counts as an empty map, schema
  and existing fields are preserved (`launcher/src/services/state.rs:126-190`,
  `reports/launcher/phase71-report.md:37-42`).
- The optional field `music` (`status`, `covered`, `missing`, `total`,
  `ost_dir`) is read and written as part of the state; missing/`null` counts
  as empty, schema `1` and all other fields are preserved
  (`launcher/src/services/state.rs:193-300`,
  `reports/launcher/phase72-report.md:17-24`).
- The upscaler result is stored as its own atomically written file
  `comi-hd-upscaler.json` next to `comi-hd-state.json`
  (`launcher/src/services/state.rs:371-490`, `reports/launcher/phase63-report.md:15`).
- Writing is atomic via a neighboring `.tmp` file with `sync_all` and
  subsequent rename (`launcher/src/services/state.rs:340-369`).
- The installation lock and the engine start lock use the same path
  `<state>.lock` (`launcher/src/services/install.rs:443-444`,
  `launcher/src/services/engine.rs:220-222`,
  `reports/launcher/phase33-engine.md:30-34`).
- The window size is stored in `window.txt` under
  `$XDG_CONFIG_HOME/comi-hd-launcher` or `$HOME/.config/comi-hd-launcher`;
  allowed are 420..8192 x 320..8192 points (`launcher/src/app.rs:1968-1999`).
- Catalog caches are named `hd_versions.json` and `engine_versions.json` in
  the cache folder (`launcher/src/services/catalog.rs:57`,
  `launcher/src/services/catalog.rs:480-481`,
  `launcher/src/services/engine_versions.rs:67`,
  `launcher/src/services/engine_versions.rs:377-378`).
- Self-update staging lives under `.comi-update`, the result under
  `.comi-update-result.json`; rollback staging under `.comi-rollback`
  (`launcher/src/services/updater.rs:1073-1074`,
  `launcher/src/services/updater.rs:1577`). The next launcher start reads and
  clears the update result and shows the hint in the Update tab
  (`launcher/src/app.rs:1961-1966`, `launcher/src/app.rs:2096-2106`).
- `scummvm.ini` is preserved line by line; only `hd_enabled`, `hd_path` and
  `hq_music` in `[comi]` are replaced or added, other sections remain
  (`launcher/src/services/engine.rs:107-199`,
  `reports/launcher/phase33-engine.md:15-19`).
- Engine log and status file are fields of `EngineRequest` and are set by the
  caller; the engine binary is started with `--config`, `--path`, extras and
  `comi` (`launcher/src/services/engine.rs:210-232`,
  `launcher/src/services/engine.rs:307-326`).
- The update helper ships as its own binary `launcher/src/bin/update_helper.rs`,
  waits for the launcher to end, backs up the old binary under
  `.comi-update/launcher.backup`, swaps atomically, checks SHA-256 and writes a
  JSON result (`launcher/src/bin/update_helper.rs:3-18`,
  `reports/launcher/phase52-report.md:15-21`).

## On-demand components

- There are six components: `engine`, `hd-express`, `full-pipeline`,
  `alpha-bleed`, `ffmpeg`, `videos`; six features (`base-engine`,
  `express-hd`, `full-pipeline`, `alpha-bleed`, `music-ffmpeg`, `videos`) map
  their requirement to them (`launcher/src/services/components.rs:12-92`).
- The pipeline component manifest `setup_wizard/pipeline_components.json`
  (schema 1) lists ten entries (e.g. `pipeline-python`, `pipeline-code`,
  `nutcracker`, `realesrgan-ncnn-vulkan`, models, `torch`, `ffmpeg`,
  optional `kaggle-cli`); incomplete required entries are not
  installed (`setup_wizard/pipeline_components.json:1-10`,
  `launcher/src/services/components.rs:126-284`,
  `launcher/src/services/components.rs:595-714`,
  `reports/launcher/phase61-report.md:10-48`).
- No component is part of the launcher binary or release; the launcher folder
  contains no Python, model or tool files (`launcher/src/services/components.rs:1-2`,
  `reports/launcher/phase2-components.md:35-36`).
- The cache path is `<cache>/<target_dir|component>/<version>/<file>`
  (`launcher/src/services/components.rs:108-124`,
  `launcher/src/services/components.rs:322-328`). The cache base depends on the
  OS: `LOCALAPPDATA/comi-hd-launcher/cache`,
  `~/Library/Caches/comi-hd-launcher` or
  `XDG_CACHE_HOME/comi-hd-launcher` or `~/.cache/comi-hd-launcher`
  (`launcher/src/services/components.rs:305-320`).
- `status` distinguishes `present`, `missing`, `corrupt` (size or SHA-256
  wrong) and `outdated` (different version in cache)
  (`launcher/src/services/components.rs:287-303`,
  `launcher/src/services/components.rs:330-358`,
  `reports/launcher/phase2-components.md:12-20`).
- `ensure_feature` downloads only missing, corrupt or outdated components via
  an injected fetcher, checks size and SHA-256 itself and renames into the cache
  only afterwards (`launcher/src/services/components.rs:385-458`,
  `reports/launcher/phase2-components.md:17-20`).
- `usage_bytes` and `status_report` provide usage and status per component
  (`launcher/src/services/components.rs:360-366`,
  `launcher/src/services/components.rs:460-472`).
- Without network only already installed components are usable; the plan requires
  clear display and retry (`docs/LAUNCHER_PLAN.md:484`,
  `reports/launcher/phase2-components.md:32-33`).

## Music import

- `launcher/src/services/music.rs` reads the cue-to-OST mapping from
  `tools/music_map/hq_music_map.json` (`MUSIC_MAP_REL_PATH`
  `launcher/src/services/music.rs:13`, `parse_map`
  `launcher/src/services/music.rs:51`, `read_map`
  `launcher/src/services/music.rs:69`); an entry needs a non-empty
  `ost`. `ost_source_for` (`launcher/src/services/music.rs:75`) searches FLAC/MP3
  with underscore and space spelling, `analyze_coverage`
  (`launcher/src/services/music.rs:91`) counts `total`, `covered` and `missing`.
- `ensure_ffmpeg` (`launcher/src/services/music.rs:104`) downloads exclusively
  via `components::ensure_feature(..., Feature::MusicFfmpeg, ...)` and returns
  the cache directories for the child process `PATH`. `import_ost`
  (`launcher/src/services/music.rs:163`) checks OST folder, game folder and
  `tools/music_map/convert_ost.py` (`CONVERT_SCRIPT_REL_PATH`
  `launcher/src/services/music.rs:14`), computes coverage, starts
  `python3 convert_ost.py <ost_dir> <game_dir>` via `Command` without shell
  (`run_convert_ost` `launcher/src/services/music.rs:126`, `PATH` with
  ffmpeg cache first `launcher/src/services/music.rs:128`) and afterwards writes
  `MusicState` with status `konvertiert` into the state. `load_ffmpeg_specs`
  (`launcher/src/services/music.rs:214`), `repo_root`
  (`launcher/src/services/music.rs:219`) and `default_python`
  (`launcher/src/services/music.rs:239`) provide spec, repo root and
  Python name.
- The state remains schema `1`; the optional field `music` and its types
  are in `launcher/src/services/state.rs:193-300`.
- `ExtrasUi` carries `music`, `music_path`, `music_report` and `music_error`
  (`launcher/src/app.rs:557-560`), reads the state field in `production`
  (`launcher/src/app.rs:593-597`) and shows 68 of 125 cues in the demo case
  (`launcher/src/app.rs:669-680`). `ExtrasUi::import_music`
  (`launcher/src/app.rs:802-856`) builds the request, loads the ffmpeg specs from
  `setup_wizard/pipeline_components.json`, uses the download fetcher and
  writes success/error into the UI; `extras_music_action`
  (`launcher/src/app.rs:1466-1472`) sets the `Stage`.
- `extras_music_card` (`launcher/src/screens.rs:2439-2547`) shows title,
  path field (`music-path-field`), coverage (`music-coverage`), status
  (`music-status`), optional report/error and `music-import-button`; on
  Desktop field and button are in one row, compact below each other. The
  card follows the video card in both Extras layouts
  (`launcher/src/screens.rs:2636`, `launcher/src/screens.rs:2695`).
- Tests: `launcher/tests/music.rs` contains five integration tests
  (`launcher/tests/music.rs:101`, `launcher/tests/music.rs:122`,
  `launcher/tests/music.rs:195`, `launcher/tests/music.rs:235`,
  `launcher/tests/music.rs:252`): fixture coverage 2 of 3, real
  `convert_ost.py` with fake ffmpeg and preserved existing WAV, missing
  ffmpeg spec, unchanged repo map with 125 cues and dump tree of the
  music controls. The builder state of the report names 248 passed tests
  (`reports/launcher/phase72-report.md:126-137`).
- Limit: the repo entry `ffmpeg` in
  `setup_wizard/pipeline_components.json` is still incomplete; a
  real import returns a clear error message and loads nothing until it is completed
  (`reports/launcher/phase72-report.md:108-116`). The
  fixture tests provide a complete spec; a real import run with
  complete ffmpeg spec and an interactive GUI click are not measured.

## Self-build service

- `launcher/src/services/build.rs` is the service core for a self-build from
  a local repo folder (`scummvm/fork` and `build/build-all.sh`).
  `BuildSource` (`launcher/src/services/build.rs:32`) and `check_source`
  (`launcher/src/services/build.rs:191`) check the paths and read commit SHA,
  ref and dirty status via `git` without shell; missing paths are named, a
  non-git folder and local changes produce warnings.
- `check_toolchain_with_path` (`launcher/src/services/build.rs:272`) and
  `check_toolchain` (`launcher/src/services/build.rs:293`) search for `gcc` or
  `clang`, `make`, `cmake`, `pkg-config`, `git` and `bash` in `PATH`; missing
  tools are listed individually in `missing`, nothing is installed afterwards.
  `preflight` (`launcher/src/services/build.rs:304`) provides source and
  toolchain report.
- `start_build` (`launcher/src/services/build.rs:602`) acquires the `Lock` on
  `lock_path`, writes stdout/stderr to `log_path` and starts exactly
  `bash build/build-all.sh native` with `current_dir` on the source, without
  shell and without user text in the command; `platform::configure_process_group`
  sets its own process tree. `BuildSession`
  (`launcher/src/services/build.rs:594`) offers `pid`
  (`launcher/src/services/build.rs:649`), `log_path`
  (`launcher/src/services/build.rs:653`), `poll`
  (`launcher/src/services/build.rs:669`), `wait`
  (`launcher/src/services/build.rs:687`) and `cancel`
  (`launcher/src/services/build.rs:700`); `cancel` terminates only its own
  process group (TERM, 2 s grace, KILL), `Drop`
  (`launcher/src/services/build.rs:742`) cleans up a running own tree.
  `read_log` (`launcher/src/services/build.rs:537`), `read_log_tail`
  (`launcher/src/services/build.rs:545`) and `read_progress`
  (`launcher/src/services/build.rs:578`) read log and progress (`Step
  N/M`, percent) without locking.
- `detect_format` (`launcher/src/services/build.rs:309`) detects ELF, PE and
  Mach-O magic (incl. fat variants), `parse_version`
  (`launcher/src/services/build.rs:335`) extracts a version,
  `check_artifact` (`launcher/src/services/build.rs:385`) checks file and
  format, starts `<artifact> --version` with `VERSION_TIMEOUT`
  (`launcher/src/services/build.rs:25`, 10 s) and returns size, version and
  SHA-256; `default_artifact_path` (`launcher/src/services/build.rs:528`) chooses
  `build/out/scummvm` or `scummvm.exe` on Windows, `check_build_artifact`
  (`launcher/src/services/build.rs:533`) checks this default artifact.
- `adopt_at` (`launcher/src/services/build.rs:1086`) and `adopt`
  (`launcher/src/services/build.rs:1118`) validate commit SHA, version and
  SHA-256 and return `BuildResult` with `official_build=false`,
  `engine_version`, `build_time`, `commit_sha`, `ref_name`, format,
  artifact hash and path. The service `adopt` itself writes nothing into
  the installation, no state file and no `scummvm.ini`; adoption happens in the app layer through `adopt_build_artifact`
  (`launcher/src/app.rs:3130-3152`), which installs the checked artifact as
  engine binary and writes `official_build=false`, `engine_version` and
  file hash into `comi-hd-state.json`
  (`persist_adopted_state`, `launcher/src/app.rs:3104-3126`). The Build screen
  is wired: source/preflight (`build-preflight-button`), start
  (`build-start-button`) and cancel (`build-cancel-button`) are connected to
  `build_preflight_action`, `build_start_action`, `build_cancel_action`
  (`launcher/src/screens.rs:1765-2025`, `launcher/src/app.rs:3213-3341`); after
  success `apply_build_exit` adopts the artifact (`launcher/src/app.rs:3154-3208`,
  status line `build-adopted` in `launcher/src/screens.rs:1795-1806`). Tests
  for this: `build_tree_contains_required_keys` in
  `launcher/tests/build_screen.rs:59`,
  `successful_build_adopts_artifact_into_install_and_state` in
  `launcher/tests/build_adopt.rs:165` and
  `missing_or_invalid_artifact_leaves_install_untouched_and_reports_error` in
  `launcher/tests/build_adopt.rs:252`.
- Tests: `launcher/tests/self_build.rs` has six integration tests
  (`launcher/tests/self_build.rs:143`, `launcher/tests/self_build.rs:169`,
  `launcher/tests/self_build.rs:212`, `launcher/tests/self_build.rs:249`,
  `launcher/tests/self_build.rs:319`, `launcher/tests/self_build.rs:388`) for
  source check, toolchain, artifact formats, fixture build with `adopt`,
  cancel/lock and failing build; the fixture build is restricted to Linux
  x86_64 and uses an embedded ELF binary. The builder state
  of the report names 249 passed tests
  (`reports/launcher/phase74-report.md:129-135`). A real build via the
  launcher, PE/Mach-O execution and Windows/MSYS2/WSL are not measured.
  Remote tarball sources (phase 7.4b) exist: `fetch_remote_source`
  (`launcher/src/services/build.rs:531-539`, implementation `:475-529`) loads
  and extracts the source tarball, and `build_preflight_action` uses the path
  for remote refs (`launcher/src/app.rs:3221-3229`; tests
  `remote_source_downloads_extracts_builds_and_adopts_tarball` in
  `launcher/tests/self_build.rs:630` and
  `remote_source_reports_missing_script_missing_fork_and_bad_archive` in
  `launcher/tests/self_build.rs:737`).

## Capability matrix

- `launcher/src/services/platform_caps.rs` defines `Platform`
  (`launcher/src/services/platform_caps.rs:9`) with `Desktop` (default,
  `launcher/src/services/platform_caps.rs:11`) and `Android`
  (`launcher/src/services/platform_caps.rs:12`), `host()`
  (`launcher/src/services/platform_caps.rs:16`, via
  `cfg!(target_os = "android")`) and `id()`
  (`launcher/src/services/platform_caps.rs:24`). `Capabilities`
  (`launcher/src/services/platform_caps.rs:40`) carries `full_upscaler`,
  `self_build`, `local_videos` and `music_conversion`;
  `Platform::capabilities` (`launcher/src/services/platform_caps.rs:31`)
  returns all four `true` on Desktop (`Capabilities::desktop`
  `launcher/src/services/platform_caps.rs:48`) and all four
  `false` on Android (`Capabilities::android` `launcher/src/services/platform_caps.rs:57`).
  The core services remain unchanged according to the module doc
  (`launcher/src/services/platform_caps.rs:1-5`).
- `Page::available_on` (`launcher/src/app.rs:39-45`) blocks `Upscaler` via
  `full_upscaler` and `Extras` via `local_videos || music_conversion`; all
  other pages remain available. `Page::all_for`
  (`launcher/src/app.rs:48-53`) filters `Page::ALL`. `nav_row` delegates with
  `Platform::host()` to `nav_row_for` (`launcher/src/app.rs:2131-2135`), which
  iterates over `Page::all_for(platform)` (`launcher/src/app.rs:2142`). On
  Desktop navigation remains unchanged. Self-build has no own screen yet;
  the capability is only prepared in the matrix.
- `screens::screen` (`launcher/src/screens.rs:269-271`) delegates with
  `Platform::host()` to `screen_for` (`launcher/src/screens.rs:273-295`), which
  returns unavailable pages as `unavailable_screen`
  (`launcher/src/screens.rs:298-333`); for `Extras`, `EXTRAS.disabled` appears
  (`launcher/src/screens.rs:302`), for `Upscaler` the Upscaler notice
  (`launcher/src/screens.rs:303`). On Desktop the screen selection remains
  unchanged.
- Tests: the module contains three unit tests
  (`launcher/src/services/platform_caps.rs:72`,
  `launcher/src/services/platform_caps.rs:79`,
  `launcher/src/services/platform_caps.rs:89`) for default Desktop, all four
  capabilities on Desktop and exactly four `false` on Android; they run in
  lib and bin. The builder state names 260 passed tests, 0 failed
  (`reports/launcher/phase75-report.md:46-51`). An Android build,
  Android run or emulator check is not measured.

## Building and testing via `launcher/cargo.sh`

- `launcher/cargo.sh` is the only invocation path for launcher builds; the reason is
  the OOM risk of parallel Rune builds on the host
  (`launcher/cargo.sh:2-5`, `reports/launcher/build-lock.md:3-22`).
- The wrapper serializes runs via `flock` on
  `$COMI_BUILD_LOCK` (default `/opt/data/projects/comi-hd/autopilot/build.lock`),
  uses `CARGO_TARGET_DIR=/opt/data/cache/rune-target-launcher`,
  `CARGO_BUILD_JOBS=1`, `CARGO_PROFILE_DEV_DEBUG=0`,
  `CARGO_PROFILE_TEST_DEBUG=0`, `CARGO_INCREMENTAL=0` and sets
  `VK_ICD_FILENAMES` to the SwiftShader ICD by default
  (`launcher/cargo.sh:7-27`).
- Common commands are `./launcher/cargo.sh check`,
  `./launcher/cargo.sh test --bin comi-hd-launcher`,
  `./launcher/cargo.sh run -- --selftest`,
  `./launcher/cargo.sh run -- --headless --page <id> --state <id> --size WxH --out <png>`,
  `./launcher/cargo.sh run -- --dump-tree --page <id> --state <id>` and
  `./launcher/cargo.sh test --test <suite>` (`reports/launcher/build-lock.md:25-27`,
  `reports/launcher/phase55-report.md:81-93`,
  `launcher/src/main.rs:155-157`).
- The integration test suites under `launcher/tests/` include
  `smoke`, `snapshots`, `version_catalog`, `engine_versions`,
  `engine_rollback`, `update_check`, `update_apply`, `update_rollback`,
  `catalog_freshness`, `download_space`, `versions_sicht`, `pipeline_components`,
  `upscaler`, `videos`, `music` and `self_build` (`reports/launcher/phase55-report.md:81-93`,
  `reports/launcher/phase54-report.md:55-68`,
  `reports/launcher/phase61-report.md:52-58`,
  `reports/launcher/phase63-report.md:22-33`,
  `reports/launcher/phase71-report.md:80-110`,
  `reports/launcher/phase72-report.md:69-93`,
  `reports/launcher/phase74-report.md:63-97`,
  `reports/launcher/phase75-report.md:37-42`).
- The new services have their own targeted test invocations:
  `./launcher/cargo.sh test --test download_space` (disk space check before
  download, 2 cases) and `./launcher/cargo.sh test --lib services::archive`
  (archives including Windows-reserved names and dot/space at
  segment end, 5 cases; `launcher/tests/download_space.rs:19`,
  `launcher/tests/download_space.rs:46`, `launcher/src/services/archive.rs:474`,
  `launcher/src/services/archive.rs:501`,
  `reports/launcher/download-space-report.md`,
  `reports/launcher/archive-reserved-report.md`).
- Selftest checks element nodes (`nav-home`, `nav-setup`, `nav-settings`,
  `play-button`) and report redaction (`launcher/src/main.rs:159-189`).
- The snapshot test checks six pages with 1 % pixel tolerance
  (`launcher/tests/snapshots.rs:136-160`); the Settings baseline
  `settings-640x400.png` was updated to the current render
  (`reports/launcher/build-settings-snapshot-report.md`), the Logs baseline
  remains listed there as an open point.
- Headless requires a Vulkan ICD; in environments without a system ICD the
  binary sets `VK_ICD_FILENAMES` to SwiftShader or Lavapipe via re-exec, if
  present (`launcher/src/main.rs:191-227`, `launcher/cargo.sh:18`).
- Builder evidence according to phase reports: `launcher/cargo.sh check` exit 0;
  `launcher/cargo.sh test` exit 0 with 260 passed tests (85 lib unit tests,
  96 bin unit tests, 0 tests in `update_helper`, 79 integration tests incl.
  `smoke` 4/4 and `snapshots` 1/1, 0 doc tests; 0 failed)
  (`reports/launcher/phase75-report.md:44-51`,
  `reports/launcher/phase74-report.md:129-140`,
  `reports/launcher/phase72-report.md:126-137`).
  Headless tests ran with the existing SwiftShader ICD via
  `VK_ICD_FILENAMES`/`LD_LIBRARY_PATH`; the `LICENSES/` folder missing in the
  sparse worktree was materialized via `git sparse-checkout add LICENSES`
  (`reports/launcher/phase71-report.md:137-153`,
  `reports/launcher/phase75-report.md:57-61`).

## Rune pin and platform spike

- Rune is pinned to commit `10bb7a6ce9b1091a23865652ffe6fefdb19ce8fd`;
  the pin is in `launcher/RUNE_REV` and in the git construct in
  `launcher/Cargo.toml` (`launcher/RUNE_REV:1`, `launcher/Cargo.toml:12`,
  `reports/launcher/phase0-rune-spike.md:3-8`).
- All four `[patch.crates-io]` entries `wgpu`, `wgpu-hal`, `naga` and
  `parley_engine` point to the same Rune commit
  (`launcher/Cargo.toml:16-20`, `reports/launcher/phase0-rune-spike.md:6`).
- The Rune features are limited to `embedded-fonts` and `json`
  (`launcher/Cargo.toml:12`, `reports/launcher/phase0-rune-spike.md:8`); full
  default features or `devtools` led to OOM on the host
  (`reports/launcher/phase0-rune-spike.md:32`).
- The Rust toolchain is `stable` with profile `minimal`
  (`launcher/rust-toolchain.toml:1-3`); phase 0 measured `rustc 1.100.1`
  (`reports/launcher/phase0-rune-spike.md:7`).

### Platform spike

- The headless path uses `Gpu::headless()`, `Renderer::new`, `Offscreen::new`,
  `Renderer::render_runtime_to_offscreen`, `Offscreen::read` and
  `render::write_png` (`reports/launcher/phase0-rune-spike.md:12`,
  `launcher/src/main.rs:229-257`).
- Rune's `HeadlessStepper` was deliberately not used: in the pinned rev the
  combination `debug_assertions + json` without `devtools/test` returns a stub, and
  `devtools` led to OOM (`reports/launcher/phase0-rune-spike.md:13`).
- The element tree comes from `Runtime::elements()`; `tree_json` is
  `pub(crate)` in this rev, so the CLI prints `index / role / path / rect / key / label /
  text` per element (`reports/launcher/phase0-rune-spike.md:14`,
  `launcher/src/main.rs:267-338`).
- Phase 0 proved with exit 0: `cargo check`, `cargo test` (5 unit tests plus
  smoke test), `--selftest` (`selftest ok: page=home elements=5`) and
  `--headless` on `home` at 640x400 with PNG signature `89504e470d0a1a0a`
  (`reports/launcher/phase0-rune-spike.md:16-28`).
- Without system Vulkan ICD, phase 0 used SwiftShader via re-exec with
  `VK_ICD_FILENAMES`; this is a host workaround, not a UI dependency
  (`reports/launcher/phase0-rune-spike.md:32-33`,
  `launcher/src/main.rs:191-227`).
- Phase 0.3 (folder dialog, process start/tree, tray, URL opening,
  notifications, window icon) was not checked in the spike; `x11` was not
  enabled for RAM reasons (`reports/launcher/phase0-rune-spike.md:35-40`).
  As a platform shim, `platform/mod.rs` exists in the meantime with process group,
  signal tree and `process_alive` (`launcher/src/platform/mod.rs:1-66`); the
  update helper has its own `process_alive` check
  (`launcher/src/bin/update_helper.rs:75-95`). Folder dialog, tray, URL opening,
  notifications and window icon are not evidenced in the launcher code.

## Limits and non-goals

- Non-goals of this round: no Android build of engine or launcher, no
  local full upscaler on Android/iOS, no network functions or downloads
  in the ScummVM tab, no softening of the mandatory patch and no
  Monkey Island files in the repo (`docs/LAUNCHER_PLAN.md:149-156`).
- Real GitHub responses, redirect chains and the release workflow on a
  real runner are not measured; the tests use fixtures without network
  (`reports/launcher/phase51-report.md:90-93`,
  `reports/launcher/phase54-report.md:114-124`).
- The real Windows behavior of a locked EXE and tasklist check is only
  simulated via test hooks, not run on Windows
  (`reports/launcher/phase52-report.md:103-105`).
- The UI is only partially wired to the services. Still open are the
  primary `action-button` flows in `Setup`, `Packs` and `Settings`
  (`launcher/src/screens.rs:1151`, `launcher/src/screens.rs:1354`,
  `launcher/src/screens.rs:1481`). Wired in the meantime are the BYOD check
  (`launcher/src/screens.rs:1013-1095`, `launcher/src/app.rs:1933-1939`), the
  Express installation in screen `Setup` (`setup-express-button`,
  `setup-express-status` in `launcher/src/screens.rs:834-967`, action
  `setup_express_action` in `launcher/src/app.rs:2224-2234`; test
  `express_action_installs_fixture_and_writes_report_and_state` in
  `launcher/tests/express_setup.rs:308`), the real HD version catalog with
  `version-switch-button` -> `hd_switch_action` -> `catalog::switch_version`
  (`launcher/src/app.rs:543-613`, `launcher/src/screens.rs:1661-1763`,
  `launcher/src/screens.rs:2122-2123`, `launcher/src/app.rs:1016-1087`; tests
  `hd_switch_action_without_target_or_confirmation_sets_error_and_never_loads`
  in `launcher/tests/versions_hd.rs:278` and
  `switch_report_and_error_are_visible_on_versions_screen` in
  `launcher/tests/versions_hd.rs:313`), the i18n UI with page titles/navigation
  via `i18n::t` and language choice via `language-de-button`/`language-en-button`
  into the StateDoc (`launcher/src/i18n.rs:53-77`,
  `launcher/src/app.rs:110-112`, `launcher/src/screens.rs:1352-1368`,
  `launcher/src/app.rs:2388-2404`; tests in `launcher/tests/i18n.rs:192`, `:288`,
  `:309`), the Build screen with `build-preflight-button`/`build-start-button`/
  `build-cancel-button` (`launcher/src/screens.rs:1765-2025`,
  `launcher/src/app.rs:3130-3341`), the Packs repair button
  (`launcher/src/screens.rs:1482-1485`, `launcher/src/app.rs:1459-1480`),
  Update check/notes link/rollback (`launcher/src/screens.rs:3447-3453`,
  `launcher/src/screens.rs:3477-3490`, `launcher/src/app.rs:2693-2860`) and
  the Logs page with `report-save-button` and `issue-open-button`
  (`launcher/src/screens.rs:1559-1566`, `launcher/src/app.rs:1244-1291`); the
  log preview is wired: `logs()` (`launcher/src/screens.rs:1545`)
  renders `state.report.logs` via `log_preview_window`
  (`launcher/src/screens.rs:699`, calls `launcher/src/screens.rs:1591` and
  `launcher/src/screens.rs:1657`), fed from `refresh_log_preview`
  (`launcher/src/app.rs:1231`).
- The Upscaler screen is wired: start/resume check the preflight,
  hold the machine lock and start `setup_wizard/bridge.py` as an argument list;
  cancel writes the cancellation sentinel and terminates only its own process tree
  (`launcher/src/app.rs:1571-1634`, `launcher/src/screens.rs:2125-2265`,
  `reports/launcher/phase63-report.md:7-14`). The preflight checks
  OS/architecture, GPU/Vulkan, RAM, disk space and components; on errors
  `message()` reports "Stattdessen Express anbieten." and `express_offered` is
  set (`launcher/src/services/pipeline.rs:640-648`,
  `launcher/src/services/pipeline.rs:695-720`,
  `launcher/src/services/pipeline.rs:794-799`); the actual
  Express switch in the UI is missing. The tests of the Upscaler screen use a
  fake helper; a real GUI click run with the bridge is not measured
  (`reports/launcher/phase63-report.md:18`, `reports/launcher/phase63-report.md:39`,
  `reports/launcher/phase71-report.md:137-153`).
- The Extras screen is wired: `extras-refresh-button` fetches the
  archive.org list, `extras-download-button` downloads the selection to `hd/videos`
  and writes the video status into the state; the music import card uses
  the same Extras screen and `extras_music_action`
  (`launcher/src/app.rs:1637-1661`, `launcher/src/screens.rs:2648-2771`,
  `reports/launcher/phase71-report.md:60-71`,
  `reports/launcher/phase72-report.md:57-65`). The i18n UI exists
  (`launcher/src/i18n.rs:53-77`, `launcher/src/app.rs:110-112`), but the texts
  of the help/info card itself are not translated yet: `help_info_card` uses
  fixed German strings and no language parameters
  (`launcher/src/screens.rs:3187-3240`, calls `:3332` and `:3394`; key/text test
  `help_texts_explain_modes_paths_and_legal` in
  `launcher/tests/hilfe_info.rs:71`). The real archive.org response was
  not fetched anew, and an interactive GUI click was not executed
  (`reports/launcher/phase71-report.md:127-133`).
- The Engine tab is wired: it loads the real catalog from cache,
  installation or working folder, reads the installed version from the state
  and calls `switch_engine` on click (`launcher/src/app.rs:213-230`,
  `launcher/src/app.rs:291-332`, `launcher/src/app.rs:486-512`,
  `launcher/src/screens.rs:1560-1665`, `reports/launcher/phase55-report.md:25-48`).
- The catalog `engine_versions.json` is meanwhile generated by
  `scripts/generate_release_catalog.py` from GitHub releases
  (`scripts/generate_release_catalog.py:2-15`,
  `scripts/generate_release_catalog.py:300`,
  `scripts/generate_release_catalog.py:369-384`); the release workflow calls the
  generator with `--engine-output dist/engine_versions.json`
  (`.github/workflows/release.yml:212-219`). If the file is missing, the UI reports
  `engine catalog: no engine_versions.json found`
  (`launcher/src/app.rs:322-330`, `launcher/src/screens.rs:1655-1663`). The
  catalog entries from the release list still carry empty
  `files` manifests; such versions remain visible but are not
  selectable (`launcher/src/services/engine_versions.rs:38-40`,
  `launcher/src/services/engine_versions.rs:596-600`). The HD versions screen,
  in contrast, reads the real `hd_versions.json` catalog and the installed
  version from StateDoc or `hd.json`; `version-switch-button` is wired via
  `hd_switch_action` to `catalog::switch_version`
  (`launcher/src/app.rs:543-613`, `launcher/src/screens.rs:1661-1763`,
  `launcher/src/screens.rs:2122-2123`, `launcher/src/app.rs:1016-1087`; tests
  `production_catalog_has_nine_versions_three_selectable_six_incomplete` in
  `launcher/tests/versions_hd.rs:102`,
  `hd_switch_action_without_target_or_confirmation_sets_error_and_never_loads`
  in `launcher/tests/versions_hd.rs:278`).
- The interactive GUI click path of the Engine tab and a real GUI run are not
  tested; evidenced are service, fixture and element tree tests
  (`reports/launcher/phase55-report.md:109-112`).
- Music import is evidenced by fixtures and element tree tests; a real
  import run against an OST collection and an interactive GUI click are
  not measured. The repo entry `ffmpeg` in
  `setup_wizard/pipeline_components.json` is incomplete and blocks
  a real import with a clear message
  (`reports/launcher/phase72-report.md:108-116`,
  `reports/launcher/phase72-report.md:126-137`).
- The self-build service checks source, toolchain and artifact and returns
  `BuildResult`; the Build screen is connected via `build_preflight_action`,
  `build_start_action` and `build_cancel_action`, and
  `adopt_build_artifact` installs the artifact and writes the state
  (`launcher/src/services/build.rs:1086-1120`,
  `launcher/src/app.rs:3130-3341`, `launcher/src/screens.rs:1765-2025`,
  `reports/launcher/phase74-report.md:157-162`,
  `reports/launcher/build-adopt-report.md:33-44`). Remote tarball (7.4b) is
  implemented via `fetch_remote_source` (`launcher/src/services/build.rs:475-539`,
  `launcher/src/app.rs:3221-3229`, tests in `launcher/tests/self_build.rs:630`,
  `:737`). Windows/MSYS2/WSL and toolchain installation afterwards are not
  implemented. A real build via the launcher and PE/Mach-O execution are
  not measured (`reports/launcher/phase74-report.md:148-156`).
- The capability matrix is only evidenced in desktop unit/existing tests and in
  the desktop screen; an Android build, Android run or emulator run
  is missing. `Platform::Android` returns only the four `false` capabilities,
  `Platform::host()` is Desktop on the development host
  (`launcher/src/services/platform_caps.rs:15-37`,
  `reports/launcher/phase75-report.md:62-66`).
- Headless smoke/snapshot tests can fail in environments without a Vulkan adapter with
  `no GPU adapter` (`reports/launcher/phase53-report.md:88-92`,
  `reports/launcher/phase55-report.md:95-100`).
- `build/build-all.sh native` needs system packages such as `libpng-dev` and fails
  without root due to the package list lock; line 94 also calls `error` instead of `err`
  (`reports/launcher/phase4-pruef.md:36-49`).
- Release signing (Windows code signing, macOS notarization) is not
  set up and does not change the system warnings
  (`docs/LAUNCHER_PLAN.md:481`).
- The HD tab in ScummVM has no network or download functions; switch and
  local check are in `scummvm/fork/engines/scumm/hd_settings.*`
  (`reports/launcher/phase4-hd-settings.md:5-18`,
  `reports/launcher/phase4-hd-tab.md:5-24`).

## Installation path and launcher coverage (moved from README)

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
