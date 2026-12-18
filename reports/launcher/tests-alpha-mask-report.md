# tests-alpha-mask: Schluesselfarben- und Alpha-Hilfen

## Ergebnis

- Neue Testdatei `tests/test_alpha_mask.py` mit 12 `test_...`-Methoden.
- `setup_wizard/alpha_bleed.py` und uebriger Produktionscode bleiben unveraendert.
- Fixturen sind kleine `numpy`-Arrays, keine Bilddateien, keine neue Abhaengigkeit, kein Netz.

## Tests

`key_colour`:
- `test_green_border_returns_int_triple`
- `test_grey_border_returns_none`
- `test_alpha_uses_only_transparent_border`

`clean_key_mask`:
- `test_replaces_green_key_with_border_colour`
- `test_without_key_colour_is_unchanged`

`flood_fill_border`:
- `test_hole_takes_nearest_visible_neighbour`
- `test_all_holes_false_unchanged`
- `test_all_holes_true_unchanged`

`alpha_up`:
- `test_255_stays_255`
- `test_zero_stays_zero`
- `test_cut_at_128`
- `test_nearest_mode`

## Verifikation

Im Lane-Worktree gibt es kein lokales `venv/`; verwendet wurde der vorhandene gemeinsame
venv. Builder-Kommando im Lane (analog `tests/test_alpha_key.py`):
`venv/bin/python3 tests/test_alpha_mask.py`

Ausgefuehrt:
`/opt/data/local/comi-hd-repo/venv/bin/python3 tests/test_alpha_mask.py`

Ausgabe:

```
............
----------------------------------------------------------------------
Ran 12 tests in 0.135s

OK
```

## git diff --stat

```
 reports/launcher/tests-alpha-mask-report.md |  74 ++++++++++++++++
 tests/test_alpha_mask.py                    | 129 ++++++++++++++++++++++++++++
 2 files changed, 203 insertions(+)
```

## Befund (Docstring vs. Verhalten)

- `key_colour`: Der Docstring erwaehnt `alpha` nicht. Die Implementierung filtert den Rand
  nur dann auf `alpha < 128`, wenn mindestens ein Randpixel durchsichtig ist
  (`if (aborder < 128).any()`). Gibt es keinen durchsichtigen Randpunkt, zaehlen trotz
  uebergebenem `alpha` alle Randpixel. Rueckgabe ist ein `numpy`-Integer-Array
  (`.astype(int)`), kein Python-`tuple`; `.tolist()` liefert Python-`int`-Werte.
- `clean_key_mask`: Der Docstring spricht von "below transparency" und "nearest border
  colour". Tatsaechlich werden alle Pixel innerhalb `d <= distance` zur Schluesselfarbe
  als Loch behandelt, unabhaengig von `alpha`; `flood_fill_border` fuellt aus dem
  naechsten sichtbaren Pixel irgendwo im Bild, nicht zwingend vom Rand. Bei
  `key is None` bleibt `rgb.copy()` unveraendert.
- `flood_fill_border`: Docstring nennt "transparent pixel", die Funktion arbeitet aber auf
  der uebergebenen booleschen `holes`-Maske. `holes` ganz aus oder ganz an liefert
  `rgb.copy()`. Keine Abweichung im getesteten Verhalten.
- `alpha_up`: Schwellwert `soft >= 128` entspricht dem harten 50-Prozent-Schnitt
  (127 -> 0, 128 -> 255); jeder Modus ausser `"nearest"` nutzt bilinear. Keine Abweichung.
