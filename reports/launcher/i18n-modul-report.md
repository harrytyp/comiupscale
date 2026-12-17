# Bericht i18n-Modul Launcher

Rolle: coder. Kein Build, kein `cargo check`/`cargo test`, keine Emulation in diesem Lauf.

## Ausgangslage

- `docs/LAUNCHER_PLAN.md:24` verlangt zentrale Strings in `launcher/src/i18n.rs`, Englisch als Standard, Deutsch automatisch bei deutscher Systemsprache und manuelle Umschaltung.
- `reports/launcher/summary.md:32` fuehrt Sprachfaehigkeit als `nicht gemessen`, weil `launcher/src/i18n.rs` bzw. ein gleichwertiges Modul fehlte.
- `launcher/src/lib.rs:1-4` exportierte nur `platform` und `services`.
- Sichtbare Texte waren fest verdrahtet und deutsch: Seitentitel `launcher/src/app.rs:88-102`, Knopftexte z. B. `launcher/src/screens.rs:1294` ("Report speichern") und `:1298` ("Issue öffnen"), Log-Zustandstexte `launcher/src/screens.rs:658-664`, Log-Quellennamen `launcher/src/app.rs:926-929`, Home-Statuswerte `launcher/src/app.rs:1531-1532`.
- Env-Muster ohne neues Spiel-getenv: `std::env::var_os` (nur Rust-std).

## Aenderung

- Neu: `launcher/src/i18n.rs`
  - `pub enum Language { En, De }`
  - `Language::from_locale(&str) -> Language`: Praefix `de` case-insensitiv (byte-sicher ohne Panic) ergibt `De`; leer, `C`, `en_US.UTF-8`, `fr_FR` ergeben `En`.
  - `Language::from_env() -> Language`: POSIX-Reihenfolge `LC_ALL`, `LC_MESSAGES`, `LANG`; erster nicht leerer Wert, sonst `En`; nutzt nur `std::env::var_os`, kein Panic.
  - Zwei vollstaendige Kataloge `EN` und `DE` als `const &[(&str, &str)]`, Schluesselnamen zentral in `pub const KEYS`.
  - `pub fn catalog(Language) -> &'static [(&'static str, &'static str)]`
  - `pub fn t(lang, key)`: DE-Eintrag, sonst EN-Eintrag, sonst `key` selbst.
  - `pub struct I18n { language }` mit `new`, `language`, `set_language`, `t`.
- `launcher/src/lib.rs`: `pub mod i18n;` ergaenzt.
- Neu: `launcher/tests/i18n.rs` (kein neues Cargo-Paket).

## Katalogzahlen

| Katalog | Schluessel | Woerter | Zeichen |
| --- | --- | --- | --- |
| EN | 53 | 65 | 388 |
| DE | 53 | 61 | 504 |

Abgedeckt: Seitentitel (`page.*`, 10), Navigation (`nav.*`, 10), Aktionen (`action.*`, 12), Zustaende (`status.*`, 14), Log-Quellen (`log.launcher`, `log.pipeline`, `log.hd_state`, `log.engine`), App-Titel und Ja/Nein. `KEYS` hat 53 eindeutige Schluessel, EN und DE haben dieselbe Menge.

## Tests (`launcher/tests/i18n.rs`)

- `locale_detection_prefers_german_prefix` (`de`, `de_DE`, `de_DE.UTF-8`, `DE-at` -> `De`)
- `locale_detection_defaults_to_english` (`""`, `C`, `en_US.UTF-8`, `fr_FR` -> `En`)
- `english_is_default` (auch `I18n::new(En).language()`)
- `from_env_returns_supported_language_without_panicking`
- `catalogs_have_same_keys_and_complete_german` (mindestens 30 Schluessel, gleiche Groesse/Menge, keine Duplikate, kein leerer oder fehlender DE-Eintrag)
- `unknown_key_falls_back_to_key_itself` (EN, DE und `I18n::t`)
- `set_language_switches_at_least_one_key` (`page.home` EN->DE->EN)

## Builder-Pruefung (offen)

Im Folgelauf ausfuehren:

```
./launcher/cargo.sh check
./launcher/cargo.sh test --test i18n
```

## Offener Punkt

Die Verdrahtung der Screens/Titel/Knopfttexte in `launcher/src/screens.rs` und `launcher/src/app.rs` auf `i18n` sowie die Persistenz der manuellen Sprachwahl in `StateDoc` sind ein eigener Folgelauf. In diesem Lauf wurden `screens.rs`, `app.rs`, `state.rs`, `theme.rs`, `services/`, Snapshots und `docs/LAUNCHER.md` nicht angefasst.
