# Lane tests-apply-chaikin-alpha: unittest fuer scripts/apply_chaikin_alpha.py

## Ergebnis

Neue Datei `tests/test_apply_chaikin_alpha.py` mit 16 `def test_...`-Methoden,
stdlib `unittest`, ohne Netz, ohne `subprocess`, ohne Dateien aus `hd/` oder `release/`.
Temporaere PNGs nur unter `/opt/data/cache/scratch` (`tempfile.TemporaryDirectory()`).
`scripts/apply_chaikin_alpha.py` bleibt unveraendert.

Testnamen:

- ChaikinSmoothTest.test_zero_iterations_gives_input_shape_and_values
- ChaikinSmoothTest.test_one_iteration_gives_eight_points
- ChaikinSmoothTest.test_two_iterations_give_sixteen_points
- ChaikinSmoothTest.test_first_edge_midpoints
- ChaikinSmoothTest.test_square_stays_inside_bounds
- ChaikinSmoothTest.test_return_dtype_is_float
- ChaikinSmoothTest.test_triangle_gives_six_points
- ExtractMaskTest.test_rgba_transparent_pixel_is_zero
- ExtractMaskTest.test_rgba_opaque_pixel_is_255
- ExtractMaskTest.test_rgba_alpha_128_is_255
- ExtractMaskTest.test_rgba_alpha_127_is_zero
- ExtractMaskTest.test_gray_zero_and_255
- ExtractMaskTest.test_gray_127_is_zero
- ExtractMaskTest.test_rgb_white_border_black_field
- ExtractMaskTest.test_rgb_uniform_is_all_255
- ExtractMaskTest.test_shape_dtype_and_only_binary_values

## Hinweis zu Docstring vs. Code

- `extract_mask` im `RGB`-Zweig liefert `alle 255`, sobald der gesamte Rand nur
  eine einzige Farbe hat (`len(vals) <= 1`). Ein rundum reinweisser Rand mit
  schwarzem Innenfeld ergibt daher nicht Rand 0 / Feld 255, sondern komplett 255.
  Der Rand/Feld-Test setzt deshalb einen einzelnen fast-weissen Randpunkt
  (`(255,255,250)`, Abstand 5 <= 30) neben den weissen Rand, damit der
  Mischrand-Zweig (haeufigste Randfarbe = Hintergrund) geprueft wird.
  `test_rgb_uniform_is_all_255` haelt das Ein-Farben-Verhalten fest.
- Die Docstring von `extract_mask` spricht allgemein von "alpha mask"; im
  `LA`-Zweig nutzt der Code Kanal 0 (Helligkeit), nicht den Alphakanal 1.
  Keine Aenderung am Produktionscode.

## Builder-Kommando und Ausgabe

```
./venv/bin/python3 tests/test_apply_chaikin_alpha.py
```

Erwartete Ausgabe (Ende, 16 Tests):

```
----------------------------------------------------------------------
Ran 16 tests in 0.079s

OK
```

(Lokal im Worktree ohne ausgechecktes `venv` mit
`/opt/data/local/comi-hd-repo/venv/bin/python3` gefahren: gleiche Ausgabe.)

## git diff --stat (Code-Diff)

```
 tests/test_apply_chaikin_alpha.py | 137 ++++++++++++++++++++++++++++++++++++++
 1 file changed, 137 insertions(+)
```
