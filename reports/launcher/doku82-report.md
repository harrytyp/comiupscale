# Doku-Bericht Phase 8.2: docs/LAUNCHER.md nach Phase 7.2, 7.4 und 7.5

Stand 2026-12-17, Branch `launcher-doku2` auf lokalem `main` (`00140292`,
`origin/main` = `00140292`). Rolle coder: keine Builds, keine Tests, keine
Emulator-/Headless-Laeufe ausgefuehrt. Kein Push, kein Merge, kein Tag.

## Ergebnis

- `docs/LAUNCHER.md` auf den Stand von `main` (`00140292`) gebracht:
  - Musik-Import (Phase 7.2): neuer Abschnitt `Musik-Import`; Extras-Tabelle und
    Extras-/State-Beschreibung ergaenzt; State-Feld `music` dokumentiert.
  - Selbstbau-Dienst (Phase 7.4): neuer Abschnitt `Selbstbau-Dienst` und neuer
    Modul-Eintrag `build`.
  - Faehigkeitsmatrix (Phase 7.5): neuer Abschnitt `Faehigkeitsmatrix` und
    Modul-Eintrag `platform_caps`.
  - Modulzahl von 18 auf 21 (`launcher/src/services/mod.rs:1-21`), Teststand
    von 243 auf 260 aktualisiert, geaenderte Zeilenangaben in `app.rs`,
    `screens.rs`, `state.rs` nachgezogen.
- Phase 7.4b (Remote-Ref-Source-Tarball) ist auf `main` nicht vorhanden:
  `git log --grep=7.4b main` und `grep -n 74b docs/LAUNCHER_PLAN.md` liefern
  keine Treffer, `launcher/src/services/build.rs` enthaelt nur den lokalen
  Quellordner-Dienst. 7.4b wurde daher nicht beschrieben; der Hinweis steht im
  Abschnitt `Selbstbau-Dienst`.

## Geaenderte Abschnitte in docs/LAUNCHER.md

- Architektur und Datenfluss: Rahmen-/Navigationsangaben und Modulumfang
  aktualisiert.
- Screens: Seiten-/Screen-Auswahl, Tabellenangaben fuer alle zehn Seiten und
  Extras-Beschreibung (Musik-Karte) aktualisiert.
- Module: 21 Module, neue Eintraege `build`, `music`, `platform_caps`,
  `state`-Eintrag um `music` ergaenzt.
- State und Pfade: verschobene `state.rs`- und `app.rs`-Zeilen nachgezogen,
  optionales Feld `music` ergaenzt.
- Neue Abschnitte: `Musik-Import`, `Selbstbau-Dienst`, `Faehigkeitsmatrix`.
- Bauen und Testen: Testlisten und Builder-Nachweis auf 260 bestandene Tests
  (85 Lib, 96 Bin, 0 `update_helper`, 79 Integration, 0 Doc-Tests, 0
  fehlgeschlagen) nach `reports/launcher/phase75-report.md:44-51`.
- Grenzen und Nicht-Ziele: nicht gemessene Klick-/Build-Pfade der neuen
  Phasen, 7.4b-Luecke, unvollstaendige ffmpeg-Spec und fehlender
  Android-Build/Lauf; verschobene `app.rs`/`screens.rs`-Refs nachgezogen.

## Nachgezaehlte Zeilenangaben (Stichprobe, alle gegen `main`)

| Datei:Zeile | Gepruefter Inhalt |
| --- | --- |
| `launcher/src/services/mod.rs:1-21` | 21 Moduldeklarationen, u. a. `build` `:2`, `music` `:13`, `platform_caps` `:17` |
| `launcher/src/services/music.rs:13` / `:14` | `MUSIC_MAP_REL_PATH` / `CONVERT_SCRIPT_REL_PATH` |
| `launcher/src/services/music.rs:51` / `:69` | `parse_map` / `read_map` |
| `launcher/src/services/music.rs:75` / `:91` | `ost_source_for` / `analyze_coverage` |
| `launcher/src/services/music.rs:104` / `:163` | `ensure_ffmpeg` / `import_ost` |
| `launcher/src/services/music.rs:126` / `:128` | `run_convert_ost` / `var_os("PATH")` |
| `launcher/src/services/music.rs:214` / `:219` / `:239` | `load_ffmpeg_specs` / `repo_root` / `default_python` |
| `launcher/src/services/state.rs:193-300` | `MUSIC_FIELD`, `MusicState`, parse/read/write Musik-State |
| `launcher/src/services/state.rs:310-338` / `:340-369` | `to_json` / atomarer State-Writer |
| `launcher/src/services/state.rs:371-490` | Upscaler-Ergebnisdatei |
| `launcher/src/app.rs:39-45` / `:48-53` | `Page::available_on` / `Page::all_for` |
| `launcher/src/app.rs:382-385` / `:418-420` / `:494-505` | `ExtrasUi`-Musikfelder / Production-Lesen / Demo-Werte |
| `launcher/src/app.rs:627-682` / `:1087-1093` | `ExtrasUi::import_music` / `extras_music_action` |
| `launcher/src/app.rs:1315-1319` / `:1326` | `nav_row`/`nav_row_for` / `Page::all_for`-Schleife |
| `launcher/src/app.rs:205-338` / `:311-338` | `EngineUi` / `switch_selected` |
| `launcher/src/app.rs:388-682` / `:909-1001` / `:1004-1066` | `ExtrasUi` / `UpscalerUi` / Upscaler-Aktionen |
| `launcher/src/app.rs:1069-1094` / `:1319-1360` | Extras-Aktionen / `nav_row_for` |
| `launcher/src/app.rs:1230-1292` / `:1152-1184` / `:1145-1150` / `:1280-1290` | `view` / Fenstergroesse / Update-Hinweis |
| `launcher/src/screens.rs:269-330` | `screen`, `screen_for`, `unavailable_screen` |
| `launcher/src/screens.rs:299` / `:300` | `EXTRAS.disabled` / Upscaler-Hinweis |
| `launcher/src/screens.rs:1968-2077` | `extras_music_card` |
| `launcher/src/screens.rs:2165` / `:2224` | Musik-Karte in beiden Extras-Layouts |
| `launcher/src/screens.rs:1811-2229` | `extras_window` bis `extras` |
| `launcher/src/screens.rs:1393-1780` | Upscaler-Optionen bis `upscaler` |
| `launcher/src/screens.rs:355-441` / `:2231-2311` | Rollback-Liste / `update` |
| `launcher/src/screens.rs:741-819`, `:35-57`, `:59-81`, `:131-153`, `:254-267`, `:227-252`, `:841-924`, `:179-201`, `:1013-1073`, `:203-225`, `:1263-1338` | uebrige Screen-Builder laut Tabelle |
| `launcher/src/services/build.rs:32` / `:191` | `BuildSource` / `check_source` |
| `launcher/src/services/build.rs:272` / `:293` / `:304` | Toolchain-Checks / `preflight` |
| `launcher/src/services/build.rs:594` / `:602` | `BuildSession` / `start_build` |
| `launcher/src/services/build.rs:649`, `:653`, `:669`, `:687`, `:700`, `:742` | `pid`, `log_path`, `poll`, `wait`, `cancel`, `Drop` |
| `launcher/src/services/build.rs:537`, `:545`, `:578` | `read_log`, `read_log_tail`, `read_progress` |
| `launcher/src/services/build.rs:309`, `:335`, `:385` | `detect_format`, `parse_version`, `check_artifact` |
| `launcher/src/services/build.rs:25`, `:528`, `:533` | `VERSION_TIMEOUT`, `default_artifact_path`, `check_build_artifact` |
| `launcher/src/services/build.rs:758` / `:790` | `adopt_at` / `adopt` |
| `launcher/src/services/platform_caps.rs:9` / `:11` / `:12` | `Platform` / `Desktop` / `Android` |
| `launcher/src/services/platform_caps.rs:16` / `:24` / `:31` | `host` / `id` / `capabilities` |
| `launcher/src/services/platform_caps.rs:40` / `:48` / `:57` | `Capabilities` / `desktop` / `android` |
| `launcher/src/services/platform_caps.rs:72`, `:79`, `:89` | drei Unit-Tests |
| `launcher/tests/music.rs:101`, `:122`, `:195`, `:235`, `:252` | fünf Musik-Integrationstests |
| `launcher/tests/self_build.rs:143`, `:169`, `:212`, `:249`, `:319`, `:388` | sechs Selbstbau-Integrationstests |
| `reports/launcher/phase72-report.md:17-45`, `:57-65`, `:69-93`, `:108-116`, `:126-137` | State, UI, Tests, ffmpeg-Grenze, Builder |
| `reports/launcher/phase74-report.md:11-61`, `:63-97`, `:129-135`, `:148-162` | Dienst, Tests, Builder, offene Punkte |
| `reports/launcher/phase75-report.md:9-21`, `:37-42`, `:44-51`, `:57-66` | Matrix, Tests, Builder, Gegenpruefung |

Hinweis: `setup_wizard/pipeline_components.json` ist im Sparse-Worktree nicht
ausgecheckt, aber in Git getrackt; die bestehende Referenz
`setup_wizard/pipeline_components.json:1-10` bleibt gueltig.

## Was nicht aufgenommen wurde

- Phase 7.4b (Remote-Ref-Source-Tarball): nicht auf `main` (`00140292`), daher
  nicht beschrieben.
- Keine neuen Features oder unbelegten Aussagen; nicht gemessene Pfade sind im
  Dokument als "nicht gemessen" markiert (echter Musik-Importlauf mit
  vollstaendiger ffmpeg-Spec und GUI-Klick, echter Bau ueber den Launcher,
  PE-/Mach-O-Ausfuehrung, Windows/MSYS2/WSL, Android-Build/-Lauf/Emulator).
- Code, `README.md`, `docs/LAUNCHER_PLAN.md`, `docs/RELEASE-PROCESS.md`,
  `docs/ASSET_PIPELINE.md`, `docs/BUILD_MATRIX.md`, andere Berichte, `scummvm/`,
  `tools/`, `Cargo.toml`/`Cargo.lock` wurden nicht beruehrt.
- Fremde uncommittete Aenderungen im Haupt-Worktree bzw. Arbeitsbaum
  (`scripts/setup_build_env.sh`, `opencode.json`, `run/`) wurden nicht
  angefasst oder committet.

## Builder-Hinweis

- Der Coder hat keinen Build und keinen Test ausgefuehrt. Zu pruefen sind der
  Diff (nur `docs/LAUNCHER.md` und dieser Bericht) und die Stichprobe der
  `datei:zeile`-Angaben; ein Cargo- oder Emulatorlauf ist fuer diese reine
  Doku-Lane nicht erforderlich. Ein Commit auf `launcher-doku2` als
  `harrytyp` ist vorhanden; kein Push, kein Merge, kein Tag.

## Builder-Pruefung (2026-12-17)

- Diff gegen `00140292`: genau `docs/LAUNCHER.md` und dieser Bericht
  (2 Dateien, +365/-51), keine ausfuehrbare Zeile, keine Aenderung an
  `launcher/`, `scummvm/` oder `Cargo.toml`/`Cargo.lock`.
- Zeilenangaben: alle Angaben der Tabelle gegen `02a38aa3` geprueft, keine
  Abweichung; zusaetzlich alle `datei:zeile`-Referenzen in
  `docs/LAUNCHER.md` im Dateibereich vorhanden.
- `./launcher/cargo.sh test`: rc=0; 260 bestanden, 0 fehlgeschlagen
  (85 Lib, 96 Bin, 0 `update_helper`, 79 Integration, 0 Doc-Tests).
  Umgebungsarbeiten wie in Phase 7.5: `git sparse-checkout add LICENSES`
  wegen `theme::tests::fonts_load_and_have_licenses`, sowie
  `VK_ICD_FILENAMES`/`LD_LIBRARY_PATH` auf die vorhandene SwiftShader-ICD
  fuer die Headless-Smoke-/Snapshot-Tests.
- C++-Build-Check: Slot-Worktree hat kein `build-x11`; daher
  `flock /opt/data/projects/comi-hd/autopilot/build.lock make -j1` im
  Haupt-Repo `/opt/data/local/comi-hd-repo/scummvm/fork/build-x11` auf `main`
  gefahren, rc=0 (Branch aendert kein C++).
- Ergebnis: Freigabe; keine inhaltlichen Korrekturen an der Doku noetig.
