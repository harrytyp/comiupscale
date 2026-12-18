# Testfesthaltung `scripts/fix_mask_alpha.py` (`tests/test_fix_mask_alpha.py`)

Branch: `tests-fix-mask-alpha`
Rolle: coder; `scripts/fix_mask_alpha.py` bleibt unveraendert.

## Testzahl und Testnamen

16 neue `def test_...`-Methoden in `tests/test_fix_mask_alpha.py` (stdlib `unittest`,
`numpy`, synthetische Arrays, Temp-ZIP unter `tempfile.TemporaryDirectory()`):

`StripRoomTests`:
1. `test_strip_room_removes_four_digit_room_prefix`
2. `test_strip_room_requires_exactly_four_digits`
3. `test_strip_room_keeps_bare_four_digits`

`DilateTests`:
4. `test_dilate_radius_one_gives_center_plus_orthogonal_neighbours`
5. `test_dilate_radius_two_grows_further`
6. `test_dilate_empty_mask_stays_empty`
7. `test_dilate_radius_zero_leaves_mask_unchanged`
8. `test_dilate_wraps_at_column_and_row_edges`

`FillFromNeighboursTests`:
9. `test_fill_from_neighbours_center_takes_surrounding_color`
10. `test_fill_from_neighbours_known_excludes_other_colors`
11. `test_fill_from_neighbours_empty_hole_returns_input`
12. `test_fill_from_neighbours_hole_without_source_stays_unchanged`

`SourceBytesTests`:
13. `test_source_bytes_zip_finds_alternate_room_prefix_under_0000`
14. `test_source_bytes_zip_finds_unprefixed_name_under_objects`
15. `test_source_bytes_zip_fallback_word_finds_deviating_prefix`
16. `test_source_bytes_zip_missing_entry_returns_none`

Abgedeckt: `_strip_room` (nur genau vier Ziffern, blanke vier Ziffern bleiben),
`dilate` (Kreuz bei Radius 1 = 5 True, Radius 2 waechst auf 13, leere Maske, Radius 0,
Torus-Randwicklung Spalte 0 -> Spalte 4 und Zeile 0 -> Zeile 4),
`fill_from_neighbours` (Mittelwert der Nachbarn, `known` schliesst andere Farbe aus,
leeres Loch gibt `rgb` selbst zurueck, Loch ohne Quelle unveraendert),
`source_bytes` (ZIP-Suchreihenfolge inkl. Name mit abweichendem Raumprefix, Fallback
ueber `namelist()`, `None` bei fehlender Datei). `process` und `main` sind nicht
getestet (brauchen echte Assets). Kein Netz, kein `subprocess`, keine Dateien aus
`hd/` oder `release/`.

Steuerung: `scripts/` wird in `sys.path` gelegt; `from fix_mask_alpha import ...`
startet nichts (`main()` nur unter `__main__`). Import benoetigt `numpy` und `PIL`
(uber `mask_index`), beide im Repo-venv vorhanden.

## Abweichung zwischen Docstring und Code

Im nicht getesteten `process`/Modulkopf weicht der Docstring vom Code ab (nicht
angefasst, nur berichtet):

- Modul-Docstring `:11` verspricht "Maske auf HD-Groesse skalieren (bilinear, weiche
  Kante)"; der Code nutzt `Image.Resampling.NEAREST` (`:184`) und begruendet das mit
  binaerer Spielmaske (`:173-174`).
- Modul-Docstring `:16-17` nennt eine "auf 1 px gedilatete Maskenflaeche" als
  Pruefbereich; der Code verwendet `band_px = 4` bei `extra_indices`, sonst `2`
  (`:208`).

Die getesteten reinen Funktionen halten sich an ihre Docstrings/Kommentare.

## `git diff --stat`

```
 tests/test_fix_mask_alpha.py | 152 ++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 152 insertions(+)
```

Bericht `reports/launcher/tests-fix-mask-alpha-report.md` kommt zusaetzlich als neue
Datei in den Commit.

## Builder-Kommando und Ausgabe

Kommando:

```
./venv/bin/python3 tests/test_fix_mask_alpha.py
```

Beobachtete Ausgabe (hier mit `/opt/data/local/comi-hd-repo/venv/bin/python3`
geprueft, weil `venv/` im sparsamen Worktree nicht ausgecheckt ist; der Builder faehrt
das Kommando mit `./venv/bin/python3`):

```
................
----------------------------------------------------------------------
Ran 16 tests in 0.010s

OK
```
