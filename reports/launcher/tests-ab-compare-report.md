# Testfesthaltung `harness/ab_compare.py` (`tests/test_ab_compare.py`)

Branch: `tests-ab-compare`
Rolle: coder; `harness/ab_compare.py` bleibt unveraendert.

## Testzahl und Testnamen

18 neue `def test_...`-Methoden in `tests/test_ab_compare.py` (stdlib `unittest`,
`numpy`, `PIL`). Alle Bilddateien und `outdir` liegen unter
`tempfile.TemporaryDirectory()`; kein Netz, kein `subprocess`, `main()` wird nicht
aufgerufen. `harness/` wird fuer den Import in `sys.path` gelegt.

`GrayTests`:
1. `test_gray_weights_on_unit_primaries`
2. `test_gray_full_uint8_primaries_are_not_normalised`
3. `test_gray_preserves_shape_and_returns_float`

`ShiftedTests`:
4. `test_shifted_2x2_by_one_column_wraps`
5. `test_shifted_negative_shift_moves_columns_other_way`
6. `test_shifted_moves_rows_with_wrap`

`SobelTests`:
7. `test_sobel_horizontal_ramp_zero_in_y_and_increasing_in_x`
8. `test_sobel_vertical_ramp_has_zero_border_rows`
9. `test_sobel_flat_image_is_zero`

`DilateTests`:
10. `test_dilate_single_cell_r1_sets_four_neighbours`
11. `test_dilate_single_cell_r2_includes_diagonals`
12. `test_dilate_leaves_input_unchanged`

`BestShiftTests`:
13. `test_best_shift_identical_images_returns_zero_shift`
14. `test_best_shift_recovers_roll_shift`
15. `test_best_shift_independent_random_flat_images_low_quality_zero_shift`
16. `test_best_shift_unrelated_noise_never_returns_shift_below_threshold`

`CompareTests`:
17. `test_compare_row_fields_and_output_files`
18. `test_compare_identical_upscaled_ref_gives_full_ohne_hd`

## Erwartung aus dem Code (Abweichung)

- `gray(a)` normalisiert nicht auf 0..1: es rechnet `0.299*R + 0.587*G + 0.114*B`
  direkt auf den `uint8`-Werten. `[[[255,0,0]]]` ergibt daher `76.245`
  (`255*0.299`), nicht `0.299`. Die Gewichte `0.299`/`0.587`/`0.114` werden mit
  Einheitswerten `1` auf `1e-6` geprueft; die vollen `255`-Primaries halten
  `255*Gewicht` fest. Die Produktion bleibt unveraendert.
- Vorzeichen von `best_shift(a, b)`: fuer `b = np.roll(a, (sy, sx), axis=(0, 1))`
  liefert die Kreuzkorrelation `dx == -sx` und `dy == -sy` (Rueckgabe ist die
  Verschiebung des zweiten Bildes relativ zum ersten, entgegengesetzt zum
  `np.roll`-Shift des zweiten Bildes). Der Test verschiebt das Muster per
  `np.roll(pattern, (2, 3), axis=(0, 1))` (also `dy=2`, `dx=3`) und ruft
  `best_shift(moved, pattern)` auf; Ergebnis ist `dx == 3`, `dy == 2` bei
  `guete > 1.05`.
- Docstring vs. Code in `best_shift`: der Docstring nennt die Guete als
  Spitzenwert im Verhaeltnis zum "Mittel der Umgebung" und Werte nahe 1 als
  "nichts gemeinsam". Der Code bildet dagegen `peak / median(|cc|) + 1e-9` ueber
  die gesamte Korrelationsflaeche und verwirft erst bei `quality < 1.05`.
  Unabhaengige weisse Zufallsbilder (32x32) liefern damit Gueten um 4-6 und
  einen Zufallsversatz, nicht die Nullverschiebung. Die Low-Quality-Verzweigung
  wird deshalb mit zwei unabhaengigen Zufallsbildern mit je konstanter
  Zufallsfarbe ausgeloest (nach Mittelwertabzug ist die Korrelation null):
  `(0, 0, 0.0)`, also `< 1.05`. Ein zusaetzlicher Test prueft die Code-Invariante,
  dass ein Ergebnis nur dann `quality < 1.05` haben darf, wenn `(dx, dy) == (0, 0)`.
- `sobel` laesst in der Gradientenrichtung nur die jeweiligen Randspalten bzw.
  -zeilen null: bei horizontalem Verlauf sind Spalte 0 und letzte Spalte null,
  die oberste/unterste Zeile tragen aber den `gx`-Wert; bei vertikalem Verlauf
  sind Zeile 0 und letzte Zeile null.
- `compare` mit identischer, per NEAREST vergroesserter Referenz (32x32 -> 64x64)
  ergibt `versatz == "(0,0)"`, `ohne_hd == "100.0"`, `kanten == "0.0"`,
  `farbe == "0.0"`, `faktor == 2`; `ref`/`hd` sind `"32x32"`/`"64x64"` und
  `<name>_ab.png` (132x64) sowie `<name>_diff.png` (64x64) werden angelegt.

## `git diff --stat`

```
 tests/test_ab_compare.py | 236 +++++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 236 insertions(+)
```

Der Bericht `reports/launcher/tests-ab-compare-report.md` kommt zusaetzlich als
neue Datei in den Commit (nicht in der obigen Testdatei-Statistik enthalten).

## Builder-Kommando und Ausgabe

Kommando:

```
./venv/bin/python3 tests/test_ab_compare.py
```

Ausgabe (hier mit `/opt/data/local/comi-hd-repo/venv/bin/python3` geprueft, da
`venv/` im sparsamen Worktree nicht ausgecheckt ist; der Builder faehrt das
Kommando mit `./venv/bin/python3`):

```
..................
----------------------------------------------------------------------
Ran 18 tests in 0.262s

OK
```
