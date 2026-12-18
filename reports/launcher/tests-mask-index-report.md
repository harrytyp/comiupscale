# tests-mask-index: Bericht

Branch: `tests-mask-index` (Basis `main`)

## Testdatei

`tests/test_mask_index.py` mit stdlib `unittest`, 10 `def test_...`-Methoden,
kein Netz, kein `subprocess`, keine Dateien. `scripts/mask_index.py` bleibt unveraendert.
Palettenbilder werden nur mit `PIL.Image.new("P", ...)`, `putpalette` und Pixelzugriff
ueber `load()` gebaut.

Testnamen:

- `MaskIndexTest.test_magenta_palette_entries_finds_magenta_and_respects_boundaries`
- `MaskIndexTest.test_border_pixels_3x3_returns_duplicated_corners_and_edges`
- `MaskIndexTest.test_mask_index_magenta_255_on_border_returns_255`
- `MaskIndexTest.test_mask_index_extra_index_39_on_border_returns_39`
- `MaskIndexTest.test_mask_index_border_share_below_threshold_returns_none`
- `MaskIndexTest.test_mask_index_magenta_only_inside_returns_none`
- `MaskIndexTest.test_mask_index_rgb_image_returns_none`
- `MaskIndexTest.test_mask_index_palette_image_without_palette_returns_none`
- `MaskIndexTest.test_mask_index_higher_border_share_wins`
- `MaskIndexTest.test_mask_index_border_share_at_threshold_is_accepted`

## git diff --stat (Testcommit `09b6effe`)

```
 tests/test_mask_index.py | 166 +++++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 166 insertions(+)
```

## Hinweis Docstring/Kommentar vs. Code

Der Kommentar in `scripts/mask_index.py:64` spricht von der "groesste[n]
zusammenhaengende[n] Magentaflaeche", der Code entscheidet aber tatsaechlich nach dem
hoeheren `border_share` (`:65`), nicht nach der Flaechengroesse. Der Test
`test_mask_index_higher_border_share_wins` haelt genau dieses Verhalten fest. Am
Produktionscode wurde nichts geaendert.

## Builder-Pruefung

Kommando:

```
./venv/bin/python3 tests/test_mask_index.py
```

Erwartete Ausgabe: `OK` mit mindestens 8 Tests (10 Tests). Vorab mit der Repo-venv
(`/opt/data/local/comi-hd-repo/venv/bin/python3 tests/test_mask_index.py -v`)
gegengeprueft:

```
test_border_pixels_3x3_returns_duplicated_corners_and_edges ... ok
test_magenta_palette_entries_finds_magenta_and_respects_boundaries ... ok
test_mask_index_border_share_at_threshold_is_accepted ... ok
test_mask_index_border_share_below_threshold_returns_none ... ok
test_mask_index_extra_index_39_on_border_returns_39 ... ok
test_mask_index_higher_border_share_wins ... ok
test_mask_index_magenta_255_on_border_returns_255 ... ok
test_mask_index_magenta_only_inside_returns_none ... ok
test_mask_index_palette_image_without_palette_returns_none ... ok
test_mask_index_rgb_image_returns_none ... ok

----------------------------------------------------------------------
Ran 10 tests in 0.099s

OK
```
