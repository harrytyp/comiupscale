# tests-add-object-alpha-v7 Report

Stand: 2026-12-18. Neue Testdatei `tests/test_add_object_alpha_v7.py` (Commit `e031e2a9`),
Produktionscode `scripts/add_object_alpha_v7.py` unveraendert.

## Ergebnis

- Testzahl: 21 `def test_...`-Methoden, alle gruen (`OK`).
- Kein Build, keine Emulation, keine Messung gelaufen; nur der unittest-Lauf.

## Testnamen

- `test_sat_pixel_141_50_121_is_true`
- `test_sat_red_boundary_140_is_false`
- `test_sat_green_boundary_100_is_false`
- `test_sat_blue_boundary_120_is_false`
- `test_real_pink_250_154_207_alone_is_false`
- `test_blend_only_colour_is_true_within_radius_of_sat`
- `test_blend_only_colour_alone_is_false`
- `test_pixel_200_80_180_satisfies_sat_thresholds`
- `test_radius_one_dilates_center_to_cross`
- `test_radius_zero_returns_unchanged_copy`
- `test_does_not_modify_input`
- `test_missing_path_returns_none`
- `test_palette_border_majority_255_is_background`
- `test_rgba_source_uses_alpha_threshold`
- `test_rgb_source_marks_sat_magenta_transparent`
- `test_result_shape_matches_requested_size`
- `test_dry_run_reports_and_leaves_file_byte_identical`
- `test_report_contains_expected_keys`
- `test_apply_true_writes_and_removes_magenta_alpha`
- `test_image_without_magenta_is_sauber`
- `test_palette_source_sets_src_mask_and_center_keeps_alpha`

## Abweichungen gegen die Auftragsbeschreibung (nur beobachtet, Code nicht geaendert)

1. `(200, 80, 180)` ist im Code bereits sattes Maskenmagenta: `r=200 > 140`,
   `b=180 > 120`, `g=80 < 100`, also `sat=True` und `magenta_mask` liefert auch ohne
   Nachbarschaft `True`. Der Auftrag erwartete `False` fuer das reine Array. Die Tests
   halten das tatsaechliche Verhalten fest (`test_pixel_200_80_180_satisfies_sat_thresholds`);
   die Blend-Rand-Regel wird zusaetzlich mit dem echten blend-only-Ton `(140, 100, 135)` geprueft.
2. `_near` mit `radius=1` liefert einen Kreuz-Nachbarn (Mitte plus 4 orthogonal Nachbarn = 5 True),
   nicht eine volle 3x3-Flaeche (9), weil je Runde nur `roll(±1, Achse 0/1)` ohne Diagonalen
   verwendet wird. Test entsprechend `test_radius_one_dilates_center_to_cross` (Summe 5).

## git diff --stat (Testdatei-Commit)

```
 tests/test_add_object_alpha_v7.py | 275 ++++++++++++++++++++++++++++++++++++++
 1 file changed, 275 insertions(+)
```

## Builder-Kommando und Ausgabe

Im Worktree gibt es kein lokales `venv/`; der Lauf erfolgte mit dem vorhandenen venv des
Haupt-Repos (gleiche Pakete numpy 2.4.6 / Pillow 12.3.0):

```
/opt/data/local/comi-hd-repo/venv/bin/python3 tests/test_add_object_alpha_v7.py
```

Ausgabe:

```
.....................
----------------------------------------------------------------------
Ran 21 tests in 0.089s

OK
```

Builder-Gegenpruefung im Repo-Root mit `./venv/bin/python3 tests/test_add_object_alpha_v7.py`
soll dieselbe Ausgabe (`OK`, 21 Tests) liefern. Es werden ausschliesslich synthetische Arrays
und Temp-PNGs unter `tempfile.TemporaryDirectory()` verwendet; `main` wird nicht aufgerufen.
