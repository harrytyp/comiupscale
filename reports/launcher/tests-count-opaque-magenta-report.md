# tests-count-opaque-magenta

Neue Testdatei `tests/test_count_opaque_magenta.py` (stdlib `unittest`, `numpy`, `PIL`) fuer
`scripts/count_opaque_magenta.py`. Produktionscode nicht veraendert. Kein Build, keine
Emulation, keine schwere Messung; geprueft wurde nur der leichte unittest-Lauf.

## Testzahl

14 Tests (alle gruen).

## Testnamen

`TestPathsFor`:
- `test_directory_returns_sorted_png_paths`
- `test_single_file_returns_exactly_that_file`
- `test_glob_without_matches_returns_none`
- `test_glob_returns_sorted_matches`

`TestCount`:
- `test_opaque_magenta_pixel_counts_as_one`
- `test_alpha_128_is_not_opaque`
- `test_alpha_129_is_opaque`
- `test_strict_threshold_r_200_is_no_hit`
- `test_strict_threshold_201_151_59_is_hit`
- `test_strict_threshold_g_60_is_no_hit`
- `test_two_by_two_with_one_opaque_magenta_pixel`

`TestMain`:
- `test_temp_directory_output_and_return_zero`
- `test_missing_path_prints_fehlT_on_stderr_and_returns_one`
- `test_top_one_prints_at_most_one_detail_line`

## git diff --stat

```
a0a95505 test: add unittest coverage for count_opaque_magenta
 tests/test_count_opaque_magenta.py | 166 +++++++++++++++++++++++++++++++++++++
 1 file changed, 166 insertions(+)
```

## Builder-Kommando und Ausgabe

Kommando (im Lane-Worktree, Python aus dem Repo-venv):

```
/opt/data/local/comi-hd-repo/venv/bin/python3 tests/test_count_opaque_magenta.py
```

Ausgabe:

```
..............
----------------------------------------------------------------------
Ran 14 tests in 0.043s

OK
```

Im Haupt-Repo-Layout laeuft der Builder-Befehl als:

```
./venv/bin/python3 tests/test_count_opaque_magenta.py
```

## Abgleich Docstring/Code

Keine funktionale Abweichung: Docstring-Kriterium `r > 200`, `b > 150`, `g < 60` und
`Alpha > 128` entspricht den Konstanten und der Implementierung. Zwei Formulierungs-
unschaerfen im Docstring (nicht geaendert): Er nennt in der Ausgabe nur die Summe
deckender Magenta-Pixel, der Code druckt zusaetzlich "Magenta inkl. Teilalpha"; und
"die groessten Dateien" sortiert der Code nach `(opaque, magenta, basename)` absteigend
und begrenzt mit `--top` (Default 12).
