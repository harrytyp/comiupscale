# tests-asset-review-sheets

Neue Testdatei `tests/test_asset_review_sheets.py` (stdlib `unittest`, `numpy`, `PIL`,
`tempfile`) fuer `scripts/asset_review_sheets.py`. Produktionscode nicht veraendert. Kein Build,
keine Emulation, keine schwere Messung; geprueft wurde nur der leichte unittest-Lauf mit
synthetischen Temp-PNGs. Keine Score-Zahl bewegt (COMI 12 offene Issues / 982 HD-Objekte /
0 fehlende State-Dateien unveraendert).

## Testzahl

16 Tests (alle gruen, `Ran 16 tests ... OK`).

## Testnamen

`TestMagentaCount`:
- `test_confirmed_magenta_pixel_counts_one` — `(141, 0, 121, 129)` -> 1
- `test_r_140_is_not_counted`
- `test_b_120_is_not_counted`
- `test_alpha_128_is_not_counted` — Alpha strikt `> 128`
- `test_g_99_is_counted`
- `test_g_100_is_not_counted` — `g < 100`
- `test_opaque_full_magenta_counts_one` — `(255, 0, 255, 255)` -> 1
- `test_image_without_hits_is_zero`

`TestCell`:
- `test_400x200_red_scales_to_250_rgb_with_bg_borders`
- `test_250x250_input_fills_result_completely`
- `test_2x2_input_stays_centered_and_corners_are_bg`
- `test_transparent_pixels_appear_as_bg`

`TestSheet` (mit gesetztem `asset_review_sheets.ARGS = SimpleNamespace(before=..., after=...)`,
Wiederherstellung im `tearDown`):
- `test_one_row_creates_530x310_rgb_and_returns_path`
- `test_two_rows_create_530x580_rgb`
- `test_missing_before_file_raises`

`TestMain`:
- `test_main_uses_temp_dirs_and_writes_group_sheets` — nur Temp-Ordner, `sys.argv` gepatcht,
  kein Lauf gegen `assets/`, `hd/` oder `release/`; setzt/entfernt `ARGS` im `tearDown`.

## Abweichungen / Hinweise

- Fehlt `before/<name>`, wirft `sheet(...)` `FileNotFoundError` (aus `Image.open` in `cell`);
  der Test haelt genau diese Ausnahme fest.
- `main()` schreibt Gruppen mit `>= 500` opaken Magenta-Pixeln; der Main-Test nutzt dafuer ein
  synthetisches 30x30-Vollmagenta-Bild (900 Treffer) und prueft `1_system_ui.png` sowie
  `5_alle_top.png`.
- Im Worktree ist kein `venv/` ausgecheckt; der leichte Lauf wurde mit
  `/opt/data/local/comi-hd-repo/venv/bin/python3` gefahren.

## git diff --stat

Test-Commit `5c1f2ff7`:

```
 tests/test_asset_review_sheets.py | 212 ++++++++++++++++++++++++++++++++++++++
 1 file changed, 212 insertions(+)
```

## Builder-Kommando und Ausgabe

```
./venv/bin/python3 tests/test_asset_review_sheets.py
```

```
................
----------------------------------------------------------------------
Ran 16 tests in 0.219s

OK
```
