# tests-obim-liste: unittest fuer `scripts/obim_liste.py`

Datum: 2026-12-18
Branch: `tests-obim-liste`

## Ergebnis

Neue Testdatei `tests/test_obim_liste.py` mit 14 `test_...`-Methoden.
`scripts/obim_liste.py` bleibt unveraendert.

## Testnamen

1. `test_raum9_mit_zwei_obims_gibt_beide_zeilen_und_return0`
2. `test_name_breite_und_imhd_data_wird_an_read_imhd_v8_gegeben`
3. `test_read_imhd_valueerror_druckt_fehlerzeile_und_return0`
4. `test_fehlendes_imhd_faengt_attributeerror_und_druckt_trotzdem`
5. `test_obim_ohne_kinder_hat_leere_tags_und_gibt_size_aus`
6. `test_obim_ohne_size_zeigt_size_none`
7. `test_filter_argv_30_druckt_nur_raum_30`
8. `test_nicht_gefundener_raum_meldung_und_return1`
9. `test_gid_fehlt_zaehlt_als_raum_0`
10. `test_room_fehlt_rmda_als_fallback`
11. `test_argv_ohne_raum_loest_indexerror`
12. `test_argv_mit_abc_loest_valueerror`
13. `test_open_game_resource_nutzt_game_dir_und_comi_la0`
14. `test_erster_passender_raum_beendet_suche`

Fakes: `FakeElement`, `FakeSputm.find/findall`, `FakeGame`;
`open_game_resource`, `get_rooms`, `read_imhd_v8`, `paths.GAME_DIR` und
`sys.argv` werden per `mock.patch.object` ersetzt. Kein Zugriff auf echte
Spieldateien.

## git diff --stat

```
 tests/test_obim_liste.py | 253 +++++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 253 insertions(+)
```

## Builder-Pruefung

Kommando:

```
./venv/bin/python3 tests/test_obim_liste.py
```

Erwartete Ausgabe (leichtgewichtig mit dem venv-Python desselben Repos
geprueft; im Lane-Worktree selbst liegt kein `venv`):

```
..............
----------------------------------------------------------------------
Ran 14 tests in 0.006s

OK
```

Offen fuer den Builder: Lauf mit `./venv/bin/python3 tests/test_obim_liste.py`
im Lane-Verzeichnis bestaetigen. Kein Build, keine Emulation, keine schwere
Messung durchgefuehrt.
