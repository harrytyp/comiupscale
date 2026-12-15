# COMI Launcher Phase 3.4: Logs sammeln und Bug-Report bauen

Stand 2026-12-15, auf `origin/main` (`1079448f`), Branch `launcher-report`.
Task 3.4 aus `docs/LAUNCHER_PLAN.md:322-327`.

## Dateien

- `launcher/src/services/report.rs` (neu):
  - Quellenliste: `LogSource` und `log_sources` (`:65`) mit Launcher-Log,
    Pipeline-Log, `hd_state.log` und Engine-Log direkt aus
    `EngineRequest.log_path`; jede Quelle hat Pfad, ZIP-Eintragsname und
    `optional`.
  - Redaktion als reine Textfunktion: `redact_text` (`:178`) mit `Redaction`
    (`username`, `home`) ersetzt UNC-Pfade (`\\server\share\...`), Home-Pfade
    (Unix sowie Windows-Laufwerk `C:\Users\...`/`C:/Users/...`) und den
    Benutzernamen auch in gemischter Schreibweise; der ZIP-Bau ruft die
    Funktion auf. Keine Dateisystemabhaengigkeit in der Redaktion.
  - Grenzen als Konstanten: `MAX_LOG_BYTES = 64 * 1024` (`:15`) pro Log und
    `MAX_REPORT_BYTES = 512 * 1024` (`:17`) fuer das ZIP. `truncate_tail`
    (`:208`) behaelt ganze Zeilen am Ende, entfernt die ersten und setzt einen
    Kuerzungshinweis.
  - ZIP: eigener kleiner Stored-Writer `zip_stored` (`:281`) mit CRC32 und
    UTF-8-Namen, keine neue Crate. Nur feste Logeintraege, `systeminfo.txt` und
    `report.txt`; Binaerquellen (NUL oder kein UTF-8) werden uebersprungen und
    nicht gepackt.
  - Datum: `date_stamp` (`:347`) liefert `YYYYMMDD` (UTC), Datei- und ZIP-Name
    `comi-hd-report-<Datum>.zip`.
  - Report-Bau: `build_report` (`:419`) / `build_report_at` (`:423`) liefern
    immer einen Report, auch bei 0 vorhandenen Quellen; fehlende Quellen stehen
    mit Namen in `missing` und in `report.txt`/`systeminfo.txt`.
  - Issue-URL: `ISSUE_REPO = "harrytyp/comiupscale"` (`:19`),
    `ISSUE_BODY_TEMPLATE` (`:23`), `issue_body` (`:503`) mit einzeiligen
    Platzhalterwerten und `issue_url` (`:533`) mit vollstaendiger
    Prozentkodierung (Leerzeichen `%20`, Zeilenumbruch `%0A`, Umlaute UTF-8).
- `launcher/src/services/mod.rs:12`: `pub mod report;` (eine Zeile).
- `launcher/src/app.rs`: `Page::Logs` (`:18`), `ALL` mit 8 Seiten (`:20`),
  Parser `"logs"` (`:42`), `id`/`title`/`nav_key` (`:58`, `:71`, `:84`),
  `nav_row` (`:319`) mit kompakterem Abstand fuer die Logs-Navigation. Das
  Logs-Tab wird nur auf der Logs-Seite gerendert, damit die bestehenden Seiten
  und Snapshot-Bilder pixelgleich bleiben; `Page::Logs` ist trotzdem in `ALL`.
- `launcher/src/screens.rs`: `LOGS`-Spec (`:177`), Routing in `spec` (`:212`)
  und `screen` (`:220`), wiederverwendetes `log_window`, Buttons
  `report_button` (`:594`) und Screen `logs` (`:614`). Stabile Keys:
  `report-save-button` ("Report speichern"), `issue-open-button`
  ("Issue öffnen"), `state-message`, `log-line-0..9`, `nav-logs`. Keine
  Netzwerkaufrufe; kompakte Variante passt auch in 640x400.
- `launcher/src/main.rs`: Usage um `logs` ergaenzt; Selftest prueft zusaetzlich
  die reine Report-Redaktion ohne Dateisystem (`:176`); bestehender Layouttest
  verlangt `nav-logs` nur auf der Logs-Seite (`:482`).
- `launcher/tests/smoke.rs:71`: neuer Integrationstest
  `logs_page_headless_png_and_tree_nodes` (Dump-Tree-Knoten, Headless-PNG mit
  Signatur `89 50 4e 47 0d 0a 1a 0a`).
- `launcher/tests/snapshots.rs:157`: neuer Snapshot-Vergleich
  `logs-640x400.png`; neue Bilddatei `launcher/tests/snapshots/logs-640x400.png`
  (1024556 Bytes). Kein bestehendes Snapshot-Bild geaendert oder geloescht.

## Tests (Erfolgskriterien)

Neu in `report.rs`, 10 Tests:
1. `redacts_username_home_windows_home_and_unc` (`:633`): gemischte
   Benutzernamen-Schreibweise, Unix-Home, `C:\Users\...`, `c:/users/...`,
   UNC-Pfad; Treffer nach Redaktion = 0.
2. `report_zip_redacts_fixture_logs_end_to_end` (`:651`): Fixture-Logs mit
   Benutzername, Home-Pfad, Windows-Home und UNC; ZIP mit `archive::extract_zip`
   entpackt und die entpackten Bytes auf alle Originalstrings geprueft, Zahl
   der Treffer = 0.
3. `missing_sources_do_not_block_and_are_listed` (`:703`): leerer Temp-Ordner,
   0 vorhandene Quellen, kein Fehler, `missing` enthaelt die vier Namen,
   `report.txt` listet sie.
4. `oversized_log_truncates_tail_and_zip_stays_under_limit` (`:737`): Log ueber
   `MAX_LOG_BYTES`; erste Zeile weg, letzte Zeile bleibt, Laenge <= Limit,
   ZIP-Groesse < `MAX_REPORT_BYTES`.
5. `binary_source_is_skipped_and_not_packed` (`:783`): Binaerquelle landet nicht
   im ZIP, nur feste Log-/Report-Eintraege.
6. `date_stamp_and_zip_name_carry_the_date` (`:810`): Datumsstempel und
   ZIP-Name.
7. `issue_url_percent_encodes_and_roundtrips` (`:821`): `%20`, `%0A`, `%C3%BC`,
   Repository `harrytyp/comiupscale`, Dekodieren liefert Titel und Body zurueck,
   Zeilenzahl der Vorlage gleich.
8. `issue_body_keeps_template_line_count_with_newline_values` (`:847`):
   Zeilenzahl bleibt auch bei Zeilenumbruechen in Werten gleich.
9. `log_sources_read_engine_log_path_from_request` (`:859`): Quellenliste nutzt
   `EngineRequest.log_path`.
10. `zip_stored_extracts_with_archive` (`:881`): eigener ZIP-Writer ist mit
    `archive::extract_zip` lesbar.

Dazu ein neuer Integrationstest in `launcher/tests/smoke.rs:71`; die neuen
`#[test]` gesamt sind damit 11 (10 Report + 1 Smoke).

Zahlen vorher/nachher:
- `#[test]` gesamt (Repo, `launcher/src` + `launcher/tests`): 72 -> 83
  (`grep -rn '#\[test\]' launcher/src launcher/tests | wc -l`).
- Tests im Binary (`launcher/cargo.sh test --bin comi-hd-launcher`): 70 -> 80.
- Erfolgskriterium >= 80 gesamt / >= 78 Binary erfuellt. Score bleibt 14 / 982 / 0.

## Laeufe

1. `./launcher/cargo.sh check`: rc=0 (nur bestehende Warnungen).
2. `./launcher/cargo.sh test --bin comi-hd-launcher`: 80 passed, 0 failed.
3. `./launcher/cargo.sh run -- --selftest`: rc=0, `selftest ok: page=home elements=34`.
4. `./launcher/cargo.sh test --test smoke`: 2 passed, 0 failed.
5. `./launcher/cargo.sh test --test snapshots`: 1 passed, 0 failed (drei alte
   Snapshots unveraendert, neuer Logs-Snapshot passt).
6. `./launcher/cargo.sh run -- --headless --page logs --state success --size
   640x400 --out launcher/tests/snapshots/logs-640x400.png`: rc=0, PNG
   1024556 Bytes, Signatur `89 50 4e 47 0d 0a 1a 0a`.
7. `./launcher/cargo.sh run -- --dump-tree --page logs --state success`:
   enthaelt `nav-logs`, `report-save-button`, `issue-open-button`,
   `state-message`, `log-line-0`.

## Offene Punkte

- UI-Anbindung an Express-Install und Engine-Start bleibt wie bei 3.2/3.3 offen:
  `screens.rs` baut nur die Logs-Seite und die Buttons; die Buttons loesen noch
  keinen Datei-Speichern-Dialog, keinen Report-Bau und kein Oeffnen der
  Issue-URL aus. Der Report-/Issue-Dienst ist vollstaendig testbar vorhanden,
  die Verdrahtung in `app.rs`/`screens.rs` ist einem Folgelauf vorbehalten.
- Die Pfade fuer Launcher-Log, Pipeline-Log und `hd_state.log` sowie
  Benutzername/Home fuer `Redaction` werden vom Aufrufer an den Dienst
  uebergeben; eine automatische Pfad-/Benutzerermittlung ohne neues `getenv`
  ist noch nicht angebunden.
- Auf bestehenden Seiten wird das Logs-Tab ausgeblendet, um die vorhandenen
  Snapshots pixelgleich zu halten; der Aufruf ist ueber `--page logs` moeglich,
  auf der Logs-Seite ist `nav-logs` vorhanden.

Naechster Schritt: Task 3.5 (HD-Versionskatalog, Rezepte und Versionswechsel)
aus `docs/LAUNCHER_PLAN.md`; die UI-Anbindung der Dienste bleibt als
Folgepunkt offen.
