# COMI Launcher Phase 5.2: Self-Update-Helfer mit Rollback

Stand 2026-12-16, Branch `launcher-selfupdate` von `origin/main` (`d735ec58`).
Auftrag Task 5.2 aus `docs/LAUNCHER_PLAN.md:366-369`. Kein Push, kein Merge,
keine Issue-Aenderung, keine UI-Sichtpruefung. Die Score-Zahlen bleiben
unberuehrt (Stand 18:16: issues 14, hd_objekte 982, luecken 0); der Lauf ist
Vorarbeit fuer Issue #40 ("Make install for users easier"), die Zahl bewegt
Task 5.4.

## Dateien

Neu:

- `launcher/src/bin/update_helper.rs` — eigenes kleines Helfer-Binary ohne
  zusaetzliche Dependencies (inkl. eigener SHA-256-Pruefung): wartet auf das
  Ende des Launchers (`--wait-pid`), sichert die alte Binary nach
  `.comi-update/launcher.backup`, tauscht atomar per Rename (Windows-Fallback:
  alt beiseite, neu einsetzen, bei Fehler zurueck), prueft die installierte
  SHA-256, startet neu, schreibt die Ergebnisdatei und raeumt Staging auf.
  Jeder Fehler stellt die alte Binary bytegleich aus dem Backup wieder her und
  startet sie erneut. Test-Hooks `--simulate-locked` und `--crash-at`.
- `launcher/tests/update_apply.rs` — 11 Prozess-/Fixture-Tests ohne Netz
  (injizierter Fetch + echter Helfer-Prozess + Simulations-Helfer mit
  Fake-Dateien).
- `reports/launcher/phase52-report.md` — dieser Befund.

Geaendert:

- `launcher/src/services/manifest.rs` — optionales `helper_assets`-Plattform-
  Mapping im Launcher-Eintrag (auch `helper`/`update_helper` bzw. Top-Level
  toleriert; bestehende `release.json` ohne Helfer bleiben gueltig).
- `launcher/src/services/updater.rs` — `SelectedAsset.helper_asset` aus dem
  Manifest, Self-Update-Teil: Staging-Pfade, `StageRequest`/`StagedUpdate`,
  injizierter `UpdateFetch`, `stage_update_with`/`stage_update` ( beide Dateien
  on demand, SHA-256-Pruefung, Wiederverwendung bereits gepruefter Dateien
  ohne erneuten Download, Lock in `.comi-update/lock`), `launch_update_helper`/
  `begin_self_update_with`, `UpdateResult`/`UpdateResultStatus`,
  `read_update_result`/`take_update_result` (liest Ergebnis und raeumt
  Staging/Resultat beim naechsten Start) sowie `ApplyError` mit Codes.
- `launcher/src/app.rs` — minimales Ergebnis-Lesen beim Start: `State` liest
  die Ergebnisdatei ueber `take_update_result`, zeigt den Hinweis (neu oder
  wiederhergestellt) im Update-Reiter und raeumt dabei auf; Demo-/Headless-
  Zustaende bleiben unveraendert.

Keine neuen Cargo-Abhaengigkeiten. Kein Eingriff in `screens.rs`, Theme/Assets,
`hd/`, ScummVM/`gfx.cpp`, `state.json` oder generierte Dateien.

## Protokoll

- Staging liegt neben der Installation unter `.comi-update/` mit
  `update_helper` (Windows `.exe`) und `launcher.new`; Download-Tempdateien
  heissen `*.download` und verschwinden bei Abbruch/Fehler.
- Ergebnis liegt unter `.comi-update-result.json`:
  `{"schema":1,"status":"applied|rolled_back","from_version":...,"to_version":...,
  "restored_version":...,"message":...}`. Beim Start liest der Launcher die
  Datei, zeigt den Text (`Launcher auf <neu> aktualisiert.` bzw. `... Launcher
  <alt> wiederhergestellt.`) und entfernt Ergebnis sowie Staging.
- Uebergabe: `update_helper --launcher ... --staged ... --staging ...
  --result ... --wait-pid <pid> --from-version ... --to-version ... --sha256 ...`.
  Der Helfer prueft die gestagte SHA-256 erneut, sichert die alte Datei und
  verifiziert das Backup bytegleich vor dem Tausch.

## Tests und Build

| Pruefung | Ergebnis |
| --- | --- |
| `./launcher/cargo.sh check` | rc=0 |
| `./launcher/cargo.sh test --test update_apply` | 11 passed, 0 failed |
| `./launcher/cargo.sh test --bin comi-hd-launcher` | 91 passed, 0 failed |
| `./launcher/cargo.sh test --test update_check` | 8 passed, 0 failed |

Abgedeckte Faelle in `launcher/tests/update_apply.rs`:

- Erfolg aus frischer Installation (nur alte exe da): echte Prozesskette mit
  echtem Helfer-Binary, Warten auf alten Launcher, Tausch, Neustart, Ergebnis,
  zweiter Start raeumt Staging und Resultat auf.
- Keine erneuten Downloads beim zweiten Staging-Lauf (bereits gepruefte Dateien
  werden wiederverwendet).
- Abbruch beim Staging: alte Binary unveraendert und startfaehig, kein
  Ergebnis, keine Temp-Datei.
- Absturz mitten im Tausch (`--crash-at after-backup`): alte Binary
  bytegleich/startfaehig, naechster Start raeumt Staging auf.
- Gesperrte Datei (Windows-Verhalten ueber `--simulate-locked`): Rollback,
  alte Binary per SHA-256 bytegleich, Ergebnis `rolled_back`, naechster Start
  raeumt auf.
- Falscher Hash: Ablehnung vor dem Tausch, alte Binary unveraendert.
- Fehlender Helfer im Manifest und fehlgeschlagener Helfer-Fetch: sauberer
  Fehler, kein Download der Launcher-Binary bei fehlendem Helfer.
- Rollback nach erfolgreichem Tausch bei fehlendem Neustart: Backup stellt
  Byte-Identitaet wieder her, Ergebnis `rolled_back`, Aufraeumen beim zweiten
  Start.
- Zweiter Start liest und zeigt sowohl `applied` (neue Version) als auch
  `rolled_back` (restaurierte Version) und entfernt Staging/Resultat.
- Staging-Lock blockiert parallelen Lauf und wird beim Drop freigegeben.
- Manifest traegt optionales Helfer-Asset je Plattform; alte Manifeste ohne
  Helfer bleiben lesbar.

## Offene Punkte

- Die Live-Anbindung des Update-Screens an `check_update_with` +
  `stage_update`/`launch_update_helper` bleibt wie in Phase 5.1 offen; die
  Service-API und das minimale Start-Hinweis-Lesen stehen bereit.
- Das echte Windows-Verhalten (gesperrte laufende exe, `tasklist`-PID-Check,
  Selbstloeschung des laufenden Helfers) ist ueber den Test-Hook simuliert,
  nicht auf einem Windows-Rechner gefahren.
- Release-Erzeugung des Helfer-Assets (`update_helper`/`update_helper.exe`) und
  Aufnahme in `release.json`/`SHA256SUMS.txt` gehoert zu Task 5.4.
