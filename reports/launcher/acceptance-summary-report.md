# COMI Abnahmebericht nachgezogen: Kopplungen, State-Felder und Score-Stand

Stand 2026-12-17, Branch `acceptance-summary` auf `origin/main` `ab1172d7`.
Rolle coder: nur Dokumentation geaendert/committet; kein Build, kein `cargo`,
keine Emulation, keine Messung.

## Nachgezogene Aenderungen in `reports/launcher/summary.md`

| Commit | Kriterium | Beleg (am Baum `ab1172d7` nachgezaehlt) | Geaenderte Zeile in `summary.md` |
|---|---|---|---|
| `ab1172d7` (Basisstand) | Score-Stand 15:58Z, 12 offene Issues, 982 HD-Objekte, 0 Luecken | Kopf/Score-Zeile; Score 17.12. 15:58Z (12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien) aus Briefing/Ausgangslage | Zeilen 3-13 (Kopf auf `ab1172d7` nachgezogen, Score in Zeile 11) |
| `20e3b35b` (`811c38bf`) | Screen 1: Spielen-Knopf verdrahtet, kein E2E behauptet | `launcher/src/screens.rs:871` (`play-button`), `:884` (`on_press(crate::app::play_action)`), Handler `launcher/src/app.rs:869`, Test `launcher/tests/play_button.rs:132,166,191`, Bericht `reports/launcher/startknopf-report.md` | Zeile 35 (Screen 1, Status bleibt `offen`); zusaetzlich Zeile 60 (Spiel starten) |
| `ab1172d7` (`778e3ede`) | Screen 1: drei Status-Keys aus `HomeUi` | `launcher/src/screens.rs:923` (`home-status-hd`), `:924` (`home-status-engine`), `:925` (`home-status-launcher`), `HomeUi` `launcher/src/app.rs:1493-1545`, Test `launcher/tests/home_status.rs:95,112,128`, Bericht `reports/launcher/home-status-report.md` | Zeile 35 (Screen 1) |
| `3c67473f` (`55e28294`) | Screen 6b: `report-save-button` und `issue-open-button` verdrahtet; Log-Anzeige/Bindung bleibt offen | `launcher/src/screens.rs:993`/`:994` `report-save-button` an `app::report_save_action` `launcher/src/app.rs:980`; `launcher/src/screens.rs:997`/`:998` `issue-open-button` an `app::issue_open_action` `launcher/src/app.rs:1016`; Test `launcher/tests/report_buttons.rs:105,142,162`, Bericht `reports/launcher/report-knoepfe-report.md`; Log-Anzeige/Bindung offen `reports/launcher/phase34-report.md:36-55,107-121` | Zeile 41 (Screen 6b, Status bleibt `offen`); zusaetzlich Zeile 45 (Fehlerzustaende) und Abschnitt 1.5 Bug-Report (Zeile 106) |
| `e065fff9` (`3a913328`) | Screen 9: Update-Pruefung verdrahtet, Rollback/Notes-Link getrennt offen | `action-button` `launcher/src/screens.rs:2455-2460` an `app::update_check_action` `launcher/src/app.rs:1646`; Keys `update-status-line` `launcher/src/screens.rs:2420`, `update-notes-link` `:2427`; Test `launcher/tests/update_button.rs:212,242,285`, Bericht `reports/launcher/update-pruefung-report.md`; Rollback-Knopf weiter `primary_action`, Notes-Link nur Text-Key | Zeile 44 (Screen 9, Status bleibt `offen`); zusaetzlich Abschnitt 1.6 Update-Pruefung (Zeile 114) |
| `a5314533` (`3b300fb0`) | Statusmodell: sechs Felder vorhanden, Schema/Feldmodell `belegt`, E2E-Einschraenkung bleibt | `engine_channel`, `install_dir`, `game_dir`, `hd_base_version`, `package_cache`, `last_check` in `launcher/src/services/state.rs:21-26`; Test `launcher/tests/state_fields.rs:35,56,78,101`, Bericht `reports/launcher/state-felder-report.md` | Zeile 61 (Statusmodell von `offen` auf `belegt`); zusaetzlich Sammelpunkt Statusmodell/1.3 |

## Zeilenangaben: Abweichungen gegenueber Briefing

- `action-button`: Briefing `screens.rs:2446-2452`; am Baum `ab1172d7` steht der
  Aufruf `action_button_with` mit `update_check_action` auf
  `launcher/src/screens.rs:2455-2460` (Key `action-button` `:2457`, Handler
  `:2460`). Im Bericht verwendet: `2455-2460`.
- `update-status-line` / `update-notes-link`: Briefing `screens.rs:2415` bzw.
  `:2422`; am Baum `ab1172d7` `launcher/src/screens.rs:2420` bzw. `:2427`.
- `report-save-button` / `issue-open-button`: Briefing `screens.rs:993` bzw.
  `:997`; das sind die Key-Zeilen, die `on_press`-Zeilen liegen auf `:994`
  bzw. `:998`.
- `play-button` `screens.rs:871`, `on_press(app::play_action)` `:884`, Handler
  `app.rs:869`, `state.rs:21-26`, `home-status-*` `screens.rs:923-925`,
  `HomeUi` `app.rs:1493-1545`, `update_check_action` `app.rs:1646` stimmen mit
  dem Briefing ueberein.

## Diff-Umfang

- `reports/launcher/summary.md`: Kopf/Score, Abschnitt 1.1 (Screen 1, Screen 6b,
  Screen 9, Fehlerzustaende), Abschnitt 1.2 (Spiel starten, Statusmodell),
  Abschnitt 1.5 (Bug-Report), Abschnitt 1.6 (Update-Pruefung), Sammelpunkt
  Offene Punkte. Statuswerte bleiben im eingefuehrten Vokabular (`belegt`,
  `offen`, `nicht gemessen`); kein E2E-Lauf wird behauptet.
- `reports/launcher/acceptance-summary-report.md`: dieser Bericht.
- Keine Aenderung an `launcher/src/`, `docs/`, Phasenberichten, `scummvm/`,
  `third_party/`, `psp/`, `hd/`, `config/`, `scripts/`, `setup_wizard/`,
  Assets, `opencode.json`, `run/`, `release/`. Die bereits im Worktree
  vorhandenen Aenderungen an `scripts/setup_build_env.sh` und die untracked
  Dateien `opencode.json`/`run/` wurden nicht angefasst und nicht committet.

## Was der Builder pruefen soll

1. `git show --stat HEAD` und `git diff HEAD~1 -- reports/launcher/summary.md
   reports/launcher/acceptance-summary-report.md`: nur diese zwei Dateien im
   Commit.
2. Zeile 11 in `reports/launcher/summary.md` nennt 12 offene Issues, 982
   HD-Objekte, 0 Luecken und Stand 15:58Z (17.12.2026).
3. Stichproben der Zeilenangaben mit `git grep -n`: `play-button`
   (`launcher/src/screens.rs:871`), `play_action` (`app.rs:869`, Aufruf
   `screens.rs:884`), `home-status-hd/engine/launcher` (`screens.rs:923-925`),
   `report-save-button`/`issue-open-button` (`screens.rs:993,997`),
   `report_save_action`/`issue_open_action` (`app.rs:980,1016`),
   `update-status-line`/`update-notes-link`/`action-button`
   (`screens.rs:2420,2427,2457`), `update_check_action` (`app.rs:1646`),
   `engine_channel`..`last_check` (`services/state.rs:21-26`).
4. Kein Code-Build noetig; reine Doku-Aenderung.
