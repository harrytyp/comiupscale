# Token-Redaktion in Bug-Report und Log-Vorschau

## Ausgangslage

- `redact_text` in `launcher/src/services/report.rs` ersetzte bisher nur UNC-Pfade,
  Home-Pfade und den Benutzernamen; Token-Praefixe blieben unangetastet.
- Dieselbe Funktion wird von der Log-Vorschau (`launcher/src/services/logpreview.rs`)
  und vom Report-ZIP verwendet.
- `docs/LAUNCHER_PLAN.md` fordert "Keine Tokens ... im Report";
  `reports/launcher/summary.md` fuehrt den Token-Fall als nicht eigens getestet.

## Aenderungen

- `launcher/src/services/report.rs:133` `is_word_byte` und `:137` `token_run_end`
  als ASCII-Helfer (keine neue Abhaengigkeit, kein Regex-Crate).
- `launcher/src/services/report.rs:154` `replace_tokens`: Byte-Schleife mit
  `is_ascii_boundary`; Prefix nur am Textanfang oder nach einem Nicht-Wortzeichen.
  Regeln:
  - `ghp_`/`gho_`/`ghu_`/`ghs_`/`ghr_` plus mindestens 20 `[A-Za-z0-9]`
  - `github_pat_` plus mindestens 20 `[A-Za-z0-9_]`
  - `sk-`/`sk_` plus mindestens 16 `[A-Za-z0-9_-]`
  - `AKIA` plus mindestens 16 `[A-Z0-9]`
  - `Bearer ` plus mindestens 16 Nicht-Leerzeichen (nur der Token-Teil wird
    `<TOKEN>`, `Bearer ` bleibt stehen)
- `launcher/src/services/report.rs:276` `redact_text` ruft `replace_tokens` zuerst
  auf; die bestehende Reihenfolge UNC/Home/User bleibt unveraendert.
- Tests im Modul `report.rs`:
  - `redacts_common_token_shapes` (`:750`)
  - `token_in_log_is_redacted_in_zip` (`:779`)

## Offene Punkte

- Build und Testlauf stehen aus (Builder-Lauf):
  `cargo test --lib` im Launcher, rc=0 erwartet; die neun bestehenden Faelle ab
  `report_zip_redacts_fixture_logs_end_to_end` muessen gruen bleiben.
- Keine Score-Zahl wird hier behauptet.
