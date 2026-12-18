# tests-mask-detect: unittest fuer scripts/mask_detect.py

Datum: 2026-12-18
Rolle: coder
Branch: `tests-mask-detect`

## Ergebnis

- Neue Testdatei: `tests/test_mask_detect.py` (stdlib `unittest`, `numpy`, `PIL`).
- Testzahl: **14** `def test_...`-Methoden.
- `scripts/mask_detect.py` unveraendert, keine Produktions- oder Score-Aenderung.
- Keine Abweichung zwischen Docstring und Code festgestellt.
- Kein Netz, kein `subprocess`, kein Dateisystemzugriff in der Testdatei.

## Testnamen

1. `test_dominant_border_index_uniform_all_seven`
2. `test_dominant_border_index_mixed_border_returns_none`
3. `test_dominant_border_index_small_area_island_returns_none`
4. `test_dominant_border_index_custom_border_min_shifts_threshold`
5. `test_colour_is_mask_like_accepts_known_mask_colours`
6. `test_colour_is_mask_like_tolerance_boundary`
7. `test_colour_is_mask_like_rejects_beyond_tolerance`
8. `test_colour_is_mask_like_rejects_logo_blue`
9. `test_colour_is_mask_like_rejects_none`
10. `test_room_mask_index_requires_vote_share`
11. `test_room_mask_index_accepts_lower_vote_share_with_palette`
12. `test_room_mask_index_uses_first_image_palette_when_none`
13. `test_room_mask_index_rejects_unsuitable_palette_colour`
14. `test_room_mask_index_without_votes_returns_zero`

## git diff --stat

```
 tests/test_mask_detect.py | 166 ++++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 166 insertions(+)
```

## Builder-Kommando und Ausgabe

Kommando (im Lane-Worktree):

```
./venv/bin/python3 tests/test_mask_detect.py
```

Erwartete/erhaltene Ausgabe (alle 14 Tests gruen):

```
Ran 14 tests in 0.066s

OK
```

Hinweis: Im frisch angelegten Worktree fehlt `./venv` (sparse/Arbeitbaum), daher wurde zur
Kontrolle der Interpreter des Haupt-Repos genutzt:
`/opt/data/local/comi-hd-repo/venv/bin/python3 tests/test_mask_detect.py`.
Der Builder fuehrt das Kommando mit dem vorgesehenen Repo-venv erneut aus.
