# Build-Uebernahme nach erfolgreichem Selbstbau (Task 7.4, Vorarbeit)

Datum: 2026-12-17
Branch: `build-adopt` (Basis `d4e8f39a`, Merge von `build-screen`; `origin/main` steht auf `a964af29`)
Rolle: coder (kein Build, kein `cargo check`/`cargo test`, kein Emulator-/Messlauf)

## Ausgangslage

- Der Build-Screen war auf `main` (`d4e8f39a`): `Page::Build`, `BuildUi`,
  `build_preflight_action`, `build_start_action`, `build_cancel_action`,
  `apply_build_exit`, Builder `build` in `screens.rs` (Keys `build-status` usw.).
- Der Dienst `launcher/src/services/build.rs` war fertig (`check_build_artifact`,
  `adopt`, `adopt_at`, `BuildResult`), schreibt aber selbst nichts.
- `StateDoc` in `launcher/src/services/state.rs` hat `engine_version`,
  `engine_file_hashes` und `official_build`; `read_state` / `write_state_atomic`
  sind vorhanden.
- `apply_build_exit` setzte bei Erfolg bisher nur `Build beendet (...)` und
  uebernahm das Artefakt nicht.

## Aenderungen

- `launcher/src/app.rs`
  - `BuildUi` um `adopted: Option<BuildResult>` ergaenzt (Z. 2553), in
    `with_install_dir` mit `None` initialisiert (Z. 2586), in
    `build_preflight_action` zurueckgesetzt (Z. 2772).
  - Neue Helfer `build_backup_path` (Z. 2610), `install_artifact_binary`
    (Z. 2619, altes Binary optional nach `<binary>.official.bak`, tmp im
    gleichen Ordner + rename), `persist_adopted_state` (Z. 2661, liest
    `install_dir/comi-hd-state.json` bzw. `StateDoc::fresh()` mit
    `hd_version="none"`, setzt `official_build=false`, `engine_version` aus
    `BuildResult`, `engine_file_hashes[dateiname] = artifact_sha256`, erhaelt
    uebrige Felder, schreibt atomar).
  - Neuer oeffentlicher Einstieg `adopt_build_artifact` (Z. 2687): Quelle aus
    `ui.preflight`, `check_build_artifact(&source)`, dann `adopt(&source,
    &artifact)`; erst bei `Ok` Engine-Binary aus `install_dir`
    (`engine_binary_path`, Windows `scummvm.exe`) ersetzen und State
    schreiben. Bei State-Schreibfehler Rollback ueber Backup bzw. Entfernen des
    neuen Binarys. Fehler werden als `String` zurueckgegeben, keine Panik.
  - `apply_build_exit` (Z. 2711) ist nun `pub` und ruft bei `exit.success`
    `adopt_build_artifact`; Erfolg setzt `BuildUi::adopted`, Status mit Version,
    Commit und `official_build=false`, Stage `Success`; Fehler landen in
    `ui.error`/`ui.status` mit Stage `Error`. State und Engine-Binary bleiben
    bei Pruef-/Adopt-Fehlern unberuehrt.
- `launcher/src/screens.rs`
  - Build-Screen zeigt bei gesetztem `ui.adopted` eine eigene Zeile
    `build-adopted` mit Version, Commit und `official_build=false` (Z. 1717-1728);
    `build-status` bleibt unveraendert erhalten.
- `launcher/tests/build_adopt.rs` (neu)
  - Fall 1 `successful_build_adopts_artifact_into_install_and_state`:
    Fixture-Repo mit `build/build-all.sh` und eingebettetem x86_64-ELF
    (`--version` -> `ScummVM 2.9.0 (fixture)`), echter Buildlauf ueber
    `start_build`/`wait`; danach `apply_build_exit`: `official_build=false`,
    `engine_version` aus `BuildResult`, `engine_file_hashes["scummvm"]` =
    Artefakt-SHA, Engine-Binary bytegleich zum Artefakt, Backup vorhanden,
    uebrige State-Felder erhalten, `build-adopted`/`build-status` im UI-Baum mit
    Version/Commit/`official_build=false`.
  - Fall 2 `missing_or_invalid_artifact_leaves_install_untouched_and_reports_error`:
    fehlendes Artefakt und ungueltiges Nicht-Binary; jeweils Fehlertext in
    `BuildUi::error`, Stage `Error`, StateDoc und Engine-Binary bytegleich,
    kein Backup, kein `adopted`.
  - Fall 3 `adopt_error_without_commit_sha_leaves_install_untouched`:
    Nicht-Git-Fixture mit gueltigem ELF-Artefakt, aber leerer `commit_sha`;
    `adopt` schlaegt fehl, State und Binary unveraendert, Fehlertext gesetzt.
  - Tests brauchen weder Netz noch GUI (nur `git`, `bash`, Fixture-ELF).

## Vom Builder auszufuehren

```
./launcher/cargo.sh check
./launcher/cargo.sh test --test build_adopt
./launcher/cargo.sh test --test build_screen
./launcher/cargo.sh test --test i18n
```

Zusaetzlich sinnvoll (nicht in diesem Lauf ausgefuehrt):
`./launcher/cargo.sh test --test self_build` und `./launcher/cargo.sh test`
fuer die bestehenden Unit-/Layouttests.

## Offene Punkte

- Rueckumschaltung zwischen lokalem Build (`official_build=false`) und
  offiziellem Stand im Versionsbildschirm (`versions`) ist noch nicht
  verdrahtet; das Backup `<binary>.official.bak` ist nur abgelegt, nicht als
  Umschalter angebunden.
- Uebernahme bei Remote-Ref (`fetch_remote_source` liefert Commit-SHA nur aus
  der Remote-Aufloesung): Pfad ist ueber `adopt_build_artifact` vorbereitet,
  aber Remote-Build/Adopt ist in diesem Lauf nicht end-to-end getestet.
- Windows-Pfad (`scummvm.exe`, Backup `scummvm.exe.official.bak`, atomarer
  rename ueber bestehendes Ziel) ist ueber `engine_binary_path`/`cfg(windows)`
  vorbereitet, aber auf Linux nicht ausgefuehrt.
- Ein eigener Wiederherstellungs-Handler fuer das `.official.bak` sowie eine
  Anzeige/Verifikation der `engine_file_hashes` im Versions-/Home-Screen bleiben
  Folgearbeit.
