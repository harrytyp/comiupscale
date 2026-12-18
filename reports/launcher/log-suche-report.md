# Log-Vorschau-Suche als Dienst

Stand: 18.12.2026, Basis `origin/main` = `be6fd68e` (Kopf beim Start
nachgezogen; im Briefing genanntes `04574b9a` war aelter).

## Ziel

Suche ueber bereits redigierte `LogView`-Inhalte in
`launcher/src/services/logpreview.rs`, ohne neue Abhaengigkeit und ohne
UI-Aenderung. Die UI-Verdrahtung folgt in einem eigenen Lauf.

## Dateien und Zeilen

- `launcher/src/services/logpreview.rs:70`: `LogHit` (`view`, `line`, `text`)
- `launcher/src/services/logpreview.rs:80`: `pub fn search_logs(views: &[LogView], query: &str, max_hits: usize) -> Vec<LogHit>`
- `launcher/tests/log_preview.rs:123`: `search_reports_hits_with_line_number`
- `launcher/tests/log_preview.rs:144`: `search_is_case_insensitive_and_skips_non_present_views`
- `launcher/tests/log_preview.rs:184`: `search_handles_empty_query_and_max_hits_limit`

## Umsetzung

`search_logs` trimmt die Abfrage und vergleicht ohne Gross-/Kleinschreibung
(`to_lowercase`). Leere oder nur-Leerzeichen-Abfragen sowie `max_hits == 0`
liefern eine leere Liste. `LogState` ungleich `Present` wird uebersprungen.
Der Inhalt wird an `\n` zerlegt; ein abschliessendes `\r` (CRLF) wird fuer
`text` entfernt. `line` ist 1-basiert, `view` der Index in `views`; pro
Trefferzeile entsteht hoechstens ein Eintrag, die Reihenfolge ist `view`
dann `line`, und `max_hits` begrenzt die Gesamtzahl. Keine neue
Cargo-Abhaengigkeit.

## Tests (`launcher/tests/log_preview.rs`)

- `search_reports_hits_with_line_number` (Zeile 123): Datei mit CRLF-Zeilen,
  Treffer in Zeile 2, `text` ohne `\r`, `view = 0`.
- `search_is_case_insensitive_and_skips_non_present_views` (Zeile 144):
  Abfrage mit Leerraum und Kleinbuchstaben findet gross geschriebene Zeilen;
  eine `Missing`-Ansicht mit passendem Text liefert keinen Treffer; `view`
  bleibt der echte Listenindex.
- `search_handles_empty_query_and_max_hits_limit` (Zeile 184): leere und
  Leerzeichen-Abfrage sowie `max_hits = 0` liefern nichts; `max_hits = 2`
  begrenzt auf die ersten beiden Treffer.

## Diff-Umfang

- geaendert: `launcher/src/services/logpreview.rs` (`LogHit`, `search_logs`)
- geaendert: `launcher/tests/log_preview.rs` (3 neue `#[test]`-Faelle)
- neu: `reports/launcher/log-suche-report.md`

Nicht angefasst: `launcher/src/screens.rs`, `launcher/src/app.rs`,
`launcher/src/services/report.rs`, `launcher/src/services/state.rs`,
`launcher/Cargo.toml`, `Cargo.lock`, `launcher/tests/logs_vorschau_ui.rs`,
`scripts/`, `scummvm/`, `hd/`, `docs/`, bestehende Berichte.

## Builder-Auftrag

Im Builder-Worktree im Verzeichnis `launcher/` auszufuehren:

```
./launcher/cargo.sh test --test log_preview
```

(entspricht `cargo test --test log_preview` im Verzeichnis `launcher/`).

Erwartung: `log_preview` 7/7 Tests gruen (4 bestehende + 3 neue). Kein
Build/Test in diesem Coder-Lauf ausgefuehrt.
