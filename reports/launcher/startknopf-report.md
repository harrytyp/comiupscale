# COMI Launcher: Startknopf an die Engine-Dienstschicht verdrahtet

Stand 2026-12-17, Branch `launcher-startknopf` auf `origin/main` (`e52fcfc9`).
Rolle coder: Quelltext und Doku geaendert/committet, keine Builds, keine Tests,
keine Emulator- oder Headless-Laeufe.

## Aenderungen

- `launcher/src/app.rs`
  - `EngineLaunch` (`:179`) / `EngineUi::start` (`:391`): haelt die
    `EngineSession` plus `attempted`-Flag in einem geteilten
    `Arc<Mutex<...>>` (wie `RunHandle` beim Upscaler). Ein zweiter Aufruf pollt
    die vorhandene Session ueber `EngineSession::status` (`services/engine.rs:367`)
    und liefert einen sichtbaren Fehler statt eines zweiten Prozesses; nach
    einem Versuch wird kein weiterer Start gespawnt.
  - `EngineUi::start` (`:391`) prueft vor dem Start `game_dir` auf Vorhandensein
    (`Spielordner fehlt.` bzw. `Spielordner fehlt: <pfad>`), prueft eine
    fremde laufende Engine ueber `read_engine_status`
    (`services/engine.rs:279`) auf `<state>.pid` und ruft dann
    `start_engine` (`services/engine.rs:307`) mit `EngineRequest` auf:
    Engine-Binary `<engine_dir>/scummvm(.exe)`, Spielordner, optionale
    `<engine_dir>/scummvm.ini`, Log `<state>.log` neben der State-Datei,
    Status `<state>.pid`, Lock `state_lock_path(&state_path)`. Fehler landen
    in `EngineUi::error`.
  - `engine_game_dir` (`:232`) leitet den Spielordner in `EngineUi::production`
    aus `StateDoc.hd_path` (Elternordner bei `.../hd`) bzw. aus
    `scummvm.ini` `[comi] path` ab; `EngineUi` traegt dafuer das neue Feld
    `game_dir: Option<PathBuf>` (`:217`). In `EngineUi::demo` ist es `None`.
  - `play_action` (`:869`) ist der Screen-Handler: Erfolg setzt
    `Stage::Running`, Fehler `Stage::Error` (Meldung in `engine.error`).
- `launcher/src/screens.rs`
  - `play-button` (`:861-875`) nutzt jetzt `.on_press(crate::app::play_action)`
    (`:874`); der leere Handler ist weg, der Key `play-button` bleibt.
  - `home` (`:855`) nimmt `state` entgegen und zeigt bei gesetztem
    `state.engine.error` eine Statuszeile mit Key `home-status-message`
    (`:906`) in der Statuskarte. `report_button` (`:953`) blieb unveraendert.
- `launcher/tests/play_button.rs` (neu, 3 Tests):
  1. `play_action_starts_one_session_and_second_click_is_blocked` (`:132`):
     Fake-Engine-Skript als `scummvm` im Fixture-Ordner; erster Klick startet
     genau 1 Session/Prozess (`starts.log` = 1 Zeile), zweiter Klick erzeugt
     0 weitere Prozesse und 1 sichtbaren Fehlertext (`läuft bereits` /
     `bereits gestartet`).
  2. `missing_game_dir_reports_status_without_starting` (`:166`): fehlender
     bzw. nicht existierender Spielpfad erzeugt `Stage::Error`, die
     Statusmeldung `Spielordner fehlt`, 0 Prozesse und den UI-Knoten
     `home-status-message` im Home-Elementbaum.
  3. `running_status_file_blocks_second_engine` (`:191`): vorhandene lebende
     Statusdatei fuehrt ueber `read_engine_status` zu `läuft bereits` und
     0 Starts.
  Der Test bindet `app.rs`, `screens.rs` und `theme.rs` per `#[path]` ein und
  nutzt `comi_hd_launcher::services`/`platform` aus der oeffentlichen
  Library-API; `lib.rs`, `main.rs` und `services/` bleiben unberuehrt.

## Umfang

Geaenderte/neue Dateien im Commit: `launcher/src/app.rs`,
`launcher/src/screens.rs`, `launcher/tests/play_button.rs`,
`reports/launcher/startknopf-report.md`. Keine Aenderungen an `scummvm/`,
`third_party/`, `psp/`, `hd/`, `config/object_map.json`, `scripts/`,
`setup_wizard/`, `launcher/src/services/`, `launcher/assets/`, `opencode.json`,
`run/`, `release/`; kein neues `getenv`, kein neues `-D`, kein Push/Merge/Tag.

## Was der Builder ausfuehren soll

Nicht vom Coder gelaufen; bitte im Builder-Auftrag pruefen:

1. `./launcher/cargo.sh check` (erwartet Exit 0; `EngineUi`/`play_action` ohne
   neue Fehler).
2. `./launcher/cargo.sh test --test play_button` (erwartet 3 passed, 0 failed;
   insb. 1 Start / 1 Prozess, 0 Zweitstart, 1 Fehlerzeile im Fehlerfall).
3. `./launcher/cargo.sh test` (erwartet alle bisherigen Unit-/Integrationstests
   plus die 3 neuen gruen).
4. `./launcher/cargo.sh run -- --selftest` und
   `./launcher/cargo.sh run -- --dump-tree --page home` (Key `play-button`
   weiterhin im Baum).
5. Optional Sichtpruefung Home-Fehlerzustand: `--headless --page home --state
   error --size 1280x800 --out <png>` bzw. Snapshot; Layout mit zusaetzlicher
   `home-status-message`-Zeile nur bei gesetztem `engine.error` pruefen.
