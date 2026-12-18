# tests-obim-struktur

Neue Testdatei `tests/test_obim_struktur.py` (stdlib `unittest`, `unittest.mock`, `io`,
`contextlib`) fuer `scripts/obim_struktur.py`. Produktionscode bleibt unveraendert. Kein
Build, keine Emulation, keine schwere Messung; nur der leichte unittest-Lauf mit Fakes.
Keine Score-Zahl bewegt (COMI 12 offene Issues / 982 HD-Objekte / 0 fehlende State-Dateien
unveraendert, Stand 2026-12-18T12:14:09Z).

## Testzahl

19 `def test_...`-Methoden, alle gruen (`Ran 19 tests in 0.008s` / `OK`).

## Testnamen

`MainTest` (Fakes: `FakeElement` mit `.attribs`/`.children()`, `FakeSputm` mit
`find`/`findall`, `FakeResource`/`FakeGame`; `open_game_resource`, `get_rooms`, `sputm`,
`paths.GAME_DIR` und `sys.argv` je Test per `mock.patch.object` gepatcht, Ausgabe ueber
`contextlib.redirect_stdout(io.StringIO())` geprueft):

- `test_open_game_resource_uses_sentinel_collao_path` — `paths.GAME_DIR` Sentinel-String,
  `open_game_resource` bekommt `os.path.join(sentinel, "COMI.LA0")`
- `test_seven_obims_prints_count_and_only_five_obim_lines` — Raum 9 mit 7 OBIM: Zeile 0
  `Raum 9: 7 OBIM`, Ausgabe genau 6 Zeilen, genau 5 OBIM-Zeilen (`0` bis `4`, keine `5`/`6`)
- `test_tag_count_per_obim_preserves_first_seen_order` — OBIM mit `AKOS, AKOS, OBIM, OBHD`
  druckt `  OBIM 0: {'AKOS': 2, 'OBIM': 1, 'OBHD': 1}`
- `test_room_found_uses_room_and_counts_obims` — `ROOM` gefunden, nur `find('ROOM', ...)`,
  Tag-Zaehlung `AKOS`/`OBHD`
- `test_room_preferred_over_rmda_when_both_present` — `ROOM` hat Vorrang vor `RMDA`
- `test_missing_room_falls_back_to_rmda` — `find('ROOM', ...)` liefert `None`, Fallback
  `find('RMDA', ...)` wird benutzt und gezaehlt; Suchfolge `ROOM`, `RMDA`
- `test_missing_room_and_rmda_prints_zero_obims_and_returns_zero` — beide fehlen ->
  `Raum 9: 0 OBIM`, keine OBIM-Zeile, `return 0`
- `test_missing_room_and_rmda_does_not_count_obims_outside_room` — OBIM ausserhalb von
  ROOM/RMDA wird nicht gezaehlt (`0 OBIM`)
- `test_missing_gid_counts_as_zero_and_does_not_match_room_nine` — `gid` fehlt, `argv`
  Raum 9 -> `Raum nicht gefunden`, `return 1`
- `test_none_gid_counts_as_zero_and_matches_room_zero` — `gid=None`, `argv` Raum 0 ->
  Raum gefunden und gezaehlt, `return 0`
- `test_missing_gid_matches_room_zero` — `gid` fehlt, `argv` Raum 0 -> Raum gefunden,
  `return 0`
- `test_room_in_second_resource_is_found` — Treffer in zweiter `read_resources()`-Ressource
- `test_room_in_second_get_rooms_return_is_found` — Treffer in zweiter
  `get_rooms`-Rueckgabe
- `test_stops_after_first_match_and_ignores_later_lflf_same_gid` — sofort `return 0` nach
  erstem Treffer, spaetere zweite LFLF mit derselben gid wird nicht gedruckt
- `test_room_not_found_returns_one` — kein Treffer -> `Raum nicht gefunden`, `return 1`
- `test_empty_read_resources_prints_not_found_and_returns_one` — leere
  `read_resources()`-Liste -> `Raum nicht gefunden`, `return 1`, `open_game_resource`
  trotzdem mit Sentinel-COMI.LA0 aufgerufen
- `test_non_numeric_argv_raises_value_error` — `sys.argv[1] = 'abc'` wirft `ValueError`
  (durchgereicht), `open_game_resource`/`get_rooms` nicht aufgerufen
- `test_get_rooms_receives_resource_children` — `get_rooms` bekommt `t.children()`-Liste
- `test_stdout_is_captured_via_redirect_stdout` — Ausgabe landet im `StringIO` und endet
  mit Newline

Keine echten Spieldateien: `paths.GAME_DIR` ist ein Sentinel-String, alle Ressourcen sind
Fakes.

## git diff --stat

Test-Commit `2eb36db8`:

```
 tests/test_obim_struktur.py | 310 ++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 310 insertions(+)
```

## Builder-Kommando und Ausgabe

Builder-Kommando im Lane-Verzeichnis mit vorhandenem venv:

```
./venv/bin/python3 tests/test_obim_struktur.py
```

Erwartete Ausgabe (Ende): `Ran 19 tests ...` und `OK`.

Lokal mangels Lane-`./venv` mit dem venv aus dem Haupt-Repo gefahren:

```
$ PYTHONDONTWRITEBYTECODE=1 TMPDIR=/opt/data/cache/scratch \
  /opt/data/local/comi-hd-repo/venv/bin/python3 tests/test_obim_struktur.py -v
...
----------------------------------------------------------------------
Ran 19 tests in 0.008s

OK
```
