# COMI Launcher Phase 7.4: Selbstbau aus lokalem Repo-Ordner (Dienst-Kern)

Stand 2026-12-16, Branch `launcher-74` auf lokalem `main` (`136ba615`).
Auftrag Task 7.4 aus `docs/LAUNCHER_PLAN.md:417-420`, Anforderung `:73`.
Kein Scoring-Fortschritt, keine Aenderung ausserhalb `launcher/` und
`reports/launcher/`. Kein Push, kein Merge, kein Tag. Keine Builds oder Tests
durch den Coder; die Pruefkommandos stehen unten fuer den Builder.

## Umsetzung

- `launcher/src/services/build.rs` (neu, in `launcher/src/services/mod.rs:2`
  als `pub mod build;` alphabetisch nach `archive` eingetragen):
  - Datentypen `BuildSource` (`:32`), `ToolchainReport` (`:43`), `Preflight`
    (`:55`), `BinaryFormat` (`:67`), `ArtifactReport` (`:84`), `BuildRequest`
    (`:94`), `BuildExit` (`:101`), `BuildProgress` (`:110`) und `BuildResult`
    (`:117`).
  - `check_source` (`:191`): prueft lokalen Repo-Ordner auf
    `build/build-all.sh` (Datei) und `scummvm/fork` (Ordner), benennt fehlende
    Pfade mit `build source: missing ...`; liest Commit-SHA, Ref und Dirty-Status
    per `git -C <root>` (ohne Shell), letzterer als Warnung. Commit/Ref bleiben
    fuer nicht-Git-Ordner leer mit Warnung.
  - `check_toolchain_with_path` (`:272`) / `check_toolchain` (`:293`): prueft
    `gcc` oder `clang` sowie `make`, `cmake`, `pkg-config`, `git`, `bash`
    einzeln im uebergebenen bzw. Standard-`PATH`; fehlende Werkzeuge stehen
    einzeln in `missing` (`gcc/clang` als gemeinsamer Eintrag), es wird nichts
    nachinstalliert. `preflight_with_path` (`:298`) / `preflight` (`:304`)
    liefern Quelle und Toolchain-Bericht.
  - `start_build` (`:602`): setzt `Lock::acquire` auf `lock_path`,
    schreibt stdout/stderr in `log_path`, ruft genau
    `Command::new("bash").arg("build/build-all.sh").arg("native")` mit
    `current_dir(source.root)`, ohne Shell-String und ohne Nutzertext im
    Kommando; `platform::configure_process_group` setzt den eigenen
    Prozessbaum. `BuildSession` (`:594`) bietet `pid` (`:649`), `log_path`
    (`:653`), nicht blockierendes `poll` (`:669`), `wait` (`:687`) und
    `cancel` (`:700`); `cancel` beendet nur die eigene Prozessgruppe
    (TERM, 2 s Gnade, KILL), `finalize` gibt den `Lock` frei, `Drop` (`:742`)
    raeumt einen noch laufenden eigenen Baum ab. Fehler beim Lock-Erwerb
    (z. B. zweiter Start) passieren vor Log-Anlage und Prozessstart.
  - `read_log` (`:537`), `read_log_tail` (`:545`) und `read_progress` (`:578`)
    lesen die Logdatei ohne Sperre/Warten; `read_progress` erkennt
    `Step N/M` und Prozentangaben.
  - `detect_format` (`:309`) erkennt ELF-, PE- (`MZ`) und Mach-O-Magic
    (inkl. Fat-Varianten), `parse_version` (`:335`) extrahiert grob einen
    Versionsstring mit mindestens zwei Zahlenpunkten (z. B. `2.9.0` aus
    `ScummVM 2.9.0 (fixture)`).
  - `check_artifact` (`:385`) prueft Datei vorhanden/file, Format-Magic,
    startet `<artefakt> --version` mit Timeout (`VERSION_TIMEOUT` `:25`, 10 s),
    beendet bei Timeout den eigenen Prozess und liefert `sha256` per
    `download::sha256_file`; `default_artifact_path` (`:528`) waehlt
    `build/out/scummvm` bzw. `scummvm.exe` auf Windows,
    `check_build_artifact` (`:533`) prueft das Standardartefakt.
  - `adopt` (`:790`) / `adopt_at` (`:758`) validieren Commit-SHA, Version und
    SHA-256 und liefern `BuildResult` mit `official_build=false`,
    `engine_version`, `build_time` (Unix-Sekunden), `commit_sha`, `ref_name`
    (Ref), Format, Artefakt-Hash und -Pfad zurueck. Die Funktion schreibt
    nichts in die Installation, keine State-Datei und keine `scummvm.ini`.
- `launcher/tests/self_build.rs` (neu): Fixture-Repo mit
  `build/build-all.sh`, leerem `scummvm/fork` und eingebettetem x86_64-ELF-
  Fake-Binary (`FAKE_ELF` `:36`), das bei `--version`
  `ScummVM 2.9.0 (fixture)` ausgibt; Git-Fixture-Commit in
  `init_fixture_git` (`:110`), Repo-Anlage in `fixture_repo` (`:129`).

## Tests (Erfolgskriterium)

`cargo test --manifest-path launcher/Cargo.toml --test self_build` muss gruen
sein; sechs Integrationstests:

1. `source_check_requires_build_script_and_fork_dir_before_start`
   (`launcher/tests/self_build.rs:143`): fehlendes `build/build-all.sh` und
   fehlender Ordner `scummvm/fork` ergeben benannte Fehler; vollstaendiger
   Ordner wird erkannt, inkl. Warnung ohne Git-Commit.
2. `toolchain_check_names_missing_tools_individually`
   (`launcher/tests/self_build.rs:169`, `cfg(unix)`): Fixture-PATH mit allen
   Tools ausser `cmake` meldet genau `cmake`; leeres PATH meldet
   `gcc/clang`, `make`, `cmake`, `pkg-config`, `git`, `bash`; `clang` wird
   als GCC-Alternative akzeptiert.
3. `artifact_check_recognizes_elf_pe_macho_and_rejects_missing_or_bad_magic`
   (`launcher/tests/self_build.rs:212`): ELF-/PE/Mach-O-Magic, fehlende
   Datei, Shebang-Datei als Nicht-Binary, Versionsparser.
4. `fixture_repo_builds_with_log_verifies_artifact_and_adopts_non_official`
   (`launcher/tests/self_build.rs:249`, `cfg(linux, x86_64)`): Fixture-Repo
   baut per `bash build/build-all.sh native`; Log enthaelt Fortschritt und
   `build done`; `check_build_artifact` liefert Format ELF, Version `2.9.0`,
   `ScummVM 2.9.0 (fixture)`, 64-Zeichen-SHA-256; `adopt` liefert
   `official_build=false`, Engine-Version `2.9.0`, Fixture-Commit-SHA, Ref,
   Build-Zeit; vorhandene Engine-Datei und State-Datei in einem separaten
   Installationsordner bleiben bytegleich.
5. `cancel_ends_own_process_tree_releases_lock_and_keeps_install_untouched`
   (`launcher/tests/self_build.rs:319`, `cfg(unix)`): zweiter Start wird vor
   Log/Prozessstart am Lock abgelehnt; waehrend des Laufs ist `read_log`
   lesbar; `cancel` beendet Shell und gestarteten `sleep`-Sohn, setzt
   `cancelled=true`, gibt den `Lock` frei (erneut acquire bar) und laesst die
   vorhandene Engine-/State-Datei bytegleich.
6. `failed_build_reports_exit_and_leaves_installation_untouched`
   (`launcher/tests/self_build.rs:388`, `cfg(unix)`): Fixture-Skript endet mit
   Exit 7, Log enthaelt `compile exploded`, kein Artefakt, Lock frei,
   Installationsdateien bytegleich.

Zusaetzlich bleiben die vorhandenen 243 Tests unveraendert; `services/mod.rs`
hat nur die eine neue Modulzeile.

## Was der Builder pruefen muss

1. `cargo test --manifest-path launcher/Cargo.toml --test self_build`
   (erwartet 6 bestanden, Exit 0; Test 4 nur auf Linux x86_64, Tests 2, 5, 6
   auf Unix).
2. `cargo test --manifest-path launcher/Cargo.toml` (erwartet weiterhin
   gruen, Exit 0, inkl. der bestehenden 243 Tests).
3. Falls vorhanden `./launcher/cargo.sh test` bzw. `./launcher/cargo.sh check`.
4. Git-Fixture-Abhaengigkeit: der Test legt temporaere Repos unter
   `std::env::temp_dir()/comi-hd-self-build-*` an, braucht `git`, `bash`,
   `cp`, `chmod`, `sleep` und Schreibrechte im Temp-Ordner; keine Netz-/
   Emulator-/GUI-Laeufe noetig.
5. Gegenpruefung Diff: keine Aenderung an `screens.rs`, `app.rs`, `main.rs`,
   `state.rs`, `install.rs`, `engine_versions.rs`, `updater.rs`,
   `components.rs`, `videos.rs`, `music.rs`, `tests/music.rs`,
   `reports/launcher/phase72-report.md`, `reports/konform/issue65b/scummvm_issue65.ini`,
   `scripts/patches_manifest.txt`, `build/`, `tools/`, `setup_wizard/`,
   `scummvm/`, `src/`, `third_party/`.

## Builder-Pruefung (2026-12-17)

- Erster Lauf `./launcher/cargo.sh test --test self_build`: Exit 101, 5/6
  bestanden; `fixture_repo_builds_with_log_verifies_artifact_and_adopts_non_official`
  scheiterte an `read_progress(...).percent == Some(100)`. Ursache:
  `parse_progress_line` (`launcher/src/services/build.rs:556`) behielt `/` im
  Token, sodass `Step 1/1` nicht als Zahl/Dividend zerlegt wurde. Korrigiert
  auf `split(|c: char| !c.is_ascii_digit())`.
- `./launcher/cargo.sh test --test self_build`: Exit 0, 6 bestanden,
  0 fehlgeschlagen.
- `./launcher/cargo.sh test`: Exit 0, 249 bestanden, 0 fehlgeschlagen
  (82 Lib, 93 Bin, 5 `catalog_freshness`, 4 `engine_rollback`, 3
  `engine_versions`, 6 `pipeline_components`, 6 `self_build`, 4 `smoke`,
  1 `snapshots`, 11 `update_apply`, 8 `update_check`, 6 `update_rollback`,
  8 `upscaler`, 4 `version_catalog`, 1 `versions_sicht`, 7 `videos`).
  Im Sparse-Worktree fehlte `LICENSES/`; per `git sparse-checkout add
  LICENSES` lokal materialisiert (keine Aenderung am Branch-Diff). Headless-
  Tests liefen mit Puppeteer-SwiftShader per `VK_ICD_FILENAMES` und
  `LD_LIBRARY_PATH` (System hat keinen Vulkan-Treiber).
- `./launcher/cargo.sh check`: Exit 0.
- `flock /opt/data/projects/comi-hd/autopilot/build.lock make -j1` in
  `/opt/data/local/comi-hd-repo/scummvm/fork/build-x11`: Exit 0 (Slot-Worktree
  hat kein konfiguriertes `build-x11`; Branch aendert kein C++).
- Zeilenangaben in diesem Bericht stichprobenartig gegen den Branch-Stand
  geprueft: keine Abweichung. Diff `136ba615..HEAD`: 4 Dateien, +1352/-0,
  3 Commits vor der Builder-Korrektur.

## Offene Punkte / Hinweise

- Fuer diesen Coder-Lauf wurden keine Builds, keine Tests und keine
  Emulator-/Headless-Laeufe ausgefuehrt; die Tests werden vom Builder gefahren.
- Der Test 4 bettet ein kleines vorkompiliertes x86_64-Linux-ELF-Fixture ein,
  damit Formatpruefung und `--version` wirklich gegen ein ausfuehrbares
  ELF-Binary laufen; PE-/Mach-O-Erkennung wird ueber Magic-Bytes geprueft.
  Auf anderen Hosts ist dieser Fall per `cfg` ausgeschlossen, die uebrigen
  Format-/Quell-/Toolchain-Tests bleiben portabel.
- `adopt` liefert die Werte nur zurueck; die tatsaechliche Installation,
  State-Felder und Umschaltung im Versionsbildschirm sind Aufgabe der
  spaeteren Screen-/Installations-Briefings. Die uebrigen 7.4-Teile
  (Remote-Tarball, `screens/build.rs`, Windows/MSYS2/WSL, On-Demand-
  Nachinstallieren der Toolchain, `install-deps.sh`-Elevation) sind nicht Teil dieses
  Dienst-Kerns.
