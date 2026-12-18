# tests-add-object-alpha-v6

Stand: 2026-12-18. Branch `tests-add-object-alpha-v6` von `origin/main` (`df52b4d7`).
`scripts/add_object_alpha_v6.py` blieb unveraendert.

## Ergebnis

Neue Testdatei `tests/test_add_object_alpha_v6.py` mit **16** `def test_...`-Methoden,
alle gruen (stdlib `unittest`, `numpy`, `PIL`, `tempfile`, `tqdm` vorhanden).
Keine Build-, Emulations- oder Messlaeufe; `main`/`process_dir_mp` werden nicht getestet.

## Testnamen

`HasGreenBorderTest`:
- `test_all_green_4x4_is_true`
- `test_all_grey_4x4_is_false`
- `test_only_top_row_green_true_and_threshold_half_false`
- `test_g_equals_r_is_not_green`
- `test_g_100_is_not_green_strict`

`FixGreenBackgroundTest`:
- `test_green_border_cleared_center_kept`
- `test_near_background_filled_image_becomes_transparent`
- `test_brown_center_survives_tolerance_10`
- `test_modifies_input_array_in_place`
- `test_return_is_pair_with_int_counter`
- `test_alpha_130_survives_when_not_to_fix`

`ProcessFileTest`:
- `test_missing_hd_file_returns_false`
- `test_2x2_hd_without_source_saved_as_rgba`
- `test_palette_source_builds_mask_on_hd_8x8`
- `test_corrupt_hd_png_returns_false`
- `test_green_border_hd_without_source_reports_removed_pixels`

## Verhaltensnotizen (aus dem Code abgeleitet, nicht geaendert)

- `has_green_border` zaehlt die Ecken doppelt (2*h + 2*w Randpixel); eine gruene obere
  Zeile bei 4x4 ergibt 6 gruene Randpixel, damit bei `threshold=0.1` True und bei
  `threshold=0.5` False.
- `fix_green_background` veraendert das uebergebene Array in-place und gibt dasselbe
  Array als ersten Wert zurueck; der zweite Wert ist ein `int` (Abnahme der Alpha>128-
  Pixel). Das ist dokumentiertes Verhalten und kein Testfehler.
- `process_file` mit P-Quelle: Hintergrundindex ist die Mehrheit auf dem Quellrand,
  Maske wird bilinear auf die HD-Groesse skaliert; beim 4x4-Rand-5/Mitte-7 auf 8x8
  bleibt der HD-Rand Alpha 0, die Mitte Alpha 255.
- `fix_green_background` liefert bei vollflaechig `(200,200,200)` mit
  `bg_tolerance=80` Removed=9 (alle Pixel Alpha 0). Der braune Mittelpunkt
  `(200,100,50)` bleibt bei `bg_tolerance=10` mit Alpha 255 erhalten.

## git diff --stat

```
 tests/test_add_object_alpha_v6.py | 186 ++++++++++++++++++++++++++++++++++++++
 1 file changed, 186 insertions(+)
```

(Testdatei; der Bericht kommt als eigene Datei dazu.)

## Builder-Kommando und Ausgabe

Im Repo-venv (Python 3.13.5, numpy 2.4.6, Pillow 12.3.0, tqdm 4.68.3) ausgefuehrt mit
`/opt/data/local/comi-hd-repo/venv/bin/python3 tests/test_add_object_alpha_v6.py`
(im Worktree vorhanden; das Builder-Kommando lautet `./venv/bin/python3 tests/test_add_object_alpha_v6.py`):

```
test_alpha_130_survives_when_not_to_fix ... ok
test_brown_center_survives_tolerance_10 ... ok
test_green_border_cleared_center_kept ... ok
test_modifies_input_array_in_place ... ok
test_near_background_filled_image_becomes_transparent ... ok
test_return_is_pair_with_int_counter ... ok
test_all_green_4x4_is_true ... ok
test_all_grey_4x4_is_false ... ok
test_g_100_is_not_green_strict ... ok
test_g_equals_r_is_not_green ... ok
test_only_top_row_green_true_and_threshold_half_false ... ok
test_2x2_hd_without_source_saved_as_rgba ... ok
test_corrupt_hd_png_returns_false ... ok
test_green_border_hd_without_source_reports_removed_pixels ... ok
test_missing_hd_file_returns_false ... ok
test_palette_source_builds_mask_on_hd_8x8 ... ok

----------------------------------------------------------------------
Ran 16 tests in 0.496s

OK
```
