# Testfesthaltung `scripts/compare_upscale_result.py` (`tests/test_compare_upscale_result.py`)

Branch: `tests-compare-upscale-result`
Rolle: coder; `scripts/compare_upscale_result.py` bleibt unveraendert.

## Testzahl und Testnamen

11 neue `def test_...`-Methoden in `tests/test_compare_upscale_result.py` (stdlib
`unittest`, `numpy`, `PIL`):

`CompareUpscaleResultLoadTests`:
1. `test_load_reads_rgba_png_shape_and_dtype`

`CompareUpscaleResultMetricsTests`:
2. `test_visible_metrics_fully_opaque_8x8_keeps_all_64_pixels`
3. `test_visible_metrics_translucent_image_returns_none`
4. `test_visible_metrics_counts_magenta_pixel`
5. `test_visible_metrics_green_60_is_not_magenta`
6. `test_visible_metrics_brightness_jump_has_positive_edge`
7. `test_visible_metrics_solid_image_has_zero_edge_and_detail`
8. `test_visible_metrics_checkerboard_has_positive_detail`

`CompareUpscaleResultMainTests`:
9. `test_main_compares_pair_prints_row_and_writes_sheet`
10. `test_main_empty_news_folder_raises_keine_neuen_texturen`
11. `test_main_mismatched_shapes_raises_keine_vergleichbaren_dateien`

Steuerung: `sys.argv` per `unittest.mock.patch.object`, `stdout` per
`contextlib.redirect_stdout`, alle PNGs und das Pruefblatt unter
`tempfile.TemporaryDirectory()`. Kein Netz, kein `subprocess`.

## Erwartung aus dem Code (Abweichung)

`visible_metrics` beschreibt im Docstring "ohne 3 px Maskenrand"; die 3 Erosionsrunden
laufen aber mit `np.roll` ueber die gesamte Maske und wickeln am Arrayrand. Der
Arrayrand wird dadurch nicht ausgeblendet. Fuer ein voll deckendes 8x8-Bild bleiben
daher alle 64 Pixel sichtbar (`pixels == 64`), wie im Test benannt. Die Abweichung ist
nicht im Produktionscode geaendert worden.

## `git diff --stat`

```
 tests/test_compare_upscale_result.py | 180 +++++++++++++++++++++++++++++++++++
 1 file changed, 180 insertions(+)
```

Bericht `reports/launcher/tests-compare-upscale-result-report.md` kommt zusaetzlich als
neue Datei in den Commit.

## Builder-Kommando und Ausgabe

Kommando:

```
./venv/bin/python3 tests/test_compare_upscale_result.py
```

Vorab im Worktree mit dem vorhandenen Repo-venv
(`/opt/data/local/comi-hd-repo/venv/bin/python3`, da `venv/` im sparsamen Worktree nicht
ausgecheckt ist) gefahren; der Builder prueft mit `./venv/bin/python3`:

```
...........
----------------------------------------------------------------------
Ran 11 tests in 0.051s

OK
```
