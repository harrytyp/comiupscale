# tests-check-trns-mask

## Ergebnis

- Neue Datei: `tests/test_check_trns_mask.py`
- Testzahl: 15 `def test_...`-Methoden, alle gruen (`OK`)
- Produktionscode `scripts/check_trns_mask.py`: unveraendert
- Test-Commit: `bba3e3e8` (`test: add unittest coverage for check_trns_mask`)
- Kein Build, keine Emulation, keine schwere Messung ausgefuehrt; die 15 Unittests laufen in ca. 0,02 s.

## Testnamen

1. `test_open_game_resource_receives_comi_la0_path`
2. `test_trns_255_prints_transparency_and_palette_color`
3. `test_missing_trns_prints_none_and_minus_one_share`
4. `test_trns_with_empty_palette_prints_na`
5. `test_trns_with_none_palette_prints_na`
6. `test_default_selection_skips_unlisted_room`
7. `test_explicit_room_argument_includes_unlisted_room`
8. `test_only_first_four_objects_are_printed`
9. `test_share_75_percent_for_three_of_four_pixels`
10. `test_share_zero_percent_without_trns_pixels`
11. `test_border_majority_index_is_reported`
12. `test_no_matching_room_prints_missing_message_with_wanted_list`
13. `test_no_matching_room_prints_custom_wanted_list`
14. `test_main_always_returns_none`
15. `test_room_without_gid_defaults_to_zero`

Die Tests patchen `open_game_resource`, `get_rooms`, `read_room_settings` und
`read_objects` auf dem Modul `check_trns_mask`, setzen `sys.argv` per
`unittest.mock.patch.object(sys, 'argv', ...)` und sammeln stdout ueber
`contextlib.redirect_stdout`. Es werden keine echten Spieldateien gelesen;
`sputm`/`preset` werden nur durch den Import des Skripts geladen.

## git diff --stat

Test-Commit `bba3e3e8`:

```
 tests/test_check_trns_mask.py | 237 ++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 237 insertions(+)
```

## Builder-Kommando und Ausgabe

Kommando (aus dem Lane-Worktree, venv des Hauptrepos):

```
/opt/data/local/comi-hd-repo/venv/bin/python3 tests/test_check_trns_mask.py
```

Ausgabe:

```
...............
----------------------------------------------------------------------
Ran 15 tests in 0.019s

OK
```

Falls der Builder das Lane-venv nutzt, ist das Kommando
`./venv/bin/python3 tests/test_check_trns_mask.py`; erwartet wird `OK` mit
mindestens 15 Tests.

## Hinweis Docstring/Code

Der Docstring nennt nur die Nutzung `PYTHONPATH=tools python3
scripts/check_trns_mask.py <GAME_DIR> [room ...]`. Der Code ergaenzt
`sys.path.insert(0, "tools")`, verwendet ohne Raumargumente die Default-Liste
`[1, 3, 22, 28]`, druckt hoechstens 4 Objekte je Raum und setzt bei fehlendem
TRNS-Index `share = -1.0`. Das ist kein Widerspruch zum Docstring, wird dort
aber nicht beschrieben; der Produktionscode wurde nicht angefasst.
