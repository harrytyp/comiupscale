# COMI HD Launcher in Rune + ScummVM HD Settings Implementation Plan

> **For Hermes:** Use subagent-driven-development skill to implement this plan task-by-task. Planning only in this step; no implementation before Kolja approves this plan.

**Goal:** A standalone COMI-HD launcher in Rune that covers all installation, update, upscaler, video, music and repair paths without a terminal, plus a lean tab in the ScummVM game options for the HD switches. Design in Monkey Island style, but exclusively with own or freely licensed assets.

**Architecture:** The Rune launcher is the only visible surface for heavy work on desktop (express installation, HD packages, full upscaling, updates, repair, bug report). The ScummVM engine gets a tab "COMI HD" in the Game Options with switches and status, but no network or pipeline logic. The existing Python pipeline remains exactly one pipeline and is addressed via a documented JSON-line helper. Android is planned for the medium term, but in this round only prepared architecturally, not built.

**Tech Stack:** Rune (anomalyco/rune, MIT, pre-release) for the UI, Rust 2024 for launcher logic, ScummVM fork in C++18/C++17 (ScummVM standard) with own GUI widget system, Python 3 pipeline as an on-demand installed helper on desktop, GitHub Actions CI, GitHub Releases, Python unittest, CxxTest, Rune headless rendering/snapshots.

**Status:** 2026-12-15. This plan is a draft for approval. No file other than this plan was changed for implementation.

---

## 1. Binding Requirements

### 1.1 Launcher Surface and Design

- **One download for users.** Windows x64, Linux x64, macOS arm64. The launcher package contains exclusively the Rune launcher. The manifest is provided as a small release asset and loaded at start or update. Engine, HD packages, pipeline, tools, models and ffmpeg are downloaded as separate components only when needed. No installer, no admin, no Python on the user system required.
- **Self-update of the launcher is mandatory.** It checks at start (can be disabled) and via button for a new official version, downloads only the new launcher binary and the small update helper on demand, verifies SHA-256, swaps itself safely after exiting and restarts. On every error the old exe remains startable and is restored. The user never has to manually download a release file.
- **Rune as UI framework.** Rune repository pinned to an exact `dev` commit, not to a moving branch. Machine-readable file `launcher/RUNE_REV` and workspace pin in `launcher/Cargo.toml`.
- **Monkey Island style.** Own design: warm parchment, rum, ocean and gold tones, nautical ornaments, compass rose, maps, wood and rope frames, possibly subtle animation. No copied LucasArts or Disney assets, no COMI fonts, no ripped backgrounds in the launcher. Fonts only with OFL or equivalent free license including license file. If an HD pack of the user is installed, the launcher may display its room preview locally, but never ship it.
- **Smoothness.** Headless render and element tree dump in tests; all screens at 60 Hz target without layout jumps. No WebView, no Electron.
- **Language support.** All strings in `launcher/src/i18n.rs` (or equivalent), English as default and German automatically for German system language, manually switchable.
- **Usability.** Mouse, keyboard and touch-capable minimum sizes; focusable buttons, clear disabled states, visible focus; contrast checked.
- **Screens, at minimum:**
  1. Start/overview with status (game ready, HD version, engine version, launcher version, updates available) and primary "Play".
  2. Setup wizard: game folder, install folder, mode (`express`, `full`, `bring-your-own`), preflight check.
  3. Versions/packages: tabs for HD texture versions and engine builds, each with all published versions with date, release notes link, size, delta upload, installed marker and button Install/Switch/Update.
  4. HD packages/installation: base version, patch level, applied patches, repair, update.
  5. Upscaler/full pipeline: all options, progress per step, live log, cancel, resume.
  6. Extras: 4K videos, CD music, bug report, logs.
  7. Settings: language, theme brightness if useful, storage locations, update channel, official build detection.
  8. Source build: local repo folder or remote ref (main, tag, commit), toolchain status, progress and build log, install result as a local engine version and later switch back to official builds.
  9. Update dialog with release notes link and rollback note.
- **Error states.** Every error states in plain text what happened, what the user can do, and offers a matching button (Retry, Repair, Open release page, View log). No naked stack trace.

### 1.2 Game and Installation

- **Find game folder:** folder selection, detection of common Steam/GOG paths, Registry on Windows. Validation: `COMI.LA0`, `COMI.LA1`, `COMI.LA2`, `RESOURCE/`, `MUSIC`, `SOUND`, `VOXDISK1.BAT` (at minimum the files the fork actually needs; define and test the list once centrally).
- **No game data in the launcher package.** If the game is missing, the launcher explains this and links to Steam/GOG.
- **Install folder freely selectable**, must be writable. Write test before starting. Portable default: everything in the selected folder, state file `comi-hd-state.json` next to engine and HD.
- **Set up engine:** create `scummvm.ini` with `[comi]`, `path`, `hd_path`, renderer and sensible default values; preserve existing user values.
- **Start game:** start engine as child process, monitor process, block updates and repairs while the game runs. Terminate process tree cleanly.
- **State model:** One state file with `launcher_version`, `engine_version`, `engine_file_hashes`, `engine_channel`, `install_dir`, `game_dir`, `hd_version`, `hd_base_version`, `hd_patches`, `package_cache`, `videos` (files/version), `music` (cue coverage), `last_check`, `official_build`. Write atomically, version the schema.
- **Game path and HD path** are also adjustable in ScummVM itself; the launcher reads and respects the values from `scummvm.ini` instead of ignoring them.

### 1.3 Express Installation and HD Packages

- Manifest as the single source for base and change packages, with size and **SHA-256 for every package**, not only for patches. Existing `scripts/assets_manifest.txt` and `scripts/patches_manifest.txt` continue to be used or are generated from them by a generator, not maintained twice. New is a version catalog that describes all `hd_assets_v*` releases and their building blocks.
- **See and select all texture versions:** The launcher lists every published HD texture version (currently e.g. `hd_assets_v1.0.3` to `hd_assets_v1.0.11`, future ones added automatically) with release title, date, notes link, contained building blocks, package size and marker "installed" or "available". In addition, each release shows its individual assets (e.g. `hd_assets_part1.zip`, `hd_textures_v1.0.5_objects_layers.zip`, `hd_patch_*.zip`, `comi-original-assets.zip`) with building blocks and usage; assets not needed for the version are marked as optional. The user selects a target version and sees before the action what is reused from the local package cache and what is downloaded.
- **Version recipes:** For every version the catalog holds a recipe maintained by a generator, which base and patch packages yield this version (e.g. base 1.0.7 plus costumes/fonts from 1.0.4 plus patch chain up to 1.0.11; older versions with their then base assets). The recipe is checked against the release assets when the catalog is created. Versions whose files are not completely available via release assets are clearly marked as "not completely available" and not offered as working.
- **Update and version switch without full download:** The launcher compares the installed state with the recipe of the target version. If only change packages are missing, only these are downloaded and applied. Already downloaded packages are stored versioned in the package cache and not downloaded again on repeated need. A full base download happens only if no patch path or cache hit exists, and the launcher shows the size beforehand. A version switch backs up changed files, leaves `hd/audio`, `hd/videos` and unknown user files untouched and rolls back to the previous state on error. Deleting files only after explicit confirmation.
- Download with progress, resume, retry, size and hash check, writing to `.part`, atomic rename, disk space check.
- Extract safely: only relative paths, no `..`, no absolute paths, no symlinks, size limits, target list.
- Apply patch chain idempotently, track result in state file and `hd/.patches`. Deterministic order.
- Base building blocks: `backgrounds`, `objects`, `objects_layers`, `fonts`, `costumes`; handle separately so that `--aktualisieren` only fetches textures. Videos and music separate.
- Pack check after installation: write or check `hd.json`, file count, report missing building blocks, do not silently start a half HD.
- **Repair:** Check which building blocks/patches/engine files are missing or wrong, download only missing ones, show result. No deletion of user data without confirmation.
- **Bring-your-own:** Select folder with own HD PNGs, check structure, write `hd.json`, optionally check against pack manifest.

### 1.4 Full Upscaler in the Launcher

- **Nothing is bundled.** The launcher contains no Python runtime, no tools and no models. Only when the user starts full upscaling does the launcher download the matching pipeline package (Python runtime plus pipeline code and needed packages, as a verified release asset) on demand. If only an option or a step is missing (e.g. alpha bleed with Torch), exactly this component is installed, not blindly the whole set.
- **On-demand components individually:** Engine, HD base packages, patches, pipeline package, NUTcracker, RealESRGAN-NCNN-Vulkan, alpha bleed model/Torch, ffmpeg, videos and music are tracked as separate components. Each component has version, URL, size, SHA-256, platform, license and is downloaded only when the function is used and it is missing or outdated locally. Storage in the launcher data folder, not in the repo.
- **Configuration completely in the UI:** `mode`, `upscale.engine`, `upscale.model`, `scale`, `gpu`, `tile_size`, `backend` (`local`, optionally hidden `kaggle` with token input), `alpha.filter`, `alpha.edge`, `keyfill`, `key_distance`, `key_transparent`, `repair_white`, target folder, engine source. No YAML or config.yaml editing needed.
- **Pipeline remains one pipeline:** Rune starts a helper that calls `setup_wizard/pipeline.py`. No second asset pipeline, no new single scripts that can create a pack. Helper scripts only internal.
- **JSON line protocol** between launcher and helper: `{"event":"step","id":"extract","status":"start|done|skipped|failed"}`, `{"event":"progress","done":123,"total":456,"unit":"files"}`, `{"event":"log","line":"..."}`, `{"event":"result","ok":true,"hd_dir":"..."}`, `{"event":"error","code":"...","message":"..."}`. Cancel via abort signal or sentinel file, no `kill -9` as default.
- **Preflight:** OS, architecture, Vulkan/GPU, RAM, free space (raw data, upscales, models, HD pack), existing components, offer mode `full` only when minimum requirements are met; otherwise clear explanation and offer express.
- **Only one HD run per machine** with lock file. Second run is rejected or waits, not started in parallel.
- **Progress, log, cancel, resume:** Steps `detect`, `find_game`, `extract`, `upscale`, `alpha`, `deploy`, `manifest`, `packcheck`, `summary`. Partial results remain in work folders, resume starts at the step.
- **After run:** Check HD pack in target folder, update engine installation, show overview with created files and errors.
- **Optional: build engine from source in the launcher (dev and repo builds).** Desktop only. Sources: local repo folder (checkout with `build/build-all.sh`, also dirty with warning) or remote ref (main, tag, commit) as on-demand loaded source tarball. Before build show commit SHA, ref and dependencies; build only in the work folder, do not change anything on the installed official state until the new build is successful and verified. Toolchain check and optional on-demand install: Linux/macOS system packages via existing `build/install-deps.sh` with elevation (pkexec/osascript, password prompt in system dialog), Windows detect MSYS2/MinGW or WSL and download the portable build component only after confirmation. Progress and live build log in the launcher, cancel terminates only own processes. Adopt result as a local engine version (`official_build=false`, commit/ref visible) into the installation, optionally keep parallel to the official build and switch in the versions screen. Such dev/repo builds never auto-update via official releases, they only show the note about self-build or official switch. No promise for Android.

### 1.5 Extras in the Launcher

- **4K cutscenes:** Fetch file list from archive.org (`COMI_4k`), selection optional, show size, resume, target `hd/videos`, file name check `<SAN>.mp4`, status in state, downloadable individually. Without videos show note that SD runs.
- **CD music:** Select OST folder with FLAC/MP3 or open download link. On first music import the ffmpeg component is downloaded on demand, then call `tools/music_map/convert_ost.py`, WAVs to `hd/audio`, show coverage of the 125 cues, do not overwrite existing files without asking.
- **Logs:** `hd_state.log`, pipeline log, ScummVM log readable in the launcher (tail, search, copy), open file.
- **Bug report:** Collect system info, versions, relevant logs, redact paths and user names, build ZIP, open GitHub issue with template and pre-filled text. No tokens, no game files, no private paths in the report.
- **Help/info:** Short texts what express/full/BYOD mean, where saves are, where logs are, legal notes (GPL v3 code, game data and HD assets not licensed).

### 1.6 Updates, Self-Update, Rollback

- **Release unit:** One release per build publishes separate assets: launcher binary, engine package per platform, pipeline package per platform and `release.json` with `SHA256SUMS.txt`. The launcher asset itself contains only the launcher. HD packages remain their own releases with their own manifest.
- **Check:** GitHub Releases API or `releases/latest` redirect as rate-limit-friendly first path, API as fallback. Only stable releases for default, optionally beta channel.
- **Only official builds update themselves.** Repo checkout and dev/source builds are not replaced by official releases, they only show a note with link and can optionally be rebuilt from source in the launcher, updated and switched against the official build.
- **Self-update with helper (mandatory, also from a fresh installation):** Staging next to the installation, download with size limit, SHA-256 mandatory, package validation (allowed files, no symlinks, no path escape, reserved names), lock, backup per file, atomic swap, rollback on error, result file that is read at the next start. The update helper is a small on-demand component and not in the launcher package. In the initial state only the old launcher exe exists; it downloads helper and new binary, verifies both, exits, the helper swaps and starts the new version. If anything fails, the old version continues to start and the error is shown.
- **Windows file lock:** Replacing the running exe via external helper or rename trick; Linux/macOS analog with re-exec.
- **Engine build catalog and targeted engine update:** The launcher lists all published engine builds (`v0.0.x`) with date, notes link, platform and installable marker. An engine update downloads only the engine components that changed compared to the installed version (binary, start files, needed DLLs), never the HD packages. A package carries a manifest with hash per file for this; identical files are taken from the installation or cache and not downloaded again. The user can choose another installable engine version, roll back or update to "latest stable"; engine switch and HD package state remain independent of each other.
- **Rollback:** At least one previous stable engine+launcher combination and one previous engine version restorable, user files (saves, own HD patches, own videos/music) remain. HD version switch runs via recipes, cache and backup; real reverse patches exist only where they are published, otherwise the needed package path is shown beforehand with size. Confirmation before every deletion of user data.
- **HD update:** Update textures via patch chain, base packs only on new cut or version switch; update state, `hd_version` and `.patches` correctly. Do not download already loaded packages from cache again.
- **Checksums:** SHA-256 mandatory; if missing, abort with message, no "continue without check".

### 1.7 ScummVM Settings

- **New tab "COMI HD" in `EditGameDialog`**, only visible for `gameid == "comi"` (also check `comi-de`/other domains with the same engine).
- **Switches and fields in the tab:**
  - Checkbox `hd_enabled` (config key, default `true`, HD mode on/off).
  - Checkbox `hq_music` (CD music on/off, replaces the currently hard-coded `_hqMusic` set to `true`).
  - Path field `hd_path` with "Browse" button, default is previous resolution (domain, `comi`, `comi-de`, sibling folder `hd`). Plain-text note where HD packages are expected.
  - Status line (read-only): HD pack found?, `hd.json` version, backgrounds/objects/costumes roughly counted or "no HD pack".
  - Button "Check HD Pack" local: checks `hd.json` and base folder, shows result in a message dialog, no network.
  - Optional button "Open HD folder" via existing file browser API, only if cleanly implementable.
- **No network downloads, no updater, no pipeline call in ScummVM.** Downloads, updates and upscaler remain in the Rune launcher. Thus no conflict with ScummVM's forbidden `system()` calls and no double updater.
- **Engine behavior:**
  - `hd_enabled=false` skips HD loading completely, starts 8-bit rendering, no HD error logs.
  - `hd_enabled=true` and no `hd_path` or folder missing: clear warning in log and start in 8-bit, no crash.
  - `hq_music=false` plays original music; `true` uses `hd/audio` as before.
  - Existing `getenv` test switches remain unchanged, not rebuilt into UI switches.
- **GUI integration:** new widgets in `gui/editgamedialog.cpp`/`.h` with own commands, layouts in the theme files under `gui/themes/`, so no layout error at low/high resolution. No deep changes to `gui/options.cpp` except as needed.
- **Persistence:** Values in `scummvm.ini` under the respective domain, defaults in `ScummMetaEngine::registerDefaultSettings` or `ScummEngine` init, so that command-line start without GUI has the same defaults.

### 1.8 Tests and Evidence

- **Rune unit/integration:** `cargo test` for manifest, state, download/hashing, patch chain, path logic, game detection, on-demand components, version and recipe resolution, delta calculation, cache reuse, engine file hashes, update validation, bug report redaction.
- **Rune headless UI tests:** Every screen renders without errors at at least 1280x800 and 390x844 (mobile size), element tree contains expected labels/buttons, snapshots in `launcher/tests/snapshots/` with pixel tolerance. Header themes load all fonts.
- **Contract tests launcher/Python:** `tests/test_launcher_contract.py` starts the bridge with fake helper and checks JSON lines, progress, cancel, error codes, that `pipeline.py` exists only once, and that no shell calls are built with user input.
- **Fake HTTP integration:** Local server serves manifests, zips, deliberately wrong SHA-256, oversized zip, path escape zip, aborted downloads; launcher must abort correctly in each case and leave state clean. In addition a test checks that the express path requests neither pipeline package nor ffmpeg, the music button only pulls ffmpeg and the full button only pulls the pipeline components.
- **Launcher self-update test:** A fresh installation with only the old launcher exe runs the self-update against a fixture server: helper and new binary are downloaded and verified, the swap happens after exit, restart shows the new version. Error cases (wrong hash, locked exe, abort in the middle of the swap) leave the old version startable and byte-identical; second run downloads nothing again.
- **Self-build tests:** Build from local fixture repo folder and from remote tarball with pinned commit; ref/commit shown in result; missing toolchain shows clear status and (with consent) on-demand install path; build error leaves installed official build untouched; cancel terminates only own processes; dev build shows `official_build=false`, refuses automatic self-update and can be switched back to official build in the versions screen. Test checks that launcher release asset contains neither source nor toolchain.
- **Version and delta tests:** Catalog shows all fixture HD releases completely. Recipe for every version is checked; missing assets are marked as unavailable. Update from 1.0.10 to 1.0.11 downloads only the 1.0.11 patch (fixture size), not the base or costume package. Switch to an older version downloads only the needed path and reuses cached packages. Engine update downloads only changed engine files, no HD files; unchanged DLL remains untouched. An aborted version switch restores the previous HD and engine state.
- **ScummVM CxxTest:** Tests for `hd_enabled` default, `hd_path` resolution (domain before `comi` before sibling folder), `hd_enabled=false` returns no HD path/status, missing files produce warning instead of crash, `hq_music` default. Test file under `test/engines/scumm/*.h`, entry in `test/module.mk`, run `make test`.
- **ScummVM GUI test:** Open dialog with `comi` domain and set/save/reload values; check with `gui/dump-all-dialogs` or screenshot with test data that tab is present and not visible for other engines. Visual check as collected HTML to Kolja before GUI changes are committed.
- **Build/CI:** Linux, macOS, Windows jobs build launcher, run unit and headless tests. ScummVM CI continues to build matrix and `make test`; new GUI tab breaks no other engines.
- **End-to-end acceptance per platform:** Fresh folder, only launcher package, no Python:
  1. Select game folder, validation;
  2. Express installation incl. download, SHA, extract, patch chain, `hd.json`;
  3. Start game, HD visible in image, switch in ScummVM off -> 8-bit, on again -> HD;
  4. Open versions screen: all texture versions and engine builds visible; select an older HD version and switch back, verifying that cached packages are not downloaded again and `hd/audio` and `hd/videos` remain;
  5. Texture update and repair;
  6. Engine update to a newer build without reloading HD packages, then engine rollback;
  7. Launcher self-update from an older version without manual download: launcher downloads helper and new binary, replaces itself, restarts with new version number; then error case with wrong hash and rollback;
  8. Optional source build from local repo or remote ref, start result as dev build, switch back to official build and verify that no auto-update overwrites the dev build;
  9. Create bug report, no private paths in ZIP;
  10. Full mode with small test set/fake pipeline or real run on test machine to completion;
  11. Test videos/music as far as available.
- **Honest labeling:** What was not tested on real hardware is marked as "not measured". No statement "runs on all platforms" without CI evidence.

### 1.9 Release, CI, Legal

- Release workflow automatically creates on tag: packages per platform, `SHA256SUMS.txt`, `release.json`, release notes and the version catalog (`hd_versions.json` with all HD releases and recipes). No manual release.
- A CI check run compares the catalog with the actually existing GitHub releases and fails if a new `hd_assets_*` release or engine release is missing or a recipe points to a missing asset.
- Launcher build in CI for Windows/Linux/macOS. Android build later, structure code so that UI and core run without desktop-only APIs.
- Asset release pipeline remains `scripts/release_patch.sh` plus manifest; launcher may not rebuild assets or treat them differently. The catalog generator adds recipes without renaming files or maintaining twice.
- Only GPL v3 compatible code and assets in the repo. Rune is MIT, fonts OFL, tools/models license info in manifest. No game art in the launcher without user data.
- macOS notarization and Windows code signing are not automatically present. Either keys/identities from Kolja or honest SmartScreen/Gatekeeper notes in release notes and UI.

### 1.10 Non-Goals of This Round

- No Android build of the engine and no Android launcher binary. Only architecture that does not block Android later.
- No local full upscaler on Android/iOS.
- No ScummVM network functions in the new tab, no downloads in the ScummVM GUI.
- No change to the existing requirement that change packages never replace a full download.
- No copyrighted Monkey Island files in the repo.

---

## 2. Architecture and Data Flow

```
Rune Launcher (Rust)
  |- services/manifest      reads release.json + HD manifest
  |- services/state         comi-hd-state.json
  |- services/download      resume, SHA-256, .part, limits
  |- services/archive       safe ZIP/tar.gz extraction
  |- services/game          detect and check game files
  |- services/engine        read/write scummvm.ini, start engine
  |- services/pipeline      start helper, read JSON lines, log
  |- services/components    on-demand components: need, cache, versions
  |- services/catalog       HD version catalog, recipes, delta calculation, cache hits
  |- services/engine_versions Engine build catalog and per-file update
  |- services/updater       check, staging, helper contract
  |- services/report        redact logs, ZIP, issue URL

Helper (desktop) = on-demand loaded pipeline package (Python runtime + pipeline code + setup_wizard/bridge.py) -> setup_wizard/pipeline.py
Engine = ScummVM fork C++ with HD tab in EditGameDialog
```

- **One pipeline:** `setup_wizard/pipeline.py` remains the only creation path for HD packs. The launcher only starts it and displays events. `setup.sh` and `scripts/install.sh` remain transitional wrappers or are marked deprecated, not developed in parallel.
- **Communication:** JSON lines over stdout/stderr, stable event types and error codes. The bridge knows the install folder and target folder as arguments, not via global state.
- **State file:** One file in the install folder, written by launcher, read by ScummVM only via `hd.json` and `scummvm.ini`.
- **Security:** No shell call with user text, only argv lists to pinned binaries. All downloads with mandatory SHA-256. All extractors with path/symlink/size check.
- **Updates:** `release.json` is created by CI and published via a GitHub release. Launcher uses GitHub API `digest` or the release's `SHA256SUMS.txt`, but always verifies itself.
- **On-demand rule:** The launcher release asset contains exclusively the launcher. Every other file is a component in the manifest and installed at first need, only if not present locally or outdated. Before every download the launcher shows size, reason and target; afterwards it is cached versioned. Without network everything already installed works; missing functions name the needed component and offer retry.

---

## 3. Expected Affected Files

### New: Launcher (`launcher/`)

- `launcher/Cargo.toml` (workspace, Rune pin, `[patch.crates-io]` per Rune README)
- `launcher/rust-toolchain.toml`
- `launcher/RUNE_REV`
- dropped (Rune CLI conventions are managed today via `launcher/RUNE_REV` and `launcher/Cargo.toml`)
  - Status 2026-12-18: path entry dropped; today `launcher/RUNE_REV` and `launcher/Cargo.toml` (list: `ls launcher`).
- `launcher/src/main.rs`, `launcher/src/app.rs`, `launcher/src/theme.rs`, `launcher/src/i18n.rs`
- dropped: per-screen files (home, setup, versions, packs, upscaler, extras, build, settings, update)
  - Status 2026-12-18: dropped; today `launcher/src/screens.rs` (list: `ls launcher/src`).
- `launcher/src/services/{manifest,state,download,archive,game,engine,engine_versions,catalog,build,pipeline,updater,report,music,videos}.rs`
- `launcher/src/platform/mod.rs` for small native shims (further per-platform files dropped)
  - Status 2026-12-18: per-platform files dropped; today `launcher/src/platform/mod.rs` (list: `ls launcher/src/platform`).
- `launcher/assets/fonts/` plus license files, `launcher/assets/art/` with own SVG/PNG
- `launcher/tests/` unit and integration tests, `launcher/tests/snapshots/`

### New: Pipeline Bridge and Components

- `setup_wizard/bridge.py` (JSON line protocol, calls `pipeline.run`)
- `setup_wizard/components.py` or `pipeline_components.json` (pinned URLs, size, SHA-256, platform, license)
- `scripts/generate_release_catalog.py` and generated `release_catalog.json` / `hd_versions.json` (all HD release versions, recipes, building blocks, sizes, hashes)
- `tests/test_launcher_contract.py`
- `tests/test_release_catalog.py` (catalog against fixture releases and recipe completeness)
- `scripts/fetch_upscaler.sh` is switched to the central component source or marked as internal call
- Include `model` download for `RealESRGAN_x4plus_anime_6B.pth` in the component list, no longer leave undocumented
  - Status 2026-12-18: done; `setup_wizard/pipeline_components.json` entry `alpha-bleed-model` is populated (`url`, `bytes`, `sha256`, `license`, `status` `vollstaendig`). The wizard step `step_models` in `setup_wizard/pipeline.py` fetches missing weights to `models/` and checks size and sha256. The existing path overrides `COMI_MODEL_PATH` and `COMI_MODELS_DIR` (see `docs/TEXTURE_MASK_PIPELINE.md:185`) apply to the developer tool `scripts/upscale_esrgan.py`.
  - Status 2026-12-18 (continuation): The wizard step `step_versions` (`setup_wizard/pipeline.py:422-485`, in `PIPELINE_STEPS` at line 1096) reads `hd_versions.json` and the installed version from `hd.json` or `.patches`, reports installed/available complete HD texture version and update identifier without network and writes placeholder or outdated versions atomically into `hd.json`. `step_packcheck` passes the detected version to `scripts/pack_manifest.py` and writes `hd.json` atomically. Videos remain untouched (lane #32).
  - Status 2026-12-18 (continuation 2): The wizard step `step_music` (`setup_wizard/pipeline.py:799-969`, in `PIPELINE_STEPS` at line 1101) reads `tools/music_map/hq_music_map.json` (125 cues), counts existing `hd/audio/*.wav` and converts an OST folder configured in `music.ost_dir` locally via `tools/music_map/convert_ost.py`; existing WAVs remain untouched. Without OST folder, ffmpeg or matching sources there are clear warnings and no download. `setup_wizard/config.py:46,177-178` and `setup_wizard/config.yaml:62-67` keep `music.enabled`/`music.ost_dir`.
  - Status 2026-12-18 (continuation 3): Inventory Issue #40 without video path complete (table in `reports/konform/issue40/wizard_teil4.md`): HD texture, music and versioning are covered, no further wizard rebuild needed; videos remain explicitly lane #32. Unchanged 21 `getenv` in `scummvm/fork/engines/scumm/gfx.cpp`, 0 in `setup_wizard/` and `launcher/src/`.
  - Status 2026-12-18 (continuation 4, Issue #32): The wizard step `step_videos` (`setup_wizard/pipeline.py:786-990`, in `PIPELINE_STEPS` after `step_upscale`) detects existing `<hd_path>/videos/<SAN>.mp4`, ignores `.ia.mp4` derivatives, fetches missing videos via the existing `hole_videos` step in `scripts/install.sh` (`--holen --ziel`; dry run without network via `dry_run=True` shows only state and command) and checks `ffmpeg` from `PATH` or `[comi] ffmpeg_path` in `scummvm.ini`; without ffmpeg it warns about the silent 8-bit fallback (`smush_player.cpp:1307`). No new `getenv` switches, no second download path.

### Changed: ScummVM Fork (`scummvm/fork/`)

- `engines/scumm/scumm.cpp` (hd_enabled, hq_music from config)
- `engines/scumm/metaengine.cpp` (default settings for comi)
- `engines/scumm/hd_settings.h/.cpp` (new, testable resolution of path/status/toggles)
- `engines/scumm/module.mk` (if new file needed)
- `engines/scumm/imuse_digi/...` (hq_music read path, check concrete file in task)
- `gui/editgamedialog.cpp`, `gui/editgamedialog.h` (tab, widgets, commands)
- `gui/themes/default/*.stx` or responsible theme files (layouts)
- `test/engines/scumm/hd_settings.h` and `test/module.mk` (CxxTest)
- if needed `engines/scumm/hd_asset_manager.cpp/.h` for status/validation

### Changed: CI, Docs, Release

- `.github/workflows/build.yml` (launcher jobs, tests, release job)
- new `.github/workflows/launcher-release.yml`, if separate workflow file is cleaner
- `docs/LAUNCHER.md`, `docs/RELEASE-PROCESS.md`, `README.md`
- touch `scripts/release_patch.sh` only if manifest generation must be adjusted
- `scripts/generate_release_catalog.py` (new, creates the version catalog from GitHub releases and recipes)
- `projects/comi-hd/` project notes after completion

---
## 4. Work Plan in Phases and Tasks

Every task ends with test and commit under the real GitHub identity (`harrytyp <125975248+harrytyp@users.noreply.github.com>`). No push without Kolja's visual approval on visible UI changes.

### Phase 0: Rune Foundation and Platform Spike

**Goal:** Prove that Rune builds on all three desktop targets, renders headless and has the needed native capabilities before product code is created.

- **Task 0.1: Document Rust toolchain and Rune pin**
  - Files: `launcher/RUNE_REV`, `launcher/rust-toolchain.toml`, `launcher/Cargo.toml`
  - Procedure: Install/use Rust stable in CI, pin Rune `dev` commit (initial value `10bb7a6ce9b1091a23865652ffe6fefdb19ce8fd`, check and document the latest dev commit during implementation), `[patch.crates-io]` exactly as required by Rune README.
  - Test: `cargo metadata --manifest-path launcher/Cargo.toml` exit 0; `cargo check --manifest-path launcher/Cargo.toml`.
- **Task 0.2: Hello window and headless render**
  - Files: `launcher/src/main.rs`, `launcher/tests/smoke.rs`
  - Procedure: Set up Rune project from `examples/hello` minimally, CLI flags `--selftest`, `--headless --page <id> --size WxH --out <png>`, element tree dump.
  - Test: `cargo run --manifest-path launcher/Cargo.toml -- --selftest` exit 0; headless PNG is created, file > 0 bytes, `file` recognizes PNG.
- **Task 0.3: Check platform capabilities**
  - Files: note `docs/LAUNCHER.md` section "Platform Spike"
  - Check: folder dialog, process start and process tree termination, tray (optional), open file URL, notifications, path resolution, window icon, installation into writable folder. For missing capabilities plan a small platform shim.
  - Test: Mini program starts an `echo`-like helper without shell, reads exit code; on Windows terminate process tree; Linux/macOS analog. If a capability is missing in Rune, it is added in the plan as a shim task, not ignored.
- **Task 0.4: CI spike**
  - Files: `.github/workflows/build.yml` (launcher job initially only `cargo check`/`--selftest`)
  - Test: CI jobs green on ubuntu-22.04, macos-latest, windows-latest; note job durations. Adopt Rune build dependencies from Rune installation docs into workflow.

### Phase 1: Theme, Screens and Headless Snapshot Tests

**Goal:** The visible surface stands as a scaffold in Monkey Island style, without real downloads.

- **Task 1.1: Design tokens and original assets**
  - Files: `launcher/src/theme.rs`, `launcher/assets/art/*`, `launcher/assets/fonts/*` plus `LICENSES/`
  - Procedure: Color palette (deep ocean blue, warm parchment, brass/gold, rum brown, tropical green), typography (two free fonts, OFL), own SVG ornaments: compass rose, map, rope frame, parrot/wave only as own drawings, no copied game marks. Button, card, progress, dialog and tab styles central.
  - Test: `cargo test theme_contrast` checks WCAG AA contrast for text/background; test loads all fonts and fails if license file is missing.
- **Task 1.2: App shell and navigation**
  - Files: `launcher/src/app.rs`, dropped: per-screen files (home, settings)
  - Status 2026-12-18: dropped; today `launcher/src/screens.rs` (list: `ls launcher/src`).
  - Procedure: Window frame with own look, navigation between Home, Setup, Packages, Upscaler, Extras, Settings, Update, back behavior, remember window size. State holder for demo/real state.
  - Test: `--headless --page home` and `settings` render without errors; element tree contains navigation and "Play" button; snapshot test with tolerance.
- **Task 1.3: Setup, package, upscaler, extras screens as state variants**
  - Files: dropped (screens setup, packs, upscaler, extras, update)
  - Status 2026-12-18: dropped; today `launcher/src/screens.rs` (list: `ls launcher/src`).
  - Procedure: Each screen with at least the states empty, running, error, success, disabled; responsive layouts for 1280x800 and 390x844; log window scrollable, progress bar with step list.
  - Test: Headless render of all screens/states, dump checks labels/buttons/disabled, snapshot pixel tolerance; one test fails on overlapping elements or clipped text (element bounds).
- **Task 1.4: Visual check to Kolja**
  - Files: HTML visual check (path dropped; today `reports/sicht/`) per project rule `visual-review-html.md`
  - Status 2026-12-18: path entry dropped; today's visual evidence under `reports/sicht/` and `reports/launcher/`.
  - Test/acceptance: Screenshots of all main screens in full resolution as collected HTML, original assets and fonts named; approval by Kolja before further UI commit.

### Phase 2: Core Services, Manifest, Download, State, Patch Chain

**Goal:** All local data operations run without UI and without network and are testable.

- **Task 2.1: Manifest and state types**
  - Files: `launcher/src/services/manifest.rs`, `state.rs`, test fixtures dropped
  - Status 2026-12-18: test fixture path dropped; today `launcher/tests/` without fixture subfolder (list: `ls launcher/tests`).
  - Procedure: Define schemas: `release.json` (launcher, engine per platform, version, URL, size, SHA-256), `hd_packages.json` (base and patch packages, building blocks, size, SHA-256), `comi-hd-state.json`. Versioned deserialization, tolerate unknown fields, reject mandatory fields.
  - Test: Unit tests for valid/missing/broken manifests, atomic writing of state (tmp + rename), preserving unknown user fields not needed, but clear error messages.
- **Task 2.2: Safe archives and paths**
  - Files: `launcher/src/services/archive.rs`, `launcher/src/services/lock.rs`
  - Procedure: ZIP and tar.gz extractor with size limits, relative paths, rejection of `..`, absolute paths, symlinks, duplicate entries, reserved names; lock file with stale detection.
  - Test: Malicious test zips (path escape, symlink, bomb/too large, duplicate entry) are rejected and leave no target; good zip extracts; second lock acquisition fails.
- **Task 2.3: Download with hash, resume, retry**
  - Files: `launcher/src/services/download.rs`
  - Procedure: HTTP client with redirect, user agent, timeout, content length, resume/range only when verified, `.part`, SHA-256 streaming, atomic move, progress callbacks, cancel.
  - Test: Local HTTP test server: success, wrong size, wrong hash, abort during download, resume, retry after 500, too large response. No target remains visibly damaged on error.
- **Task 2.4: Patch chain and HD pack check**
  - Files: `launcher/src/services/patch.rs`, `packcheck.rs`
  - Procedure: Apply patch manifest in order, check file hashes from `SHA256SUMS` in package, track marker `.patches`, idempotent; write/check `hd.json`, count building blocks; accept BYOD package.
  - Test: Second run applies 0 patches; wrong file hash aborts; missing base folder reports the building block; BYOD folder passes/fails correctly.
- **Task 2.5: On-demand component manager**
  - Files: `launcher/src/services/components.rs`, tests dropped
  - Status 2026-12-18: test file path dropped; today's tests under `launcher/tests/` (list: `ls launcher/tests`).
  - Procedure: Need resolution per function (base engine, express HD, full pipeline, alpha bleed, music ffmpeg, videos), status per component present/missing/outdated/corrupt, versioned cache in launcher data folder, path per OS, SHA-256 check, repair, show occupancy. No component in launcher binary or release package.
  - Test: Fresh cache downloads only the component the requested function needs; second call downloads nothing; manipulated file is detected as corrupt and reloaded; offline call with existing component works, without existing component gives clear message with need; release package test ensures launcher asset contains no Python, tool, model or ffmpeg files.

### Phase 3: Game Folder, Express Installation, Engine Start, Version Management, Repair, Bug Report

**Goal:** A fresh user can do an express installation without terminal, choose versions of HD package and engine, update and play.

- **Task 3.1: Game detection and validation**
  - Files: `launcher/src/services/game.rs`
  - Procedure: File list central (`COMI.LA0..LA2`, `RESOURCE`, `MUSIC`, `SOUND`, `VOXDISK1.BAT`), select folder, search Steam/GOG candidates, normalize path, report missing files individually.
  - Test: Test folder with all files passes, each individual missing case is reported; Linux/macOS paths and Windows paths in unit tests (constructed platform-neutral).
- **Task 3.2: Express installation flow**
  - Files: screen file dropped, `services/install.rs`, integration tests dropped
  - Status 2026-12-18: screen and integration test path dropped; today `launcher/src/screens.rs` and `launcher/tests/` (lists: `ls launcher/src`, `ls launcher/tests`).
  - Procedure: Check/write target folder, download engine component only if missing or outdated, download HD base and patch packages only for missing building blocks, extract, manifest, packcheck, write state, create `scummvm.ini`. UI shows phase and progress.
  - Test: Local server delivers fixture packages; complete run in temp folder exit 0, state correct, `hd.json` correct, `.patches` correct, second run downloads nothing again; hash error aborts with clear message and clean state; fresh run downloads only engine and HD packages, no pipeline package, no ffmpeg.
- **Task 3.3: Start game and monitor process**
  - Files: `launcher/src/services/engine.rs`, `platform/*`
  - Procedure: Write/read `scummvm.ini` `[comi]`, start engine process with arguments, process exit code/log, "running" status in UI, block update/repair, terminate cleanly with process tree.
  - Test: Fake engine script that outputs arguments and exit code is started and monitored correctly; update call started in parallel is rejected; kill/stop terminates only own process tree.
- **Task 3.4: Logs and bug report**
  - Files: `launcher/src/services/report.rs`, logs screen dropped
  - Status 2026-12-18: screen file dropped; today `launcher/src/screens.rs` (list: `ls launcher/src`).
  - Procedure: Collect log sources (launcher log, pipeline log, hd_state.log, engine log, system info), replace home paths and user names, ZIP with date, issue URL with template parameters, size limit.
  - Test: Fixture logs with username/home/UNC paths are redacted; ZIP contains no original paths; missing logs do not block; issue URL correctly encoded.
- **Task 3.5: HD version catalog, recipes and version switch**
  - Files: `launcher/src/services/catalog.rs`, screen file dropped, tests `launcher/tests/version_catalog.rs`, `tests/test_release_catalog.py`
  - Status 2026-12-18: screen file dropped; today `launcher/src/screens.rs` (list: `ls launcher/src`).
  - Procedure: Load catalog from `hd_versions.json` (with cache, usable offline), show all `hd_assets_v*` releases with date, notes link, building blocks, size and recipe; mark installed and selected version. Calculate delta: from installed state, `.patches`, package cache and recipe results the minimal list of still needed packages. Update and switch download only this path; do not download cache hits again; show target size beforehand. Version switch with backup/staging, user folders `hd/audio`, `hd/videos` and unknown files remain, rollback on error; delete only after confirmation.
  - Test: Fixture catalog with multiple versions, notes and recipes; 1.0.10 to 1.0.11 downloads only the 1.0.11 patch; switch to older version uses cached packages and downloads only the missing path; version without complete assets is visible but marked as not installable and not selectable; abort in switch restores previous state; `hd/audio` and `hd/videos` preserved byte-identical; UI snapshot of version list.
- **Task 3.6: Engine build catalog and per-file engine update**
  - Files: `launcher/src/services/engine_versions.rs`, screen file dropped, tests `launcher/tests/engine_versions.rs`
  - Status 2026-12-18: screen file dropped; today `launcher/src/screens.rs` (list: `ls launcher/src`).
  - Procedure: List all engine releases (`v0.0.x`) with date, notes link and platform assets; mark installed version; target version selectable. Engine package carries file hashes per file; compare with existing files and cache before download and download only missing/changed files. Unchanged DLLs/start files are taken from installation or cache. Engine update touches no HD packages, no saves and no `hd/audio`/`hd/videos`; `scummvm.ini` remains. Rollback to earlier engine version via backup/cache.
  - Test: Fixture engine releases v1 and v2 with file hash manifest; update downloads only changed binary, not unchanged DLL, and makes no HD requests; switch to old engine version works, `scummvm.ini`, saves and HD files remain unchanged; wrong hash and abort with rollback; UI snapshot of engine tab.
- **Task 3.7: Visual check of versions screen**
  - Procedure: Screenshots of both tabs with real fixture versions (at least 1.0.3 to 1.0.11 and two engine builds) as collected HTML to Kolja, before the screen goes into a release commit.
  - Test: HTML contains all versions, date, size, delta note and clear disabled marker for unavailable versions.

### Phase 4: ScummVM Game Options

**Goal:** HD on/off, CD music, HD path and status stand in ScummVM's Game Options for COMI.

- **Task 4.1: Config resolution as testable C++ logic**
  - Files: `engines/scumm/hd_settings.h`, `engines/scumm/hd_settings.cpp`, `engines/scumm/scumm.cpp`
  - Procedure: Helper `resolveHdConfig(domain, conf)` returns `enabled`, `hdPath`, `hqMusic`, `source`. Order `hd_enabled` default true, `hd_path` active domain, `comi`, `comi-de`, sibling folder. `hd_enabled=false` returns no path. `hq_music` default true and use in `ScummEngine` instead of hard `true`.
  - Test: CxxTest `test/engines/scumm/hd_settings.h` covers all orders/defaults/false; engine build compiles; `make test` green.
- **Task 4.2: Status check HD pack**
  - Files: `engines/scumm/hd_settings.cpp`, `engines/scumm/hd_asset_manager.*`
  - Procedure: Read function for `hd.json` and base folder, returns version and counters, throws no exception, no network access.
  - Test: CxxTest with temp folder: valid `hd.json`, missing `hd.json`, broken JSON, missing folders; status message German/English? ScummVM uses existing translation mechanism `_()`, add strings in `po/`.
- **Task 4.3: GUI tab in EditGameDialog**
  - Files: `gui/editgamedialog.h`, `gui/editgamedialog.cpp`, `gui/themes/...`
  - Procedure: Tab only for COMI domains, widgets checkbox HD, checkbox CD music, path field + browse button, status label, "Check HD Pack" button. Commands `kCmdHdBrowser`, `kCmdHdCheck`; load/save in domain; use existing save/apply logic. Define layouts for default and lowres theme.
  - Test: Build all themes; `gui/dump-all-dialogs` or GUI screenshot with COMI domain; non-COMI domain does not show tab; values save in `scummvm.ini` and are there again after reopening; layout check on small resolution.
- **Task 4.4: Visual check and engine regression**
  - Procedure: Screenshot of the tab and an 8-bit vs HD run with `hd_enabled=false/true` as collected HTML to Kolja. Then `build-all.sh` affected platform, `make test`, existing `regress` evidence (as usual in project), break no existing option.
  - Test: 8-bit start with `hd_enabled=false` shows no HD log and no HD image; `hd_enabled=true` as before; `hq_music=false` uses original music.

### Phase 5: Updates, Self-Update, Rollback, Release CI

**Goal:** Launcher, engine and HD patches arrive automatically and safely.

- **Task 5.1: Update check and release metadata**
  - Files: `launcher/src/services/updater.rs`, `launcher/tests/update_check.rs`
  - Procedure: Releases API or redirect, stable/prerelease filter, platform asset selection, version comparison, `official_build` flag from build metadata; update UI states. Plan rate limit fallback like CNF (redirect first, API only if needed).
  - Test: Fixture API responses: new patch, same version, prerelease, missing platform asset, rate limit error with fallback, offline.
- **Task 5.2: Self-update helper with rollback**
  - Files: `launcher/src/services/updater.rs`, `launcher/src/bin/update_helper.rs` (separate small binary, as own release asset loaded with the update on demand), tests `launcher/tests/update_apply.rs`
  - Procedure: Fresh installation with only launcher exe as starting point. Launcher downloads update helper and new launcher binary on demand (both in release manifest with SHA-256), verifies both, starts staging next to installation with lock, exits; helper waits, backs up old files, swaps atomically, restarts, writes result file, cleans up on next start. Rollback on every error, old version remains startable. No manual download needed, helper not in launcher package.
  - Test: Real process chain and simulation helper with fake files: success from fresh installation (only old exe present), no repeated downloads on second run, abort, crash in middle of swap, locked file (simulate Windows behavior), wrong hash, missing helper fetch, rollback restores byte identity; second start reads result and shows new or restored version.
- **Task 5.3: Rollback to previous version**
  - Files: `launcher/src/services/updater.rs`, settings screen dropped
  - Status 2026-12-18: screen file dropped; today `launcher/src/screens.rs` (list: `ls launcher/src`).
  - Procedure: List earlier stable releases, download, check, pair of launcher+engine, user data remains.
  - Test: Rollback to fixture release, state shows old version, saves and own `hd/audio` remain unchanged.
- **Task 5.4: CI release job and catalog generator**
  - Files: `.github/workflows/build.yml` or new workflow, `scripts/release_manifest.py`, `scripts/generate_release_catalog.py`, `launcher/tests/catalog_freshness.rs`
  - Procedure: Collect engine and launcher artifacts per platform, create `SHA256SUMS.txt`, `release.json` and `hd_versions.json`, create release on tag, notes from commits/issues; official build stamp in launcher and engine. Catalog generator reads all GitHub releases (`hd_assets_v*`, engine tags) and the recipe table, checks every asset URL/size/hash against reality and marks incomplete versions explicitly.
  - Test: Dry run in PR creates manifest/sums/catalog as artifact; tag run creates release; a broken platform job prevents no false "all packages" manifest; catalog freshness test fails if a new HD or engine release exists on GitHub but is missing in catalog/recipe, or a recipe points to a missing asset.
- **Task 5.5: Engine version switch and rollback history**
  - Files: `launcher/src/services/engine_versions.rs`, `launcher/src/services/updater.rs`, tests `launcher/tests/engine_rollback.rs`
  - Procedure: Keep earlier engine builds in cache/backup (at least the previous version), selection in versions screen, update only the engine part without HD package download; engine and launcher remain separately versionable. Show which files are swapped and which remain from cache/installation.
  - Test: Back and forth switch between two fixture engine versions downloads only missing parts the second time; HD files remain byte-identical and are not requested; locked file simulates error with rollback; state shows correct `engine_version` and `engine_file_hashes`.


### Phase 6: Full Upscaler Bridge and On-Demand Creation

**Goal:** The launcher sets up Python, tools and models itself and runs the existing pipeline with progress and cancel.

- **Task 6.1: Component list and provisioning**
  - Files: `setup_wizard/components.py` or `pipeline_components.json`, `launcher/src/services/components.rs`
  - Procedure: Entries for the pipeline package (contains Python runtime and the unchanged pipeline code from the repo, loaded on demand), NUTcracker, RealESRGAN-NCNN-Vulkan per OS, alpha bleed model incl. `.pth` and Torch only when alpha bleed is used, ffmpeg only for music, Kaggle optional. URLs, versions, sizes, SHA-256, license, target subfolder. Download, check, unpack, "installed/outdated" status. The launcher itself remains free of these files.
  - Test: Manifest validation; fixture downloads land at expected location; wrong hash/license-required file missing -> error; offline state shows missing components.
- **Task 6.2: JSON bridge to pipeline**
  - Files: `setup_wizard/bridge.py`, changes in `setup_wizard/pipeline.py` only for progress callbacks, `tests/test_launcher_contract.py`
  - Procedure: CLI entrypoint with `--config`, `--target`, `--json-events`, cancel sentinel; events for every step, progress, log, result, error. Existing `pipeline.run` logic remains the only execution. No shell concatenation.
  - Test: `python3 tests/test_launcher_contract.py` with monkeypatch pipeline: order of events, progress, error, abort; `python3 setup.py --version` and existing pipeline calls continue to work; test proves that exactly one pipeline module exists.
- **Task 6.3: Upscaler screen and run control**
  - Files: screen file dropped, `launcher/src/services/pipeline.rs`
  - Status 2026-12-18: screen file dropped; today `launcher/src/screens.rs` (list: `ls launcher/src`).
  - Procedure: Represent all options from config, preflight (GPU/Vulkan, RAM, disk space, component status), progress per step, log, cancel, resume, one run per machine, result in state, target folder. Kaggle only hidden/optional.
  - Test: Fake helper sends events; UI states checked; cancel terminates process cleanly and lock is released; second start blocked; missing space shows error before start.
- **Task 6.4: Real full run evidence**
  - Procedure: On a test machine with small test data set or existing game (not in CI) start full mode until extraction, alpha, deploy, pack check run through. Note duration, memory, errors. If alpha bleed is moved to NCNN, separate task with measurement comparison.
  - Test: Evidence report with exit code, created files, `hd.json`, log; mark untested platforms as "not measured".

### Phase 7: Extras: Videos, Music, BYOD, Pro Self-Build

- **Task 7.1: 4K videos**
  - Files: `launcher/src/services/videos.rs`, screen file dropped
  - Status 2026-12-18: screen file dropped; today `launcher/src/screens.rs` (list: `ls launcher/src`).
  - Procedure: Fetch archive.org list, selection, size, resume, hash/target size as available, target `hd/videos`, status.
  - Test: Fixture list and local file, corrupt/aborted file, resume, already existing files are not downloaded again; missing network shows clear message.
- **Task 7.2: Music import**
  - Files: `launcher/src/services/music.rs`, screen file dropped
  - Status 2026-12-18: screen file dropped; today `launcher/src/screens.rs` (list: `ls launcher/src`).
  - Procedure: Select OST folder, download ffmpeg component if needed, call `convert_ost.py`, coverage of the 125 cues, do not replace existing WAVs without confirmation, result in state.
  - Test: Small fixture FLAC/WAV chain with downloaded ffmpeg; missing ffmpeg/FLAC correct message; cue coverage matches fixture.
- **Task 7.3: Bring-your-own**
  - Files: screen file dropped, `services/packcheck.rs`
  - Status 2026-12-18: screen file dropped; today `launcher/src/screens.rs` (list: `ls launcher/src`).
  - Test: Own HD folder with correct/broken structure, `hd.json` is written, no extraction/upscaling steps run.
- **Task 7.4: Optional source build in launcher (dev and repo builds)**
  - Files: `launcher/src/services/build.rs`, screen file dropped, tests `launcher/tests/self_build.rs`
  - Status 2026-12-18: screen file dropped; today `launcher/src/screens.rs` (list: `ls launcher/src`).
  - Procedure: Two sources: (a) local folder with repo checkout, detected by `build/build-all.sh` and `scummvm/fork`; (b) remote ref of `harrytyp/comiupscale` (`main`, tag, commit) loaded as source tarball on demand, record commit SHA. Preflight: toolchain check (gcc/clang, make, cmake, pkg-config, git/bash; Windows MSYS2/MinGW or WSL), system packages via `build/install-deps.sh` with elevation (pkexec/osascript) only after confirmation, optional portable build toolchain component on demand for Windows, otherwise clear display what is missing. Build command `bash build/build-all.sh native` in own work folder, live log, progress, cancel only own process tree. Check successful artifacts in `build/out` (PE/ELF/Mach-O, `--version`, HD check like CI), then adopt as local engine version with `official_build=false`, commit/ref and build time into the installation. Official engine state remains untouched until successful adoption; HD packages, saves and `scummvm.ini` remain untouched. No shell call with unverified user text.
  - Test: Fixture repo with `build/build-all.sh` that creates a fake binary: local folder builds and adopts; remote tarball is downloaded, SHA-checked and built; missing commit/ref and missing toolchain create clear state; abort kills only own processes and leaves old state intact; failing build changes nothing; dev build carries `official_build=false`, is not replaced by self-update and can be switched against official build in versions screen. Test ensures: launcher release asset contains neither source code nor toolchain.
- **Task 7.5: Android-prepared separation**
  - Files: `launcher/src/services/platform_caps.rs`
  - Procedure: Capability matrix (desktop yes/no), screens hide full upscaler, self-build, local videos/music conversion on Android; core services remain UI-close without desktop API. No Android build in this round.
  - Test: Compiled desktop shows all capabilities; unit test with `Platform::Android` hides exactly the forbidden capabilities.

### Phase 8: Acceptance, Docs, Cleanup

- **Task 8.1: End-to-end tests and acceptance report**
  - Files: `reports/launcher/acceptance.md`, screenshot HTML
  - Procedure: Tick off section 1.8 per platform as far as hardware available; mark everything else as "not measured". Visual check to Kolja.
  - Test: Commands and exit codes in report, screenshots, logs.
- **Task 8.2: Update docs**
  - Files: `README.md`, `docs/LAUNCHER.md`, `docs/RELEASE-PROCESS.md`, `docs/ASSET_PIPELINE.md`, `docs/BUILD_MATRIX.md`
  - Content: One-click path, what launcher can/cannot do, ScummVM tab, portable paths, updates, rollback, full run prerequisites, HD version catalog and recipes, engine build selection, legal notes.
- **Task 8.3: Mark old entry points**
  - Files: `setup.sh`, `scripts/install.sh`, `setup.py`, `setup_wizard/gui.py`
  - Procedure: Do not delete without approval. Document as "deprecated, called by launcher/not the user path anymore"; wrappers remain functional for developers. Do not build a second pipeline.
- **Task 8.4: Final report to Kolja**
  - Files: `reports/launcher/summary.md`
  - Test: All acceptance criteria from section 1 with status, evidence, open points.

---

## 5. Test and Verification Commands (Target Picture)

These commands are introduced with the tasks. They must run in CI as far as CI can execute them.

```bash
# Launcher
cargo test --manifest-path launcher/Cargo.toml
cargo run --manifest-path launcher/Cargo.toml -- --selftest
cargo run --manifest-path launcher/Cargo.toml -- --headless --page home --size 1280x800 --out launcher/tests/snapshots/home.png
cargo run --manifest-path launcher/Cargo.toml -- --headless --page setup --state error --size 390x844 --out launcher/tests/snapshots/setup-mobile.png

# Python bridge and existing script tests
python3 tests/test_launcher_contract.py
python3 tests/test_pack_manifest.py

# ScummVM
# in the configured build tree of the fork
make -j"$(nproc)" test
bash build/build-all.sh native
# check GUI tab with test data, then visual HTML to Kolja

# Regression protection per project rule
# run existing measurement and visual runs with hd_enabled=true and hd_enabled=false
# and document in final report with exit code and log path
```

**Acceptance criterion:** No task counts as done if the associated test has not actually run. No report claims a platform works if it has not run in CI or on real hardware.

---

## 6. Risks, Assumptions and Open Decisions

1. **Rune is pre-release.** APIs can change, the build needs a pinned `dev` commit and `[patch.crates-io]` entries. We pin and document every update as its own commit with before/after `--selftest` and snapshots. If Rune does not deliver a needed native capability in Phase 0 (e.g. file dialog or process control), a small platform shim is added and noted in the plan before feature code is created.
2. **Rust toolchain missing on the current host.** Before Phase 0 Rust stable must be installed or a build container used. This is a prerequisite, not an implementation detail.
3. **Torch size.** Full mode currently needs both NCNN-Vulkan and Torch for alpha bleed. Option A: load Torch CPU as an additional on-demand component that is only needed at the alpha bleed step (larger download, more disk space, installed only on demand). Option B: move alpha bleed to the NCNN binary (less runtime, needs measurement comparison with existing results). Proposal: Option B only after measurement comparison, otherwise Option A. Decision in Phase 6 before implementation.
4. **ScummVM tab without downloads.** The plan keeps network, patch application and updater out of ScummVM because ScummVM's `system()` prohibition, mobile sandboxes and its own update system make it unnecessarily complicated. The switches and local check are in. If Kolja wants download buttons in the tab too, that is a separate additional task with C++ network/patch code and clear maintenance boundary.
5. **Upstream merge costs.** Changes to `gui/editgamedialog.cpp` remain small and encapsulated in own commands; new logic lies in `engines/scumm/hd_settings.*`. Thus ScummVM updates remain mergeable.
6. **Signing.** Without Windows code signing and macOS notarization systems show warnings. The plan does not change that secretly. Either Kolja provides certificates/Apple identity or the warning is documented and explained in UI text.
7. **Language and art license.** Monkey Island style is achieved through own motifs, colors and free fonts. No LucasArts files. Kolja sees the screens before the first commit.
8. **Android.** The UI choice Rune suits Android per README, but is new there. The plan builds in this round only the capability matrix and forbids desktop-only assumptions in core services. An Android build later needs an engine build and Android storage concept, which is not part of this plan approval.
9. **On-demand means network dependency the first time.** Without connection only already installed components remain usable. The launcher must show this clearly and offer retry. All component URLs must remain reachable permanently or be led via a maintained mirror fallback; this is provided as an optional field in the manifest schema.
10. **Toolchain procurement is platform-dependent.** Self-build remains optional. Linux/macOS need system packages and rights, Windows MSYS2/MinGW or WSL. The launcher may install nothing without consent and must honestly block when toolchain is missing. Portable toolchain components are large and loaded only on explicit click.
11. **Old versions are only as good as their release assets.** Not every HD or engine version is completely reconstructible from existing assets. The catalog checks recipes against real assets and marks gaps honestly as not installable. Old recipes must be maintained when creating new releases; the catalog freshness test in CI prevents an existing version from silently being missing. The package cache can become several GB large; the launcher shows its size and allows removing individual non-installed versions only on explicit approval.

---

## 7. Recommended Order and Approval Points

1. Phase 0 (Rune spike) and Phase 4 (ScummVM logic/helper) can start in parallel because they are independent. The GUI tab follows after the spike and is committed only after Kolja's visual check.
2. Then Phase 1 (theme/screens), directly with visual HTML to Kolja. Continue only after approval.
3. Phase 2 and 3 build the express path. Then first real end-to-end test without Python on the user system.
4. Phase 5 brings updates and release CI. Before each push to users, versions flow here.
5. Phase 6 brings the full upscaler. Decision Torch/NCNN and scope of the on-demand pipeline package agreed with Kolja beforehand.
6. Phase 7 and 8 close extras, self-build, docs and acceptance.

**Approval by Kolja:** Confirm this plan or name changes. Then I start with Phase 0 and Phase 4 without UI-visible changes; the first UI screens come as collected HTML for visual check before they go into a release commit.
