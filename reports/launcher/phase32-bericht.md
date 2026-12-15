# COMI Launcher Phase 3.2: Express-Installationsfluss

Stand 2026-12-15, auf `origin/main` (`f0e397c1`), Branch `launcher-install`.
Task 3.2 aus `docs/LAUNCHER_PLAN.md:314-317`.

## Dateien

- `launcher/src/services/install.rs` (neu):
  - `InstallRequest` (`:51-63`) nimmt Spielordner, HD-Ziel, Engine-Ordner, Cache,
    State-Pfad, `scummvm.ini`, Plattform, `release.json`- und
    `hd_packages.json`-Inhalt sowie `DownloadOptions`; `install_express_with`
    (`:515`) injiziert den Downloader (`Fetch`, `:77`), `install_express`
    (`:505`) nutzt `download::download_to`.
  - `Phase` (`:24-47`) und Fortschritts-Callback `(Phase, u64, u64)` werden an
    jeder Station aufgerufen: Spielpruefung, Engine, HD-Basis, HD-Patches,
    Packcheck, State, INI, fertig.
  - Ablauf (`install_express_with`, `:515-755`): `game::validate_game_dir`
    (`:521`), `Lock::acquire` (`:524`), `manifest::parse_release` und
    `parse_hd_packages` (`:527-528`), Engine-Auswahl je Plattform (`:201`) und
    `components::ensure_feature` mit `Feature::BaseEngine` (`:543`), Engine-
    Archiv per `archive::extract_tar_gz`/`extract_zip` nach `engine_dir`
    (`:382`), HD-Paketauswahl ohne Pipeline/ffmpeg (`:215-251`), Paket-Cache
    mit SHA-256-Pruefung (`:145`), Basis-Archiv per `archive::extract_zip`
    (`:356`), Patch-Kette per `patch::apply_chain` (`:668`), `hd.json` per
    `packcheck::write_hd_json` (`:694`) und `check_pack` (`:701`),
    `state::write_state_atomic` (`:725`) und atomares INI-Schreiben (`:422`,
    `:739`).
  - Neues HD-Ziel wird in `.comi-hd-stage-*` gebaut und erst nach erfolgreichem
    Packcheck umbenannt (`:589`, `:703-713`); `StageDir` raeumt bei Fehlern auf
    (`:79-90`). Alle Downloads und SHA-256-Pruefungen laufen vor der ersten
    Aenderung am Ziel (`:596-638`), damit ein Hashfehler Ziel, State und INI
    unberuehrt laesst.
  - `render_scummvm_ini` (`:448-501`) schreibt `[comi]` mit `hd_enabled=true`,
    `hd_path=<Ziel>`, `hq_music=true`, entfernt nur diese drei verwalteten
    Schluessel in `[comi]` und erhaelt alle anderen Sektionen/Schluessel.
- `launcher/src/services/mod.rs:5`: `pub mod install;` (eine Zeile).

## Tests

Neu in `install.rs` (`mod tests`, `:758`), 11 Tests:
1. `fresh_express_install_writes_pack_state_and_ini_and_only_fetches_express`
   (`:1089`): frischer Lauf gegen lokalen HTTP-Server mit Fixture-Engine
   (tar.gz), HD-Basis und Patch; genau 3 Requests (Engine, Basis, Patch), keine
   Pipeline-/ffmpeg-Requests, `hd.json` (Version 1.0.1, Scale 4, 2 Raeume,
   2 Objekte), `.patches`, State (`hd_version`, `engine_version`, `components`,
   `patches`), INI mit `[comi]` und den drei Schluesseln, Engine entpackt.
2. `second_run_downloads_nothing_applies_zero_patches_and_preserves_ini`
   (`:1165`): 0 HTTP-Requests, 0 Downloads, `apply_chain` 0 angewendet/1
   uebersprungen, State/`.patches`/`hd.json`/INI bytegleich, bestehende
   Sektionen `[scummvm]`/`[other]` erhalten, Engine-Binary nicht neu entpackt.
3. `wrong_patch_sha_aborts_cleanly_without_target_or_state` (`:1217`): falscher
   Patch-Hash, klare SHA-256-Meldung, kein Ziel, kein State, keine INI, kein
   Stage-Ordner, kein Lock.
4. `wrong_patch_sha_on_existing_target_keeps_old_files_state_and_ini` (`:1243`):
   falscher Patch-Hash bei vorhandenem Ziel laesst alte Dateien, State und INI
   unveraendert.
5. `wrong_base_sha_aborts_before_downloading_patch_or_touching_target` (`:1276`):
   falscher Basis-Hash bricht vor Patch-Download und vor Zielanlage ab.
6. `wrong_engine_sha_aborts_before_target_state_or_ini` (`:1293`): falscher
   Engine-Hash bricht vor Ziel/State/INI ab.
7. `missing_game_files_are_named_and_nothing_is_fetched` (`:1307`): fehlende
   `RESOURCE` wird einzeln ueber `game::validate_game_dir` gemeldet, 0 Fetch-
   Aufrufe.
8. `render_scummvm_ini_updates_comi_keys_and_preserves_other_sections` (`:1330`).
9. `render_scummvm_ini_creates_section_for_empty_and_no_trailing_newline` (`:1350`).
10. `express_selection_skips_pipeline_and_ffmpeg_and_derives_version` (`:1363`):
    Pipeline-/ffmpeg-Pakete werden nicht ausgewaehlt, HD-Version wird aus der
    Paket-ID abgeleitet.
11. `corrupt_cached_patch_is_reloaded_and_verified` (`:1377`): korrupter Cache-
    Eintrag wird neu geladen und gegen SHA-256 geprueft.

Zahlen vorher/nachher:
- `#[test]` gesamt (Repo, `launcher/src` + `launcher/tests`): 51 -> 62
  (`grep -rn '#\\[test\\]' launcher/src launcher/tests`).
- Tests im Binary (`launcher/cargo.sh test --bin comi-hd-launcher`): 49 -> 60.

## Laeufe

1. `./launcher/cargo.sh check`: exit 0 (nur bestehende Warnungen, u. a.
   `download.rs:83` deprecated rustls-Provider und Dead-Code-Hinweise).
2. `./launcher/cargo.sh test --bin comi-hd-launcher`: exit 0, 60 bestanden,
   0 fehlgeschlagen.
3. `./launcher/cargo.sh run -- --selftest`: exit 0,
   `selftest ok: page=home elements=34`.
4. `./launcher/cargo.sh run -- --headless --page setup --state success --out
   /tmp/comi-hd-install-check.png`: exit 0, PNG geschrieben.
5. `./launcher/cargo.sh test --test smoke`: exit 0, 1 bestanden.
6. `./launcher/cargo.sh test --test snapshots`: exit 0, 1 bestanden
   (`snapshots_match_with_pixel_tolerance`).

## Score

Keine Score-Zahl veraendert (Launcher zaehlt nicht im Score; COMI bleibt
14 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien). Bewegliche Zahl:
Testzahl 51 -> 62, Exit-Codes 0.

## Offene Punkte

- UI-Anbindung des Flusses (Phase/Fortschritt im Setup-Screen) steht aus;
  `screens.rs`/`app.rs` wurden auftragsgemaecht nicht angefasst.
- Task 3.3 (Engine-Start, `scummvm.ini` lesen/schreiben in `services/engine.rs`),
  3.4 (Logs/Bug-Report), 3.5/3.6 (Versionskataloge) und 3.7 folgen.
- Engine-Archivformat wird ueber `.zip` vs. sonst tar.gz erkannt; echte
  Release-Pakete mit abweichendem Layout sind in 3.6 zu pruefen.

Naechster Schritt: Task 3.3 (Engine-Start und Prozessueberwachung) auf Basis der
geschriebenen `comi-hd-state.json` und `scummvm.ini` umsetzen.
