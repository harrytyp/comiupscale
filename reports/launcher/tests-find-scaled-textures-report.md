# tests-find-scaled-textures

Ziel: `scripts/find_scaled_textures.py` (`anteil`) mit stdlib-`unittest` festhalten.

## Ergebnis

- Neue Testdatei: `tests/test_find_scaled_textures.py`
- Produktionscode `scripts/find_scaled_textures.py`: unveraendert
- 12 neue `def test_...`-Methoden, alle gruen (`Ran 12 tests`, `OK`)
- Kein Netz, kein `subprocess`, kein `main()`, keine echten HD-/1x-Ordner
  (Temp-Bilder unter `/opt/data/cache/scratch`)

## Testnamen

1. `test_alpha_zero_is_ignored_for_transparent_pixel`
2. `test_colour_still_counts_despite_alpha_zero`
3. `test_completely_different_colour_is_zero`
4. `test_deviation_of_exactly_four_still_counts`
5. `test_deviation_of_five_is_not_equal`
6. `test_exact_fourfold_match_is_one`
7. `test_float_not_int_for_matching_size`
8. `test_hd_seven_by_eight_returns_none`
9. `test_onex_three_by_three_is_not_fourfold_returns_none`
10. `test_result_stays_in_unit_interval`
11. `test_rgba_alpha_zero_next_to_opaque_pixel`
12. `test_single_pixel_source_with_4x4_hd_works`

## Hinweis Docstring vs. Code

Der Modul-Docstring beschreibt "das HD-Bild auf 1x ausgeduennt (jedes 4. Pixel)
ist wieder die Quelle" und "weicht ab" ohne Toleranz. Der Code vergroessert
stattdessen die 1x-Quelle per `np.repeat` 4x und vergleicht die drei RGB-Kanaele
mit Toleranz `<= 4` inklusive. Beide Tests `..._four_still_counts` und
`..._five_is_not_equal` legen genau diese Grenze fest. Produktionscode bewusst
nicht geaendert.

## Builder

Kommando (im Lane-Worktree):

```
./venv/bin/python3 tests/test_find_scaled_textures.py
```

Ausgabe im Lane-Worktree lag mit dem Python des Haupt-Repos vor
(`/opt/data/local/comi-hd-repo/venv/bin/python3`, da `./venv` im frischen
Worktree nicht ausgecheckt ist):

```
test_alpha_zero_is_ignored_for_transparent_pixel (__main__.AnteilTest.test_alpha_zero_is_ignored_for_transparent_pixel) ... ok
test_colour_still_counts_despite_alpha_zero (__main__.AnteilTest.test_colour_still_counts_despite_alpha_zero) ... ok
test_completely_different_colour_is_zero (__main__.AnteilTest.test_completely_different_colour_is_zero) ... ok
test_deviation_of_exactly_four_still_counts (__main__.AnteilTest.test_deviation_of_exactly_four_still_counts) ... ok
test_deviation_of_five_is_not_equal (__main__.AnteilTest.test_deviation_of_five_is_not_equal) ... ok
test_exact_fourfold_match_is_one (__main__.AnteilTest.test_exact_fourfold_match_is_one) ... ok
test_float_not_int_for_matching_size (__main__.AnteilTest.test_float_not_int_for_matching_size) ... ok
test_hd_seven_by_eight_returns_none (__main__.AnteilTest.test_hd_seven_by_eight_returns_none) ... ok
test_onex_three_by_three_is_not_fourfold_returns_none (__main__.AnteilTest.test_onex_three_by_three_is_not_fourfold_returns_none) ... ok
test_result_stays_in_unit_interval (__main__.AnteilTest.test_result_stays_in_unit_interval) ... ok
test_rgba_alpha_zero_next_to_opaque_pixel (__main__.AnteilTest.test_rgba_alpha_zero_next_to_opaque_pixel) ... ok
test_single_pixel_source_with_4x4_hd_works (__main__.AnteilTest.test_single_pixel_source_with_4x4_hd_works) ... ok

----------------------------------------------------------------------
Ran 12 tests in 0.048s

OK
```

## git diff --stat (gegen `origin/main`)

```
 reports/launcher/tests-find-scaled-textures-report.md |  74 +++++++++++
 tests/test_find_scaled_textures.py                    | 146 +++++++++++++++++++++
```
