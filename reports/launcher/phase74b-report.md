# COMI Launcher Phase 7.4b: Remote-Ref als Source-Tarball (Dienst-Kern)

Stand 2026-12-17, Branch `launcher-74b` auf lokalem `main` (`b0a6cc2f`).
Auftrag Task 7.4 aus `docs/LAUNCHER_PLAN.md:417-420`, Anforderung `:73`.
Kein Scoring-Fortschritt, keine Aenderung ausserhalb `launcher/` und
`reports/launcher/`. Kein Push, kein Merge, kein Tag. Vom Coder wurden keine
Builds und keine Tests ausgefuehrt; die Pruefkommandos stehen unten fuer den
Builder.

## Umsetzung

- `launcher/src/services/build.rs`:
  - Konstanten `REMOTE_REPO` (`harrytyp/comiupscale`),
    `DEFAULT_API_BASE` (`:34`, GitHub-Commit-API) und `DEFAULT_ARCHIVE_BASE`
    (`:35`, `https://github.com/harrytyp/comiupscale/archive`),
    `MAX_TARBALL_BYTES` (`:36`, 512 MiB) sowie `RemoteRef` (`:56`).
  - Ref-Aufloesung `resolve_remote_ref_with` (`:291`) / `resolve_remote_ref`
    (`:356`): loest `main`, Tag oder Commit ueber
    `GET <api_base>/commits/<ref>` (GitHub-JSON, `sha`-Feld, 40 Hexzeichen,
    normalisiert auf Kleinbuchstaben) auf und bildet die Tarball-URL
    `<archive_base>/<sha>.tar.gz`. Leere Refs, Leerraum/Steuerzeichen,
    unbekannte Refs (HTTP 404/422), ungueltige Antworten und Netzfehler
    liefern klare `remote source: ...`-Fehler ohne Panik; Ref-Text wird nur
    prozentkodiert in der URL verwendet, nie in einer Shell.
  - `probe_tarball` (`:365`): begrenzter GET (Limit `MAX_TARBALL_BYTES`,
    Ablehnung laut Content-Length oder gezaehlt), berechnet Groesse und
    SHA-256 fuer die anschliessende `download_to`-Pruefung. Die eigentliche
    Datei entsteht ausschliesslich ueber die bestehende
    `services/download.rs::download_to` (Groessen- und Hashpruefung,
    `.part`, Retry); danach wird sie aus dem Arbeitsordner gelesen.
  - `find_extracted_root` (`:426`) erkennt entweder direkte Wurzel oder den
    einen GitHub-Top-Level-Ordner (`comiupscale-<sha>`);
    `validate_remote_source_paths` (`:451`) verlangt `build/build-all.sh`
    (Datei) und `scummvm/fork` (Ordner) und benennt fehlende Teile als
    `remote source: extracted tarball is missing ...`.
  - `fetch_remote_source_with` (`:475`) / `fetch_remote_source` (`:531`):
    entpackt ausschliesslich ueber `services/archive.rs::extract_tar_gz` mit
    `Limits::default()` (Pfad-, Symlink-, Doppel- und Groessenabwehr) in
    einen frischen Unterordner `tree-<pid>-<zaehler>` des uebergebenen
    Arbeitsordners, nie in die Installation. Ergebnis ist ein `BuildSource`
    mit `commit_sha` = aufgeloestem 40-Hex-SHA, gesetztem `ref_name`,
    `dirty=false`, leeren `warnings`. Kein neues `getenv`, kein `-D`, keine
    neue Abhaengigkeit, kein Shell-String mit Nutzertext.
  - `preflight_source_with_path` (`:627`) / `preflight_source` (`:632`):
    Toolchain-Vorflug fuer einen bereits aufgeloesten `BuildSource`, damit
    `preflight`, `start_build`, `check_build_artifact` und `adopt` fuer den
    Remote-Tarball mit festgehaltenem Commit-SHA unveraendert laufen; der
    bestehende lokale Pfad `check_source`/`preflight` bleibt unveraendert.
- `launcher/tests/self_build.rs`: fuenf neue Integrationstests mit lokalem
  HTTP-Fixture-Server (`start_fixture_server`), Tar.gz-Fixture-Bau
  (`tar_header`, `build_tar_gz`, `fixture_tarball`) und eingebettetem
  `FAKE_ELF`; Netzverkehr ausschliesslich gegen `127.0.0.1`:
  1. `remote_ref_resolution_handles_main_tag_and_commit` (`:550`): `main`,
     Tag `v1.2.3` und Commit-SHA loesen auf denselben 40-Hex-SHA auf,
     Archiv-URL enthaelt den SHA; unbekannter Ref -> `unknown ref ...`,
     leerer Ref -> `must not be empty`.
  2. `remote_ref_resolution_reports_unreachable_server` (`:613`):
     geschlossener lokaler Port -> klarer `cannot resolve ref`-Fehler.
  3. `remote_source_downloads_extracts_builds_and_adopts_tarball` (`:630`,
     Linux x86_64): Fixture-Tarball mit `comiupscale-<sha>/build/build-all.sh`,
     `build/fake-scummvm` und `scummvm/fork/.keep`; Download ueber
     `download_to` (Probe + Download-Anfrage), Entpacken in Arbeitsordner,
     `commit_sha` 40 Hexzeichen, `ref_name=main`, `dirty=false`,
     `preflight_source`, `start_build`, `check_build_artifact` (ELF, Version
     `2.9.0`) und `adopt` (`official_build=false`, Commit/Ref gesetzt);
     Installations-Engine und State bleiben bytegleich.
  4. `remote_source_reports_missing_script_missing_fork_and_bad_archive`
     (`:737`): Tarball ohne `build/build-all.sh`, ohne `scummvm/fork` und
     Nicht-gzip-Archiv ergeben benannte `remote source:`-Fehler.
  5. `local_folder_source_check_remains_git_based` (`:830`, unix): Quelle (a)
     lokaler Ordner liefert weiterhin Commit/Ref/Dirty-Status per `git -C`
     ohne Warnungen.

## Tests (Erfolgskriterium)

Der Builder fuehrt aus:

1. `./launcher/cargo.sh test --test self_build` bzw.
   `cargo test --manifest-path launcher/Cargo.toml --test self_build`
   (erwartet Exit 0: 6 bestehende + 5 neue Faelle = 11 gruen, 0
   fehlgeschlagen; Fall 3 nur Linux x86_64, Faelle 5+6 bestehende und
   `local_folder...` unix).
2. `cargo test --manifest-path launcher/Cargo.toml` (erwartet volle Suite
   249 + 5 neue = 254 gruen, 0 fehlgeschlagen).
3. Falls vorhanden `./launcher/cargo.sh check`.

## Was der Builder pruefen muss

1. `self_build`-Suite wie oben; insbesondere steht im Ergebnis von Fall 3
   ein 40-stelliger Hex-Commit-SHA.
2. Keine Aenderung an `screens.rs`, `app.rs`, `state.rs`, `services/mod.rs`,
   `services/platform_caps.rs`, `services/music.rs`, `services/download.rs`,
   `services/archive.rs`, `Cargo.toml`, `Cargo.lock`, `scummvm/`, `build/`,
   `tools/`, Assets; keine neuen `getenv`/`-D`-Aufrufe.
3. Die Fixture-Server-Tests brauchen `127.0.0.1`-Loopback, `bash`, `cp`,
   `chmod` und Schreibrechte unter `std::env::temp_dir()`; kein externes
   Netz, kein Emulator/GUI.

## Offene Punkte

- GitHub liefert fuer `archive/<sha>.tar.gz` keinen veroeffentlichten
  Digest; `probe_tarball` holt deshalb einmal begrenzt Groesse und SHA-256
  (GET, verworfen) und `download_to` laedt anschliessend erneut mit
  Groessen-/Hashpruefung. Das ist ein zusaetzlicher Abruf; spaeter koennte
  ein optionaler erwarteter Hash/Groesse aus Release-Metadaten den Probe-GET
  ersetzen.
- `extract_tar_gz` erwartet den Tarball als Byte-Slice; bei grossen Quellen
  ist der Tarball bis `MAX_TARBALL_BYTES` (512 MiB) im Speicher. Limit ggf.
  an reale Repo-Groesse anpassen (nicht gemessen).
- Die UI-Anbindung (`screens/build.rs` / Quellenauswahl Remote-Ref) war
  nicht Teil dieses Auftrags und bleibt offen; der Dienst ist ueber
  `fetch_remote_source` / `resolve_remote_ref` nutzbar.
- Echter GitHub-Abruf (API/Redirect/Rate-Limit) wurde mangels Netz-/Build-
  Lauf nicht gemessen; Tests decken nur den lokalen Fixture-Server ab.

## Builder-Pruefung (2026-12-17, Build-Slot `comi-build`)

Alle Pruefkommandos vollstaendig auf `d0702135` ausgefuehrt:

- `./launcher/cargo.sh test --test self_build`: Exit 0, 11 bestanden, 0
  fehlgeschlagen (Fall 3 lief auf Linux x86_64; 40-Hex-Commit-SHA
  `abcdef0123456789abcdef0123456789abcdef01`, `ref_name=main`,
  `dirty=false`, Engine `official-engine\n` und State `{"schema":1}\n`
  bytegleich nach `adopt`).
- `./launcher/cargo.sh test`: Exit 0, 259 bestanden, 0 fehlgeschlagen
  (82 Lib, 93 Bin, 5 `catalog_freshness`, 4 `engine_rollback`, 3
  `engine_versions`, 5 `music`, 6 `pipeline_components`, 11 `self_build`,
  4 `smoke`, 1 `snapshots`, 11 `update_apply`, 8 `update_check`, 6
  `update_rollback`, 8 `upscaler`, 4 `version_catalog`, 1 `versions_sicht`,
  7 `videos`; 0 in `update_helper` und Doc-Tests). Korrektur zur obigen
  Erwartung: Die fruehere Zaehlung 249 uebersah die 5 `music`-Tests; die
  Suite hatte vor diesem Commit tatsaechlich 254 Tests, mit den 5 neuen
  `self_build`-Faellen sind es 259.
- `./launcher/cargo.sh check`: Exit 0 (nur Warnungen, keine Fehler).
- `flock /opt/data/projects/comi-hd/autopilot/build.lock make -j1` in
  `/opt/data/local/comi-hd-repo/scummvm/fork/build-x11`: Exit 0. Der
  Slot-Worktree hat kein konfiguriertes `build-x11`; der Branch beruehrt
  kein C++.
- Testumgebung: `LICENSES/` im Sparse-Worktree per
  `git sparse-checkout add LICENSES` materialisiert; Headless-Tests liefen
  mit Puppeteer-SwiftShader
  (`VK_ICD_FILENAMES=/opt/data/home/.cache/puppeteer/chrome/linux-148.0.7778.97/chrome-linux64/vk_swiftshader_icd.json`,
  `LD_LIBRARY_PATH` auf dasselbe Verzeichnis), da der Host keinen
  Vulkan-Treiber hat. Keine Aenderung am Branch-Diff.
- Diff `b0a6cc2f..d0702135`: 3 Dateien, +867/-6, ausschliesslich
  `launcher/src/services/build.rs`, `launcher/tests/self_build.rs` und
  `reports/launcher/phase74b-report.md`; keine Aenderung an
  `screens.rs`, `app.rs`, `state.rs`, `services/mod.rs`,
  `services/platform_caps.rs`, `services/music.rs`,
  `services/download.rs`, `services/archive.rs`, `Cargo.toml`,
  `Cargo.lock`, kein neues `getenv`/`-D`.

Ergebnis: freigegeben; keine Korrektur am Code notwendig.
