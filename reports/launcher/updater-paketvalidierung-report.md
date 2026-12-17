# Self-Update-Paketvalidierung (Staging-Verzeichnis vor dem Helferswap)

Rolle: coder. Kein Build, kein Testlauf, keine Messung in diesem Lauf.

## Ausgangslage

- `reports/launcher/summary.md:117` fuehrt "Self-Update-Paketvalidierung: erlaubte
  Dateien, keine Symlinks, kein Pfad-Ausbruch, reservierte Namen" als
  `nicht gemessen`.
- `reports/launcher/phase52-report.md:72-96` beschreibt die Self-Update-Testfaelle
  ohne Paketvalidierung.
- `launcher/src/services/updater.rs:1079-1104` definiert Staging-Verzeichnis,
  Ergebnisdatei, `launcher.new`, `update_helper` sowie den plattformspezifischen
  Helfernamen (`staged_helper_name`).
- `stage_update_with` legte das Staging-Verzeichnis an, nahm den Lock, staged
  Helfer und Launcher per `ensure_staged` und gab `StagedUpdate` zurueck, ohne
  danach weitere Eintraege, Unterordner oder Symlinks zu pruefen.

## Aenderungen

`launcher/src/services/updater.rs`:

- `:1105-1113` `is_reserved_windows_name`: lokale einfache Regel wie in
  `archive.rs:28-37` (CON, PRN, AUX, NUL, COM1-9, LPT1-9, Basis vor dem ersten
  Punkt, Gross-/Kleinschreibung egal). Keine neue Abhaengigkeit.
- `:1115-1146` `validate_staging_name`: lehnt leere Namen, Pfadtrenner
  (`/`, `\`), NUL, `:`, abschliessenden Punkt/Leerzeichen und reservierte
  Windows-Namen ab; Meldung nennt Eintragsnamen und Grund.
- `:1148-1198` `validate_staging_dir(dir: &Path) -> Result<(), String>`:
  liest das Verzeichnis per `read_dir`, prueft je Eintrag
  `symlink_metadata` (Symlink, Ordner, kein regulaeres File werden abgelehnt)
  und vergleicht den Namen exakt gegen `lock`, `staged_helper_name()` und
  `launcher.new`. Jeder weitere Eintrag wird mit Eintragsnamen und Grund
  abgelehnt. Fehlertexte enthalten den Pfad des Eintrags.
- `:1461` `stage_update_with` ruft `validate_staging_dir(&staging)` direkt vor
  `Ok(StagedUpdate { ... })` auf; eine Ablehnung wird als `ApplyError::Io`
  (Prefix `update staging:`) zurueckgegeben. Das bestehende `ApplyError`-Enum
  bleibt unveraendert.

`launcher/tests/update_apply.rs`:

- `:686-725` Fixture-Helfer `fixture_stage_request` und
  `stage_fixture_with_fetch` (Download-Routen wie in den bestehenden Faellen).
- `:727` `extra_regular_file_in_staging_is_rejected_with_name_and_reason`:
  zusaetzliche regulaere Datei `smuggled.txt` im Staging fuehrt zu
  `ApplyError::Io` (`update staging:`), Meldung enthaelt Eintragsnamen und
  `not an allowed staging entry`; alte Launcher-Binary bleibt bytegleich, kein
  Ergebnis.
- `:762` `symlink_in_staging_is_rejected_with_name_and_reason` (`cfg(unix)`):
  Symlink `linked-entry` im Staging wird abgelehnt; Meldung enthaelt Namen und
  `symlink not allowed`; alte Binary unveraendert, kein Ergebnis.
- `:795` `clean_staging_is_accepted_and_unsafe_entries_are_rejected`: sauberes
  Staging mit `lock`, Helfername und `launcher.new` wird angenommen; auf
  Nicht-Windows werden zusaetzlich reservierte/unsichere Namen (`CON`,
  `lpt1.txt`, abschliessender Punkt/Leerzeichen, `:`, `\`) und ein Unterordner
  `subdir` abgelehnt. Die bestehenden Erfolgsfaelle (u.a.
  `success_from_fresh_install_swaps_restarts_and_second_start_cleans_up`,
  `second_stage_run_reuses_verified_files_without_downloads`) laufen weiter
  durch denselben Validierungspfad.

## Vom Builder zu pruefen

- `./launcher/cargo.sh check`
- `./launcher/cargo.sh test --test update_apply` (erwartet 14 Faelle: 11
  bestehende + 3 neue)
- Hinweis: Der Symlink-Fall laeuft nur unter Unix; der Test
  `clean_staging_is_accepted_and_unsafe_entries_are_rejected` ueberspringt die
  Dateinamen-Sonderfaelle unter Windows.

## Offene Punkte

- Echtes Windows-Verhalten (reservierte Namen, Symlinks/Reparse-Points auf
  NTFS, Verhalten bei gesperrten Dateien) bleibt ungemessen; die Pruefung ist
  ueber Unit-/Integrationstests auf dem Build-Host belegt, nicht auf Windows.
- Die Validierung prueft das Staging-Verzeichnis zum Zeitpunkt der Rueckgabe
  aus `stage_update_with`; ein nachtraeglicher Austausch durch einen anderen
  Prozess vor dem Helferstart ist nicht abgedeckt (Lock schuetzt nur
  kooperierende Launcher-Instanzen).
