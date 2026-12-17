# Log-Vorschau-Dienst

Stand: 17.12.2026, Basis `origin/main` = `1fc163fa` (Kopf beim Start
nachgezogen; im Briefing genanntes `ab1172d7` war aelter).

## Ziel

Die vier Logquellen (Launcher-Log, Pipeline-Log, hd_state.log, Engine-Log)
werden redigiert und auf `max_bytes` gedeckelt als Anzeige-Eintraege mit
Zustand (`Present`, `Missing`, `Skipped`) geliefert, ohne ZIP und ohne
Systeminfo. Die Verdrahtung in `screens.rs`/`app.rs` bleibt dem Folgelauf.

## Dateien und Zeilen

- `launcher/src/services/logpreview.rs:1` (neu)
  - `pub enum LogState` (`logpreview.rs:9`): `Present`, `Missing`, `Skipped`
  - `pub struct LogView` (`logpreview.rs:16`): `name`, `entry`, `content`,
    `truncated`, `original_len`, `state`
  - `pub fn preview_logs(sources: &[LogSource], redaction: &Redaction, max_bytes: usize) -> Vec<LogView>`
    (`logpreview.rs:27`)
- `launcher/src/services/mod.rs:12`: `pub mod logpreview;`
- `launcher/src/services/report.rs:357`: `read_text_log` von privat auf
  `pub(crate)` gehoben; sonst keine Aenderung an `report.rs`.
- `launcher/tests/log_preview.rs:1` (neu)

## Umsetzung

`preview_logs` nutzt ausschliesslich die vorhandenen Funktionen aus
`report.rs`: `read_text_log` (`report.rs:357`), `redact_text`
(`report.rs:178`) und `truncate_tail` (`report.rs:208`). Fuer `Present` gilt
`original_len = raw.len()`, `truncated = redacted.len() > max_bytes` und
`content = truncate_tail(&redact_text(&raw, redaction), max_bytes)`, analog
zu `build_report_at` (`report.rs:434-438`). `Err(true)` wird `Skipped`,
`Err(false)` wird `Missing`; bei beiden sind `content` leer, `truncated`
falsch und `original_len` 0. Keine zweite Redaktions- oder Kuerzungslogik,
kein neues `getenv`, kein neues `-D`. `build_report_at` und ZIP-Weg sind
unveraendert.

## Tests (`launcher/tests/log_preview.rs`)

- `present_log_is_redacted_and_visible` (Zeile 25): vorhandene Datei mit
  Benutzername/Home-Pfad, Text bleibt sichtbar, `alice` und `/home/alice`
  sind durch `<HOME>` ersetzt, `original_len` stimmt.
- `oversized_log_is_truncated_with_marker` (Zeile 52): Datei groesser als
  256 Bytes, `truncated` wahr, Marke `"[... gekuerzt"` am Anfang,
  `content.len() <= 256`, `original_len = raw.len()`.
- `binary_or_invalid_log_is_skipped` (Zeile 76): NUL-Byte und ungueltiges
  UTF-8 ergeben `Skipped`, leerer Inhalt, kein Panic.
- `missing_log_and_empty_sources_are_handled` (Zeile 99): fehlende Datei
  ergibt `Missing` ohne Fehler; leere Quellenliste ergibt leere Ausgabe.

## Diff-Umfang

- neu: `launcher/src/services/logpreview.rs`
- neu: `launcher/tests/log_preview.rs`
- neu: `reports/launcher/log-vorschau-report.md`
- geaendert: `launcher/src/services/mod.rs` (+1 Zeile)
- geaendert: `launcher/src/services/report.rs` (1 Sichtbarkeitszeile)

Nicht angefasst: `launcher/src/screens.rs`, `launcher/src/app.rs`,
`docs/LAUNCHER.md`, `build_report_at`-Verhalten, ZIP-Erzeugung, uebrige
`launcher/src/services/`-Dateien.

## Builder-Auftrag

Im Builder-Worktree im Verzeichnis `launcher/` auszufuehren:

```
cargo check
cargo test --test log_preview
```

Erwartung: `cargo check` rc=0, `log_preview` 4/4 Tests gruen. Kein
Build/Test in diesem Coder-Lauf ausgefuehrt.
