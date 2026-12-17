# Installations-Vorflug: Schreibtest fuer Ziel- und Cache-Ordner

Stand 2026-12-17, Branch `install-preflight` von `origin/main` (`ab1172d7`).

## Umsetzung

- `launcher/src/services/install.rs:106-134`: `write_probe` prueft, dass der
  Pfad kein regulaeres File ist, legt fehlende Ordner per `create_dir_all` an,
  schreibt `.comi-hd-write-test-<pid>` mit festem Inhalt, synct und entfernt die
  Probedatei in jedem Fehlerpfad. Fehler nennen Pfad und Grund.
- `launcher/src/services/install.rs:136-149`: neue oeffentliche Funktion
  `preflight_write_check(req: &InstallRequest) -> Result<(), String>`. Sie
  lehnt ein nicht-Verzeichnis als `target_dir` ab und prueft der Reihe nach
  `parent_dir(&req.target_dir)`, `req.cache_dir` und
  `parent_dir(&req.state_path)`.
- `launcher/src/services/install.rs:535`: Aufruf `preflight_write_check(req)?`
  in `install_express_with` direkt nach `validate_game_dir` (`:534`) und vor
  `Lock::acquire` (`:539`). Kein neuer `Phase`-Aufruf, Reihenfolge unveraendert.
- `launcher/tests/install_preflight.rs`: neue Integrationstests nur mit `std`:
  - `preflight_succeeds_and_leaves_no_probe_files` (`:63`): `Ok` im Temp-Ordner,
    danach keine `.comi-hd-write-test-*` in Ziel, Cache oder Temp-Wurzel.
  - `preflight_fails_when_checked_path_is_regular_file` (`:90`): `cache_dir` ist
    eine regulaere Datei -> `Err` mit Pfad in der Meldung, keine Probe-Reste.
  - `install_express_with_aborts_before_fetch_when_target_is_file` (`:109`):
    `target_dir` ist eine regulaere Datei -> `Err` mit Pfad, der Stub-`fetch`
    bleibt bei 0 Aufrufen, kein Lockfile.

## Umfang

Diff: `launcher/src/services/install.rs` (47 Zeilen hinzugefuegt),
`launcher/tests/install_preflight.rs` (neu), diese Berichtsdatei.
`download.rs`, `archive.rs`, `engine.rs`, `state.rs` unberuehrt. Keine neue
Abhaengigkeit, kein neues `getenv`, kein neues `-D`.

## Hinweis fuer den Builder

- `cargo check` im Launcher.
- `cargo test --test install_preflight` (3 Faelle, nur `std`, kein Netz, keine
  Engine).
- Optional Regression: `cargo test --lib services::install` fuer die bestehenden
  In-Modul-Fixtures von `install.rs`.
