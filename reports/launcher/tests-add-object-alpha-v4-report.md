# tests-add-object-alpha-v4

Der Bericht haelt die neue Testdatei `tests/test_add_object_alpha_v4.py` (stdlib `unittest`,
`numpy`, `PIL`, `tempfile`) fuer `scripts/add_object_alpha_v4.py` fest. Produktionscode nicht
veraendert. Kein Build, keine Emulation, keine schwere Messung; geprueft wurde nur der leichte
unittest-Lauf mit synthetischen Temp-PNGs. Keine Score-Zahl bewegt (COMI 12 offene Issues /
982 HD-Objekte / 0 fehlende State-Dateien unveraendert).

## Testzahl

11 Tests (alle gruen, `Ran 11 tests ... OK`).

## Testnamen

`TestProcess`:
- `test_missing_hd_path_returns_false` — fehlendes `hd_path` -> `False`, keine Datei angelegt
- `test_rgb_source_returns_false_and_leaves_hd_unchanged` — RGB-Quelle -> `False`, HD bleibt RGB
- `test_palette_border_background_alpha_and_hd_rgb` — Palettenbild mit Rand-Index 255 und
  Mittel-Index 7 auf 4x4-RGB-HD -> `True`, RGBA in HD-Groesse, Mitte Alpha 255, Ecken Alpha 0,
  RGB der HD-Datei an deckenden Stellen unveraendert
- `test_all_background_palette_gives_zero_alpha_everywhere` — 2x2 ganz Index 255 auf 4x4-HD ->
  `True`, Alpha ueberall 0, RGB unveraendert
- `test_mask_is_scaled_up_to_hd_size` — 2x2-Palettenbild auf 4x4-HD -> RGBA, Maske skaliert
  (deckender Quellpixel oben links, transparente Ecke)

`TestProcessDir`:
- `test_missing_src_dir_returns_zero_and_creates_nothing` — fehlender Quellordner -> `0`, kein
  Zielordner angelegt
- `test_two_pngs_counted_and_text_file_ignored` — zwei PNGs plus Textdatei -> `2`, Textdatei
  ignoriert, Ergebnis-RGBA
- `test_png_without_hd_counterpart_is_not_counted` — zwei PNGs, nur eins mit HD -> `1`, keine
  neue HD-Datei
- `test_creates_missing_hd_dir` — fehlendes Zielverzeichnis wird angelegt
- `test_overwrites_existing_hd_file_in_place_as_rgba` — bestehende HD-Datei wird in-place
  ueberschrieben (gleiche Inode), danach RGBA
- `test_rgb_source_png_is_not_counted` — RGB-Quelle wird nicht gezaehlt, HD bleibt unveraendert

## Abweichungen / Hinweise

- Der Auftrag nennt ein `2x2`-P-Quellbild mit Rand 255 und Mitte 7. Bei 2x2 sind alle vier Pixel
  Rand, ein Mittelpixel existiert nicht; ein solches Bild kann Rand-255-Mehrheit und Mittel-7
  nicht gleichzeitig tragen. Der Test nutzt deshalb ein 4x4-P-Quellbild mit 1px-Rand 255 und
  2x2-Mitte 7 gegen ein 4x4-RGB-HD-Bild; zusaetzlich deckt `test_mask_is_scaled_up_to_hd_size`
  den 2x2->4x4-Skalierungsfall ab.
- Docstring `:3-5` behauptet Gaussian Blur fuer Anti-Aliasing; der Code nutzt nur
  `PIL.Image.resize(..., Image.LANCZOS)` auf der Binaermaske, keinen `ImageFilter.GaussianBlur`.
  Produktionscode bleibt unveraendert.
- Der Import von `add_object_alpha_v4` fuehrt die drei `print`-Zeilen aus (`Objects: 0 converted`,
  `Layers: 0 converted`, `Done`), weil die relativen Pfade im Arbeitsbaum nicht existieren; es
  entstehen keine Dateien. Die Tests arbeiten ausschliesslich in `tempfile.TemporaryDirectory()`
  und wechseln das Arbeitsverzeichnis nicht.
- Der Lauf erzeugte `ResourceWarning`s, weil `add_object_alpha_v4.py` geoeffnete Bilder nicht
  schliesst; die Tests sind trotzdem gruen (`OK`).

## git diff --stat

Test-Commit:

```
 tests/test_add_object_alpha_v4.py | 201 ++++++++++++++++++++++++++++++++++++++
 1 file changed, 201 insertions(+)
```

## Builder-Kommando und Ausgabe

Kommando im Worktree (der Worktree hat kein `venv/`, daher das vorhandene venv des Haupt-Repos):

```
/opt/data/local/comi-hd-repo/venv/bin/python3 tests/test_add_object_alpha_v4.py
```

Ausgabe:

```
Objects: 0 converted
Layers: 0 converted
Done
...........
----------------------------------------------------------------------
Ran 11 tests in 0.149s

OK
```

Erwartetes Builder-Kommando im vollstaendigen Checkout:

```
./venv/bin/python3 tests/test_add_object_alpha_v4.py
```
