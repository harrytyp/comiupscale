# Quellcode-Build-Screen im Launcher (Vorarbeit Punkt 8)

Datum: 2026-12-17
Branch: `build-screen` (Basis `origin/main` / `f03a1ec7`)
Rolle: coder (kein Build, kein `cargo check`, kein Emulator-/Messlauf)

## Ausgangslage

- `Page` kannte zehn Seiten; `--page build` endete in `unknown page ...`.
- Der Dienst `launcher/src/services/build.rs` war fertig: `preflight`, `resolve_remote_ref`,
  `fetch_remote_source`, `preflight_source`, `start_build`, `BuildSession::cancel`,
  `read_log`, `read_progress` und `adopt`.
- `i18n` enthielt weder `page.build` noch `nav.build`.
- `screens.rs` hatte keinen Builder fuer eine Build-Seite.
- `platform_caps` sperrt `self_build` auf Android und erlaubt es auf Desktop.

## Aenderungen

- `launcher/src/app.rs`
  - `Page::Build` in Enum, `ALL` (11 Eintraege), `parse("build")`, `id`,
    `title_key`/`nav_key`/`nav_translation_key` und
    `available_on` (`Self::Build => caps.self_build`) ergaenzt; Fehlermeldung
    in `parse` nennt `build`.
  - `BuildHandle` (Arc/Mutex um `BuildSession`) mit `start`, `cancel`, `poll`,
    `is_active` und manuellen `Debug`/`PartialEq`-Implementierungen.
  - `BuildUi` mit lokaler Ordner-Eingabe, Remote-Ref, Vorflug, Status, Fehler,
    Fortschritt, Log, Session sowie `install_dir`, `work_dir`, `log_path`,
    `lock_path`. Arbeits-, Log- und Lock-Pfad werden unter `install_dir`
    abgeleitet (`self-build/work`, `self-build.log`, `self-build.lock`), nicht
    aus dem System-Temp-Pfad.
  - Freie Handler `build_preflight_action` (lokal ueber `preflight`, remote ueber
    `resolve_remote_ref` + `fetch_remote_source` + `preflight_source`),
    `build_start_action` (`BuildRequest` + `start_build`),
    `build_cancel_action` (`BuildSession::cancel`); Fehler landen in
    `BuildUi::error`/`BuildUi::status` statt zu paniken.
  - `State` um `build` erweitert, in `production` und `demo` initialisiert;
    `poll` liest laufenden Build ueber `poll`/`read_log`/`read_progress` mit.
  - `build` in der versteckten Navigation wie Logs/Versions/Engine gefuehrt,
    damit bestehende Seiten/Snapshots unveraendert bleiben.
- `launcher/src/i18n.rs`
  - `page.build` und `nav.build` in `KEYS`, EN (`Build`) und DE
    (`Quellcode-Build`) aufgenommen.
- `launcher/src/screens.rs`
  - `BUILD`-`ScreenSpec`, Zuordnung in `spec`/`screen_for` und
    Android-Hinweis in `unavailable_screen`.
  - Eigener Builder `build(stage, compact, state)` mit den Keys
    `build-source-local`, `build-source-remote`, `build-preflight-button`,
    `build-start-button`, `build-cancel-button`, `build-status`; dargestellt
    werden Vorflug (Commit, Ref, dirty, Toolchain), Fortschritt und Log.
- `launcher/src/main.rs`
  - Seitenliste in der Usage-Zeile um `build` ergaenzt; Test-Navigationspruefung
    blendet die versteckte Build-Navigation wie die uebrigen Spezialseiten aus.
- `launcher/tests/build_screen.rs` (neu)
  - `parse("build")` -> `Page::Build`, `available_on(Android)` false;
  - Elementbaum enthaelt die sechs geforderten Build-Keys (kompakt und Desktop);
  - leere lokale Quelle setzt Fehlertext im State statt zu paniken;
  - Arbeits-/Log-/Lock-Pfad liegen unter `install_dir` und nicht im Temp-Pfad.

## Vom Builder auszufuehren

```
./launcher/cargo.sh check
./launcher/cargo.sh test --test build_screen
./launcher/cargo.sh test --test i18n
./launcher/cargo.sh test --test smoke
```

Zusaetzlich sinnvoll (nicht in diesem Lauf ausgefuehrt):
`./launcher/cargo.sh test` fuer die bestehenden Unit-/Layouttests und
`./launcher/cargo.sh test --test snapshots` zur Bestaetigung, dass die
versteckte Build-Navigation die vorhandenen Snapshots nicht veraendert.

## Offene Punkte

- Keine Uebernahme (`adopt`) nach erfolgreichem Build verdrahtet; der
  Build-Screen zeigt nur Log/Fortschritt, schreibt nichts in die Installation
  und prueft das Artefakt (`check_build_artifact`) noch nicht automatisch.
- Rueckschaltung zwischen lokalem Build (`official_build=false`) und
  offiziellem Stand im Versionsbildschirm ist in diesem Lauf nicht verdrahtet.
- Toolchain-Nachinstallation ueber `build/install-deps.sh` bzw. portable
  Windows-Komponente ist nicht verdrahtet; Vorflug zeigt nur vorhandene/fehlende
  Werkzeuge.
- Remote-Vorflug ruft den Netzwerkpfad synchron im Handler auf; eine
  asynchrone/abbrechbare Vorflug-Phase waere ein Folgelauf.
- Android bleibt gesperrt; kein Android-Build in diesem Lauf.
