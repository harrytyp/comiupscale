# tests-i18n-rs: Sprachwahl und Katalogregeln in `i18n.rs`

Stand: 2026-12-18, Basis `19e8d6c0`.

## Aenderung

Nur `launcher/src/i18n.rs`: `#[cfg(test)] mod tests` am Dateiende ergaenzt.
Keine Produktions- oder Signaturaenderung, keine neuen Abhaengigkeiten.

- Testzahl vorher: 0 `#[test]` in `launcher/src/i18n.rs`
- Testzahl nachher: 18 `#[test]` in `launcher/src/i18n.rs`

## Testnamen (18, je genau einmal)

1. `from_locale_de_exact`
2. `from_locale_de_variants`
3. `from_locale_de_trims_whitespace`
4. `from_locale_en_variants`
5. `from_locale_empty_and_c_fall_back_to_en`
6. `from_locale_french_falls_back_to_en`
7. `from_env_is_en_or_de`
8. `catalog_has_55_entries_for_both_languages`
9. `catalog_contains_every_key_exactly_once`
10. `lookup_finds_value`
11. `lookup_misses_unknown_key`
12. `lookup_returns_first_match_for_duplicate_key`
13. `t_english_known_key`
14. `t_unknown_key_returns_key_itself`
15. `t_german_returns_german_text`
16. `i18n_new_exposes_language`
17. `i18n_set_language_switches_language`
18. `i18n_t_uses_current_language`

Abgedeckt: `from_locale` (`de`, `de_DE.UTF-8`, `DE_de`, ` de_DE ` -> `De`;
`en_US.UTF-8`, `C`, `""`, `fr_FR` -> `En`), `from_env` ohne Mutation
(`from_env()` ist `En` oder `De`), `catalog` mit 55 Eintraegen und jeder der 55
`KEYS` genau einmal je Sprache, `lookup` mit synthetischen Slices (Treffer, Miss,
erster Treffer bei Dublette), `t` mit bekanntem/unbekanntem Schluessel und
deutschem Text, sowie `I18n::new/language/set_language/t`.
Kein `std::env::set_var` (Edition 2024).

## Git-Diff-Stat (nur eigene Aenderung)

`git diff --stat -- launcher/src/i18n.rs`:

```
 launcher/src/i18n.rs | 123 +++++++++++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 123 insertions(+)
```

Zusaetzlich neu: `reports/launcher/tests-i18n-rs-report.md` (dieser Bericht).

Hinweis: `scripts/setup_build_env.sh` war bereits fremd geaendert im Worktree und
wurde nicht angefasst oder gestaged.

## Builder-Pruefung

Kommandos (nicht vom Coder ausgefuehrt, Edition 2024 / kein Build):

```
./launcher/cargo.sh test -j1
```

Erwartung: jede der 18 oben genannten Testnamen erscheint genau einmal in der
Ausgabe; alle Tests bestehen. Zusaetzlich unveraendert: 55 `KEYS`, je 55
Eintraege in `EN` und `DE`.
