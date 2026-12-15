# COMI Launcher Phase 3.3: Engine-Start und Prozessueberwachung

Stand 2026-12-15, auf `origin/main` (`b131cbb2`), Branch `launcher-engine`.
Task 3.3 aus `docs/LAUNCHER_PLAN.md:318-321`.

## Dateien

- `launcher/src/services/engine.rs` (neu):
  - INI lesen: `parse_comi_ini` (`:35`) liest `[comi]` tolerant gegen
    Gross-/Kleinschreibung und Kommentare, liefert `hd_enabled`, `hd_path`,
    `hq_music` und die uebrigen Schluessel in Reihenfolge; `read_scummvm_ini`
    (`:99`) liest die Datei (fehlend = `None`). Fehlerfaelle mit Zeilennummer:
    unterminierte/leere Sektion, Eintrag ausserhalb einer Sektion, Zeile ohne
    `=`, leerer Schluessel, ungueltiger Bool, doppelte `[comi]`-Sektion.
  - INI schreiben: `render_scummvm_ini_with` (`:107`) und
    `render_scummvm_ini` (`:171`) erhalten alle fremden Sektionen und
    Schluessel zeilenweise; nur `hd_enabled`, `hd_path`, `hq_music` in `[comi]`
    werden ersetzt/ergaenzt. `write_scummvm_ini_atomic` (`:175`) schreibt per
    tmp+sync+rename, `write_scummvm_ini` (`:199`) liest/merged/schreibt.
  - Argumente: `EngineRequest` (`:210`) und `engine_args` (`:224`) bauen
    `--config=<ini>` (optional), `--path=<spielordner>`, Extra-Argumente und
    abschliessend `comi`.
  - Prozess/Status: `start_engine` (`:307`) startet die Engine mit stdout/stderr
    in die Logdatei, schreibt `<pid>` atomar in die Statusdatei und haelt den
    Installations-Lock. `EngineStatus::label` (`:242`) meldet `running` /
    `stopped`; `read_engine_status` (`:279`) liest den Status auch ausserhalb
    der Session (tote PIDs = `stopped`). `EngineSession::status` (`:367`),
    `wait` (`:385`) und `finalize` (`:353`) reichen Exit-Code, Erfolg, Logpfad
    und Loginhalt zurueck und raeumen Statusdatei + Lock auf.
  - Update/Reparatur blockiert: `state_lock_path` (`:220`) bildet denselben
    Lock wie `install::install_express_with` (`install.rs:444`,
    `<state>.lock`). `start_engine` (`:308`) haelt ihn ueber `Lock::acquire`
    fuer die gesamte Laufzeit; ein zweiter Start bzw. ein Installationslauf
    scheitert mit `held by another instance`; nach Ende/Stop ist der Lock frei.
  - Stop/Prozessbaum: `EngineSession::stop` (`:398`) sendet SIGTERM an die
    eigene Prozessgruppe, wartet bis zu 2 s, sendet SIGKILL an die Gruppe und
    wartet auf das Kind; `Drop` (`:441`) raeumt bei Fallback auf. Mechanismus:
    `platform::configure_process_group` (`platform/mod.rs:5`) setzt auf Unix
    `process_group(0)` (PGID = Engine-PID), `platform::signal_tree`
    (`platform/mod.rs:20`) ruft `kill -TERM/-KILL -- -<pgid>` auf; Windows
    nutzt `CREATE_NEW_PROCESS_GROUP` + `taskkill /T /F` (`platform/mod.rs:32`).
    Fremde Prozesse ausserhalb der eigenen Gruppe bleiben unberuehrt.
- `launcher/src/platform/mod.rs` (neu): Prozessgruppe, Signalbaum,
  `process_alive` (`:50`, `/proc`-Status inkl. Zombie-Erkennung).
- `launcher/src/services/mod.rs:6`: `pub mod engine;` (eine Zeile).
- `launcher/src/main.rs:17`: `mod platform;`.
- `launcher/src/services/install.rs:421`: `render_scummvm_ini` delegiert an
  `engine::render_scummvm_ini`; `install.rs:649` nutzt `engine::write_scummvm_ini`;
  lokales `write_text_atomic` und die INI-Logik sind dorthin gezogen, Verhalten
  unveraendert.

## Tests

Neu in `engine.rs` (`mod tests`), 10 Tests:
1. `parse_comi_ini_reads_managed_keys_and_preserves_other_order` (`:497`):
   liest verwaltete Schluessel, Boolean-Varianten, Reihenfolge der uebrigen
   Schluessel; fehlende Sektion = `None`.
2. `parse_comi_ini_reports_malformed_input` (`:517`): sieben Parser-Fehlerfaelle
   mit Zeilennummer und klarer Meldung.
3. `render_and_write_scummvm_ini_keep_sections_bytewise` (`:535`): schreibt in
   Temp-Datei, fremde Sektionen/Kommentare/Leerzeilen bleiben erhalten,
   verwaltete Schluessel genau einmal, Ruecklesen stimmt; fehlende Datei = `None`.
4. `engine_args_put_config_path_and_game_id_in_order` (`:566`): Argumentreihenfolge.
5. `fake_engine_returns_args_log_and_exit_code` (`:590`): Fake-Skript (Temp,
   ausfuehrbar) erhaelt erwartete Argumente, Log enthaelt stdout+stderr,
   Exit-Code 7 / `success=false`, Statusdatei + Lock danach weg.
6. `running_engine_reports_running_and_blocks_update_lock` (`:617`): waehrend
   `sleep`-Skript `running` (Session und Statusdatei), zweiter Start und
   Update-Lock (`<state>.lock`) abgelehnt, nach `stop` Lock wieder frei.
7. `stop_ends_own_process_tree_and_leaves_foreign_process_alive` (`:647`):
   Shell-Kindprozess per PID nachweisbar beendet, fremder `sleep`-Prozess lebt
   weiter.
8. `stale_or_malformed_status_file_is_handled` (`:692`): fehlende/tote PID =
   `stopped`, lebende PID = `running`, kaputte Datei = Fehler.
9. `spawn_failure_releases_lock_without_status_file` (`:712`): fehlende Binary
   laesst keinen Lock/Status zurueck.
10. `write_flag_false_writes_managed_values_without_touching_others` (`:724`):
    Schreiben von `false`-Werten ohne stille Umdeutung.

Bestehende `render_scummvm_ini`-Tests in `install.rs` bleiben unveraendert
gruen.

Zahlen vorher/nachher:
- `#[test]` gesamt (Repo, `launcher/src` + `launcher/tests`): 62 -> 72
  (`grep -rn '#\[test\]' launcher/src launcher/tests`).
- Tests im Binary (`launcher/cargo.sh test --bin comi-hd-launcher`): 60 -> 70.
- Erfolgskriterium >= 70 gesamt / >= 68 Binary erfuellt.

## Laeufe

1. `./launcher/cargo.sh check`: exit 0 (nur bestehende Warnungen, u. a.
   `download.rs:83` deprecated rustls-Provider und Dead-Code-Hinweise, weil die
   Dienste noch nicht aus der UI aufgerufen werden).
2. `./launcher/cargo.sh test --bin comi-hd-launcher`: 70 passed, 0 failed.
3. `./launcher/cargo.sh run -- --selftest`: exit 0.
4. `./launcher/cargo.sh test --test smoke`: 1 passed.
5. `./launcher/cargo.sh test --test snapshots`: 1 passed.
6. `./launcher/cargo.sh run -- --headless --page setup --state success --out
   /tmp/comi-phase33-setup-success.png`: exit 0, PNG 1024556 Bytes mit
   Signatur `89 50 4e 47 0d 0a 1a 0a`.

## Offene Punkte

- UI-Anbindung fehlt absichtlich (wie bei 3.2 nicht Gegenstand dieses Laufs):
  `screens.rs`/`app.rs` rufen `engine::start_engine`, `EngineSession::status`,
  `stop` und `read_engine_status` noch nicht auf; der Start-Button ist noch
  nicht mit der Dienstschicht verdrahtet. Die UI-Luecke bleibt fuer einen
  Folgelauf offen.
- Der Status-Lock gehoert dem Launcher-Prozess; beendet sich der Launcher
  unsauber, greift die bestehende Stale-Erkennung in `lock.rs` erst nach
  toter PID/1 h. Ein laufender Engine-Prozess aus einem abgestuerzten Launcher
  wird ueber die Statusdatei noch nicht automatisch uebernommen oder beendet.
- `scummvm.ini` wird zeilenweise mit LF normalisiert (bestehendes Verhalten
  von `render_scummvm_ini`); CRLF-Dateien werden nicht byteweise auf
  Zeilenenden erhalten.

Naechster Schritt: Task 3.4 (Logs und Bug-Report) aus `docs/LAUNCHER_PLAN.md`
oder UI-Anbindung des Engine-Starts an den Start-Button.
