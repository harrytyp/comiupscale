# Express-Installation aus dem Setup-Screen

Stand: 17.12.2026. Rolle: Coder. Kein Build, kein `cargo check`/`cargo test`/`cargo run`, keine Emulation und keine Messung in dieser Rolle; Build und Testlauf fuehrt der Builder aus.

## Aenderungen

- `launcher/src/app.rs`:
  - `SetupUi` um `install_dir`, `express_result: Option<Result<InstallReport, String>>`,
    `express_running`, `express_progress` und geteiltes `Arc<Mutex<ExpressShared>>`
    erweitert; `Debug`/`PartialEq`/`with_install_dir`/`demo(stage)` mitgezogen.
  - `demo(Stage::Success)` setzt ein `InstallReport`-Ergebnis, damit `is_active()` die
    Setup-Karte im Erfolgs-Demozustand zeigt; `demo(Stage::Empty)` bleibt ausgeblendet.
  - `build_express_request` liest `release.json`/`hd_packages.json` aus `install_dir`
    (Binary-Ordner), baut `hd/`, `engine/`, `cache/`, `comi-hd-state.json` und
    `scummvm.ini` relativ dazu; `(platform)` kommt aus `updater::Platform::host().id()`
    (Pipeline-Pfad) nach `platform_caps::Platform::host().capabilities()`; fehlende
    Dateien liefern einen klaren Fehlertext, bevor ein Thread startet.
  - `start_express` startet `install::install_express` in `std::thread::spawn` mit
    Fortschritts-Closure in den geteilten Zustand; kein UI-Blockieren.
  - `persist_express_state` schreibt nach Erfolg `hd_version`, `engine_version` und
    `hd_path` aus dem `InstallReport` in den State (bestehende Felder bleiben erhalten).
  - Neue Aktionen `setup_express_action`, `setup_express_poll`, `setup_express_wait`;
    `app::poll` pollt den Express-Zustand und setzt bei Seite Setup `Stage::Success`/`Error`.
- `launcher/src/screens.rs`:
  - `setup_card` ergaenzt `setup-express-button` (Label „Express installieren“) in
    `setup-actions` (kompakt und Desktop) und `setup-express-status` mit Lauf-, Erfolgs-
    und Fehlertext; `disabled` beruecksichtigt `express_running`.
  - `setup()` legt die Extras-Karten in einen scrollbaren Container
    `setup-extras-scroll`, damit der Erfolgszustand auch kompakt ohne Ueberlauf bleibt;
    `setup-card`, `setup-summary`, `setup-help` und Steam-/GOG-Links bleiben unveraendert.
- `launcher/tests/express_setup.rs` (neu):
  - `express_action_installs_fixture_and_writes_report_and_state`: Fixture aus den
    `install.rs`-Tests (lokaler HTTP-Server, keine Netzabhaengigkeit), Aktion startet im
    Hintergrund, `setup_express_wait`, Report und State-Felder (`hd_version`,
    `engine_version`, `hd_path`), Engine-/HD-Dateien und UI-Keys `setup-express-button`,
    `setup-express-status`.
  - `missing_release_json_reports_error_and_leaves_state_and_engine_untouched`:
    fehlende `release.json` ergibt Fehlertext mit `release.json`, kein Start, State-Doc,
    State-Datei und Engine-Ordner bytegleich, keine `hd/`-/`cache/`-Ordner, Button und
    Statuszeile zeigen den Fehler.

## Gezeichnete Keys

- `setup-express-button` (Label „Express installieren“)
- `setup-express-status` (Status/Lauf/Fortschritt/Fehler)
- `setup-extras-scroll` (Scroll-Container um die Setup-/BYOD-Karten)

## Vom Builder auszufuehren

```
./launcher/cargo.sh check
./launcher/cargo.sh test --test express_setup
./launcher/cargo.sh test
./launcher/cargo.sh run -- --dump-tree --page setup --state success --size 1280x800
```

Erwartung: `check` rc=0; `express_setup` rc=0 mit 2 Faellen; Gesamttest rc=0 mit
mindestens 262 bestandenen Tests; Elementbaum enthaelt `setup-express-button` und
`setup-express-status`.

## Offene Punkte

- Echter Downloadlauf gegen GitHub-Release-Assets (release.json/hd_packages.json) und
  echte Fensterklicks sind nicht in diesem Coder-Lauf geprueft; Fixture nutzt lokalen
  HTTP-Server.
- `platform_caps::Platform` kennt nur Desktop/Android; als Asset-Schluessel fuer
  `release.json` wird deshalb wie im bestehenden Pipeline-Pfad `updater::Platform::host().id()`
  verwendet (`linux-x64`/`windows-x64`/`macos-arm64`).
- `install_express` entpackt die Engine in `engine_dir` und ersetzt dieses Verzeichnis;
  deshalb liegt `engine_dir` beim Aufruf in `install_dir/engine`, nicht direkt im
  Binary-Ordner (sonst wuerden Launcher/Release-Dateien beim ersten Lauf entfernt).
  Die bestehende Engine-Startseite (`EngineUi::production`) erwartet die Engine aktuell
  direkt in `install_dir`; das Angleichen dieses Pfads ist nicht Teil dieses Auftrags.
- Score-Zahlen wurden nicht gemessen oder behauptet; `reports/launcher/summary.md` und
  `docs/` bleiben unveraendert.

## Builder-Pruefung (18.12.2026, Rolle build)

Ausgangsdiff `d0909b5c..c4461ed9` geprueft: genau 4 Dateien (`app.rs`, `screens.rs`,
`tests/express_setup.rs`, dieser Report), +813/-6; nichts in `scummvm/`,
`third_party/`, `psp/`, `src/`, keine Assets, keine neue Abhaengigkeit.

Befehle ohne vorher exportierte Vulkan-Variablen
(`env -u VK_ICD_FILENAMES -u LD_LIBRARY_PATH`):

- `./launcher/cargo.sh check`: rc=0 (nur bestehende Warnungen).
- `./launcher/cargo.sh test --test express_setup`: rc=0; 2 Express-Faelle bestanden
  (`express_action_installs_fixture_and_writes_report_and_state`,
  `missing_release_json_reports_error_and_leaves_state_and_engine_untouched`), dazu
  5 Theme-Tests; `test result: ok. 7 passed; 0 failed`.
- `./launcher/cargo.sh test`: nach der Korrektur rc=0; 446 bestandene Tests, 0
  fehlgeschlagen (inkl. 110 Bin-Tests, 98 Lib-Tests, Snapshot 0,0000 % Pixelabweichung).
- `./launcher/cargo.sh run -- --dump-tree --page setup --state success --size 1280x800`:
  rc=0; Elementbaum (79 Elemente) enthaelt `setup-express-button` und
  `setup-express-status`.

Korrektur: Der erste Gesamtlauf schlug mit
`tests::every_screen_state_and_size_fits_without_overlap` fehl:
`settings running 1280x800: app/screen-body outside window rect=[24.0, 138.20313, 1232.0, 678.0156]`
(`src/main.rs:512`). Derselbe Fehler tritt auf Basis `d0909b5c` reproduzierbar auf
(vorab geprueft), ist also nicht durch `express-setup` eingefuehrt. Die Settings-Seite
wurde deshalb minimal layoutkorrigiert: eigene Log-Hoehe nur fuer Settings (kompakt
70 statt 120, Desktop 100 statt 130) und schmalere Sprachbuttons im Kompaktmodus
(120 statt 200), ohne Assertions oder Skip-Liste zu aendern; alle Snapshot-Bilder
bleiben bei 0,0000 % Abweichung.

Offene Punkte aus dem Coder-Report bestaetigt und nicht abgeschwaecht: echter
Downloadlauf gegen GitHub-Release-Assets bleibt ungetestet (Fixture deckt nur lokalen
HTTP-Server ab); `engine_dir` liegt als `install_dir/engine` weiterhin neben dem
Binary-Ordner, waehrend `EngineUi::production` die Engine direkt in `install_dir`
erwartet (Pfad-Angleich war nicht Teil des Auftrags).
