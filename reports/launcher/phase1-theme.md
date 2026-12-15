# COMI Launcher Phase 1.1 — Design-Tokens und Original-Assets

Branch: `launcher-theme` von `origin/main` (`e4842433`, nach `git fetch origin main`), kein Push, kein Merge.
Deklarierte Vorarbeit: keine Score-Zahl (`issues`, `luecken`, `hd_objekte`) geaendert.

## Tokens und Styles (`launcher/src/theme.rs`)

- Farbpalette (Ozeanblau, Pergament, Messing/Gold, Rum-Braun, Tropengruen): `Palette` ab `launcher/src/theme.rs:60`, Konstruktor `palette()` ab `launcher/src/theme.rs:77`.
- Typografie (zwei OFL-Fonts, Display/Body): `FONT_DISPLAY`/`FONT_BODY` `launcher/src/theme.rs:32`, `FONTS` `:48`, eingebettete Bytes `FONT_BYTES` `:51`, `FONT_FAMILIES` `:57`, `display_style`/`body_style` `:96`/`:102`.
- Abstaende und Radien: `SPACE_1..SPACE_6` `launcher/src/theme.rs:10-14`, `RADIUS_SM..RADIUS_PILL` `:16-19`.
- Zentrale Styles mit Apply-Funktionen: Button `button_style`/`apply_button` `:122`/`:138`, Karte `card_style`/`apply_card` `:161`/`:177`, Fortschritt `progress_style`/`apply_progress_track`/`apply_progress_fill` `:197`/`:211`/`:219`, Dialog `dialog_style`/`apply_dialog` `:239`/`:256`, Tab `tab_style`/`apply_tab` `:279`/`:296`.
- `main.rs` nutzt Tokens statt Rune-Default: `mod theme` `launcher/src/main.rs:12`, Fonts in `AppSpec`/Runtime `:71-80`, Palette/Display-/Body-Style/Button-Style in `view` `:83-117`. CLI-Flags und Ausgaben `selftest ok`/`headless ok` unveraendert.

## Palette mit WCAG-AA-Kontrastwerten

Gemessen von `theme_contrast` (`launcher/src/theme.rs:358`) mit `contrast_ratio` (`:340`), Schwelle `>= 4.5:1`:

| Paar | Vordergrund | Hintergrund | Kontrast |
|---|---|---|---|
| parchment on ocean_deep | `#f4e6c8ff` | `#0b2533ff` | 12.81:1 |
| parchment on ocean | `#f4e6c8ff` | `#123b4fff` | 9.64:1 |
| parchment on ocean_light | `#f4e6c8ff` | `#1e5a72ff` | 6.16:1 |
| parchment on rum | `#f4e6c8ff` | `#5b3520ff` | 8.61:1 |
| parchment on rum_dark | `#f4e6c8ff` | `#3a2114ff` | 12.08:1 |
| parchment on tropic_dark | `#f4e6c8ff` | `#1d5a40ff` | 6.57:1 |
| parchment_dim on ocean_deep | `#e2d2aeff` | `#0b2533ff` | 10.60:1 |
| parchment_dim on ocean | `#e2d2aeff` | `#123b4fff` | 7.97:1 |
| muted on ocean_deep | `#c9bca0ff` | `#0b2533ff` | 8.43:1 |
| muted on ocean | `#c9bca0ff` | `#123b4fff` | 6.34:1 |
| brass on ocean_deep | `#d9a84eff` | `#0b2533ff` | 7.28:1 |
| brass on ocean | `#d9a84eff` | `#123b4fff` | 5.48:1 |
| ocean_deep on brass | `#0b2533ff` | `#d9a84eff` | 7.28:1 |
| ocean_deep on tropic_light | `#0b2533ff` | `#58a97aff` | 5.56:1 |
| ink on parchment | `#21170fff` | `#f4e6c8ff` | 14.24:1 |
| ink on parchment_dim | `#21170fff` | `#e2d2aeff` | 11.78:1 |

Alle Paare sind in `contrast_pairs()` (`launcher/src/theme.rs:313`) deklariert und bestehen WCAG AA.

## Fonts und Lizenzen

| Datei | Rolle | Quelle | Lizenz |
|---|---|---|---|
| `launcher/assets/fonts/Cinzel.ttf` (125.468 Bytes, TTF-Signatur `00010000`) | Display, Familie `Cinzel` (`theme.rs:32`) | `https://github.com/google/fonts/tree/main/ofl/cinzel` (`Cinzel[wght].ttf`) | `LICENSES/OFL-Cinzel.txt` (SIL OFL 1.1) |
| `launcher/assets/fonts/EBGaramond.ttf` (851.176 Bytes, TTF-Signatur `00010000`) | Body, Familie `EB Garamond` (`theme.rs:40`) | `https://github.com/google/fonts/tree/main/ofl/ebgaramond` (`EBGaramond[wght].ttf`) | `LICENSES/OFL-EBGaramond.txt` (SIL OFL 1.1) |

`fonts_load_and_have_licenses` (`launcher/src/theme.rs:383`) laedt jede `.ttf`/`.otf` unter `launcher/assets/fonts/`, prueft Groesse/Magic und verlangt `LICENSES/OFL-<Stem>.txt` mit OFL-Text; zusaetzlich werden die in `FONTS` deklarierten Pfade geprueft.

## Eigene SVG-Ornamente (`launcher/assets/art/`)

Alle als eigene Zeichnungen erstellt, keine Spielmarken, keine kopierten Spielschriften; `svg_ornaments_are_own_drawings_with_svg_root` (`launcher/src/theme.rs:435`) prueft `<svg>`-Wurzel, Namespace, kein `<script>` und Pflichtmotive. Zusaetzlich manuell mit Python `xml.etree.ElementTree` als wohlgeformtes XML geparst (5/5, Wurzel `{http://www.w3.org/2000/svg}svg`).

- `launcher/assets/art/compass_rose.svg` — Kompassrose
- `launcher/assets/art/map.svg` — Pergamentkarte
- `launcher/assets/art/rope_frame.svg` — Seilrahmen
- `launcher/assets/art/parrot.svg` — Papagei
- `launcher/assets/art/wave.svg` — Welle

## Tests und Gates (Exit-Codes)

Bauumgebung: `PATH=/opt/data/home/.npm-global/bin:$PATH CARGO_TARGET_DIR=/opt/data/cache/rune-target-launcher CARGO_BUILD_JOBS=1 CARGO_PROFILE_DEV_DEBUG=0 CARGO_INCREMENTAL=0`; Headless zusaetzlich `VK_ICD_FILENAMES=/usr/lib/chromium/vk_swiftshader_icd.json`.

1. `cargo check --manifest-path launcher/Cargo.toml` — Exit 0.
2. `cargo test --manifest-path launcher/Cargo.toml` — Exit 0: 10 Unit-Tests (`main.rs` 5 + `theme.rs` 5) + 1 Smoke-Test (`smoke_selftest_tree_and_headless_png`) bestanden, 0 fehlgeschlagen.
3. `cargo test --manifest-path launcher/Cargo.toml theme_contrast -- --nocapture` — Exit 0: 1 bestanden; Kontrasttabelle oben ausgegeben (`launcher/src/theme.rs:358`).
4. `cargo run --manifest-path launcher/Cargo.toml -- --selftest` — Exit 0: `selftest ok: page=home elements=5`.
5. `cargo run --manifest-path launcher/Cargo.toml -- --headless --page home --size 640x400 --out reports/launcher/phase1-theme-home.png` — Exit 0: `headless ok: page=home size=640x400 out=reports/launcher/phase1-theme-home.png`; 1.024.556 Bytes, Signatur `89504e470d0a1a0a`.
6. Kein neues `getenv`, kein neues `-D` (`grep` ueber `launcher/src/theme.rs` und `launcher/src/main.rs` ohne Treffer); bestehende CLI-Flags und Ausgabetexte erhalten.

## Offene Punkte

- Die neuen Styles fuer Karte, Fortschritt, Dialog und Tab sind zentral definiert und getestet, aber noch nicht in Screens verdrahtet; das folgt in Task 1.2/1.3.
- Variable Fonts (`Cinzel[wght].ttf`, `EBGaramond[wght].ttf`) sind als einzelne TTF-Dateien abgelegt; gewuenschte Gewichte werden ueber `TextStyle::weight`/`Variations` gesetzt.
- Sichtfreigabe der Theme-Oberflaeche durch Kolja (Task 1.4) steht aus; `hd-tab`-Merge wartet weiter auf Koljas Freigabe.

Naechster Schritt: Task 1.2 (App-Shell und Navigation) auf `theme.rs` und den geprueften Assets aufsetzen, danach Sichtpruefung nach `visual-review-html.md`.
