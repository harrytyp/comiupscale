# tests-build-object-map

Neue Testdatei `tests/test_build_object_map.py` (stdlib `unittest`, `unittest.mock`,
`tempfile`) fuer `scripts/build_object_map.py`. Produktionscode nicht veraendert. Kein Build,
kein `cargo`, keine Emulation, keine schwere Messung; geprueft wurde nur der leichte
unittest-Lauf mit Attrappen und synthetischen Temp-Dateien. Keine Score-Zahl bewegt
(COMI 12 offene Issues / 982 HD-Objekte / 0 fehlende State-Dateien unveraendert).

## Testzahl

16 Tests (alle gruen, `Ran 16 tests ... OK`).

## Testnamen

`TestFindDobjInElements` (Fake-`Element` mit `tag`/`data`/`children()` per `mock.patch` auf
`build_object_map.Element`):
- `test_flat_list_with_dobj_element_returns_data`
- `test_nested_child_in_children_is_found`
- `test_list_returns_first_dobj_hit`
- `test_tuple_returns_first_dobj_hit`
- `test_none_and_scalars_return_none`
- `test_empty_list_and_empty_tuple_return_none`
- `test_other_tag_without_children_returns_none`

`TestBuildMaps` (nur Temp-Ordner unter `tempfile.TemporaryDirectory()`; `paths.GAME_DIR`,
`ASSETS_EXTRACTED`, `CONFIG_DIR`, `NUTCRACKER_SRC` gepatcht und im `tearDown`
zurueckgesetzt, ebenso `sys.path`; `load_resource`, `find_dobj_in_elements`, `read_dobj_v8`
per `mock.patch` ersetzt, kein Zugriff auf echte `game/`, `assets/` oder `config/`-Pfade):
- `test_missing_game_file_exits_1_with_error` — `SystemExit(1)` und
  `ERROR: Game file not found`, `load_resource` nicht aufgerufen
- `test_missing_dobj_exits_1_with_error` — `SystemExit(1)` und
  `ERROR: DOBJ not found in game index`, `read_dobj_v8` nicht aufgerufen
- `test_objects_png_lands_in_room_state_files` — `0003_soggy-paper-cone-icon_0000.png`
  landet unter `state_files["0"]`
- `test_objects_layers_png_lands_in_layer_files` — `objects_layers/`-Datei landet unter
  `layer_files`, `state_files` bleibt leer
- `test_unknown_name_is_counted_and_omitted` — unbekannter Name erhoeht `missed_in_dobj`,
  fehlt in `object_map.json`, Ausgabe `Skipped 1 entries not in DOBJ (1 unique names)`
- `test_dobj_entry_without_png_is_present_without_files` — DOBJ-Eintrag ohne PNG ist in JSON
  enthalten, mit leerem `state_files`/`layer_files`
- `test_txt_file_is_ignored` — `.txt` wird nicht als Objekt gezaehlt
- `test_object_map_json_uses_string_keys` — Objekt-, Raum- und State-Schluessel sind Strings
- `test_invalid_png_name_parts_are_ignored` — nicht-int State/Room und fehlender Unterstrich
  werden uebersprungen

## Abweichungen / Hinweise

- Raum-Schluessel in `object_map.json`: Der Code schreibt `str(room_id)` (`:153`) bzw.
  `str(room)` (`:175`), aus `0003_...` also den Schluessel `"3"`, nicht `"0003"`. Die Tests
  halten das tatsaechliche Verhalten fest (`rooms["3"]`); die Vorgabe nannte den
  `"0003"`-Room, was nur dem Dateinamen-Praefix entspricht.
- DOBJ-Eintrag ohne PNG: Der zweite Durchlauf `:171-179` legt fuer jeden DOBJ-Eintrag einen
  Raum-Schluessel mit `states=[state]` und leeren `state_files`/`layer_files` an. `rooms` ist
  daher nicht woertlich leer, sondern enthaelt den Raum ohne Dateien; der Test prueft genau
  das (inklusive `states=[1]`).
- Die `geteilt`-Logik (`:183-211`, geteilte `-icon`-Bildverweise) ist nicht separat getestet;
  sie wird von den uebrigen `build_maps`-Tests nur durchlaufen.

## git diff --stat

Test-Commit `68b3c236`:

```
 tests/test_build_object_map.py | 248 ++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 248 insertions(+)
```

## Builder-Kommando und Ausgabe

Im Worktree ist kein `venv/` ausgecheckt; der leichte Lauf wurde mit
`/opt/data/local/comi-hd-repo/venv/bin/python3` gefahren.

Builder-Kommando:

```
./venv/bin/python3 tests/test_build_object_map.py
```

Ausgabe:

```
................
----------------------------------------------------------------------
Ran 16 tests in 0.025s

OK
```
