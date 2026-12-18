# tests-dump-dobj

Neue Testdatei `tests/test_dump_dobj.py` (stdlib `unittest`, `unittest.mock`,
`contextlib.redirect_stdout`) fuer `scripts/dump_dobj.py`. Produktionscode nicht veraendert.
Kein Build, keine Emulation, keine schwere Messung; nur der leichte unittest-Lauf mit Attrappen.
Keine Score-Zahl bewegt (COMI 12 offene Issues / 982 HD-Objekte / 0 fehlende State-Dateien
unveraendert).

## Testzahl

17 Tests (`def test_...`), alle gruen (`Ran 17 tests ... OK`).

## Testnamen

`TestFindDobj` (11 Tests, `find_dobj` direkt mit Attrappen):
- `test_matches_uppercase_dobj_tag` — `tag='DOBJ'`, `data() == b'x'` -> `b'x'`
- `test_matches_lowercase_dobj_tag` — `tag='dobj'` trifft ebenfalls
- `test_matches_tag_endswith_dobj_without_separator` — `tag='FOOB_OBJDOBJ'` via `endswith('DOBJ')`
- `test_non_string_tag_uses_attribs_name` — `tag=123`, `attribs={'name': 'DOBJ'}` trifft
- `test_matching_tag_without_data_is_skipped_for_child` — passender Tag mit `data() is None`
  wird verworfen, Kind liefert Treffer
- `test_matching_tag_without_data_is_skipped_for_next_element` — passender Tag mit
  `data() is None` wird verworfen, naechstes Element liefert Treffer
- `test_nested_children_are_searched_recursively` — verschachtelte Kinder rekursiv gefunden
- `test_returns_none_without_match` — Liste ohne Treffer -> `None`
- `test_returns_none_for_empty_list` — leere Liste -> `None`
- `test_object_without_tag_or_children_is_skipped` — `object()` (ohne `tag`/`children`) -> `None`
- `test_object_without_tag_or_children_does_not_block_later_match` — `object()` wird
  uebersprungen, spaeteres Treffer-Element wird gefunden

`TestMain` (6 Tests, gepatcht: `sys.argv`, `load_resource`, `find_dobj_in_elements`,
`read_dobj_v8`, `paths.GAME_DIR`; Ausgabe per `contextlib.redirect_stdout`):
- `test_missing_dobj_prints_message_and_returns_one` — `None` -> Rueckgabe `1`, Ausgabe
  `DOBJ nicht gefunden`, `load_resource` mit `<GAME_DIR>/COMI.LA0`, `read_dobj_v8` nicht gerufen
- `test_empty_dobj_prints_zero_header_and_returns_zero` — `return []` -> `0`, Kopf
  `# DOBJ-Eintraege gesamt: 0`, keine Eintragszeilen
- `test_two_entries_without_filter_print_both_rows` — zwei Eintraege ohne Filter -> Kopf `2`,
  zwei formatierte Zeilen
- `test_room_argument_filters_by_room` — `sys.argv = ['dump_dobj.py', '15']` zeigt nur
  Eintraege mit `room == 15`, Kopf bleibt `2`
- `test_obj_argument_filters_by_object_id` — `sys.argv = ['dump_dobj.py', '--obj', '398']`
  zeigt nur `obj_id == 398`, Kopf bleibt `2`
- `test_filter_with_empty_selection_prints_header_only` — Filter mit leerer Auswahl -> nur Kopf
  `2`, Rueckgabe `0`

Kein Test greift auf `release/linux/game/` oder echte `tools/`-Daten zu. `paths.GAME_DIR` wird
per `mock.patch.object(dump_dobj.paths, ...)` auf ein `tempfile.TemporaryDirectory()` gesetzt
und automatisch zurueckgesetzt. `scripts/` wird vor dem Import in `sys.path` gelegt; der Import
von `dump_dobj` startet wegen des `__main__`-Guards nichts.

## Abweichungen / Hinweise

- Auftrag/Ausgangslage beschreibt `main()` mit `find_dobj(game.index)`. Im tatsaechlichen
  `scripts/dump_dobj.py` (Zeile 56) ruft `main()` jedoch `find_dobj_in_elements(game.index)`
  auf; `find_dobj` (Zeile 27-43) wird innerhalb des Skripts von `main()` nicht verwendet,
  sondern separat direkt getestet. Die Main-Tests patchen daher `dump_dobj.find_dobj_in_elements`
  (das tatsaechlich genutzte Modulattribut).
- `build_object_map.py` hat eine eigene, von `find_dobj` unabhaengige Suche
  (`find_dobj_in_elements`); beide werden hier getrennt geprueft.

## git diff --stat

Test-Datei:

```
 tests/test_dump_dobj.py | 183 ++++++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 183 insertions(+)
```

## Builder-Kommando und Ausgabe

Im Worktree ist kein `venv/` ausgecheckt; der leichte Lauf wurde mit
`/opt/data/local/comi-hd-repo/venv/bin/python3` (Python 3.13.5) gefahren:

```
$ /opt/data/local/comi-hd-repo/venv/bin/python3 tests/test_dump_dobj.py
.................
----------------------------------------------------------------------
Ran 17 tests in 0.010s

OK
```

Aus dem gebauten Lane-Verzeichnis entsprechend:

```
$ ./venv/bin/python3 tests/test_dump_dobj.py
```

Erwartet: `Ran 17 tests ... OK`, Rueckgabe `0`.
