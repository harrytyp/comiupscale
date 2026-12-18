# Theme-Tests laufen einmal statt in jeder Testdatei

Branch: `theme-tests-einmal` (Basis `origin/main`).
Rolle: coder; kein Build, kein `cargo`, keine Emulation, keine Messung.

## Aenderung

- `launcher/src/lib.rs` exportiert `pub mod theme;`.
- Die 15 Integrationstestdateien nutzen das Theme-Modul aus der Library
  (`use comi_hd_launcher::theme;`) statt einer eigenen Kopie per
  `#[path = "../src/theme.rs"] mod theme;`.
- Kein Testfall und keine Assertion wurde entfernt oder abgeschwaecht.
- `launcher/src/theme.rs` selbst wurde nicht angefasst; die Includings von
  `src/screens.rs` und `src/app.rs` in den Tests bleiben unveraendert
  (jene Module haben 0 `#[test]`-Faelle).

## Betroffene Testdateien (15)

1. `launcher/tests/build_adopt.rs`
2. `launcher/tests/build_screen.rs`
3. `launcher/tests/express_setup.rs`
4. `launcher/tests/hilfe_info.rs`
5. `launcher/tests/home_status.rs`
6. `launcher/tests/i18n.rs`
7. `launcher/tests/logs_vorschau_ui.rs`
8. `launcher/tests/packs_state.rs`
9. `launcher/tests/play_button.rs`
10. `launcher/tests/repair_button.rs`
11. `launcher/tests/report_buttons.rs`
12. `launcher/tests/settings_state.rs`
13. `launcher/tests/setup_spielordner.rs`
14. `launcher/tests/update_button.rs`
15. `launcher/tests/versions_hd.rs`

## Nachweis

- `grep -rn 'src/theme.rs' launcher/tests` -> 0 Treffer.
- `grep -rn 'mod theme' launcher/tests` -> 0 Treffer.
- `grep -rl 'use comi_hd_launcher::theme;' launcher/tests` -> 15 Dateien.
- `grep -rn 'src/screens.rs\|src/app.rs' launcher/tests` -> unveraendert 30 Treffer.

## git diff --stat (nur Lane-Dateien)

```
 launcher/src/lib.rs                  | 1 +
 launcher/tests/build_adopt.rs        | 3 +-
 launcher/tests/build_screen.rs       | 3 +-
 launcher/tests/express_setup.rs      | 3 +-
 launcher/tests/hilfe_info.rs         | 3 +-
 launcher/tests/home_status.rs        | 3 +-
 launcher/tests/i18n.rs               | 3 +-
 launcher/tests/logs_vorschau_ui.rs   | 3 +-
 launcher/tests/packs_state.rs        | 3 +-
 launcher/tests/play_button.rs        | 3 +-
 launcher/tests/repair_button.rs      | 3 +-
 launcher/tests/report_buttons.rs     | 3 +-
 launcher/tests/settings_state.rs     | 3 +-
 launcher/tests/setup_spielordner.rs  | 3 +-
 launcher/tests/update_button.rs      | 3 +-
 launcher/tests/versions_hd.rs        | 3 +-
```

(16 Dateien. Die zusaetzlichen Testdateien unter `launcher/tests/` ohne
Theme-Include waren nicht betroffen.)

## Erwartete Zaehlung im Suite-Lauf

Die fuenf Theme-Testnamen aus `launcher/src/theme.rs` (`#[cfg(test)] mod tests`)
erscheinen im gesamten Suite-Lauf `./launcher/cargo.sh test -j1` je genau einmal
(im Lib-Testlauf) statt wie bisher 16-mal (Lib + 15 Integrationen):

- `theme_contrast` -> 1
- `fonts_load_and_have_licenses` -> 1
- `svg_ornaments_are_own_drawings_with_svg_root` -> 1
- `style_tokens_are_complete_and_consistent` -> 1
- `palette_has_required_color_families` -> 1

## Builder-Pruefung

```
./launcher/cargo.sh test -j1
```

Zu pruefen: Build und Tests gruen; die fuenf Theme-Testnamen erscheinen im
gesamten `cargo test`-Output je genau einmal (Themen-Zaehlabweichung aus
`reports/launcher/build-suite-2566-report.md` behoben). Keine Score-Zahl
bewegt sich: COMI 12 offene Issues / 982 HD-Objekte / 0 fehlende State-Dateien
(scores.md 08:51Z).
