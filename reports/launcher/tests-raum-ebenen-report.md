# Tests raum_ebenen

- Branch: `tests-raum-ebenen`
- Neue Datei: `tests/test_raum_ebenen.py`
- Unveraendert: `scripts/raum_ebenen.py`
- Testzahl: 13 (stdlib `unittest`, alle gruen)

## Testnamen

1. `test_raum_9_zaehlt_rmim_smap_obim_und_gibt_0`
2. `test_mehr_als_drei_elemente_nur_erste_drei_mit_details`
3. `test_element_ohne_size_ergibt_size_none`
4. `test_element_ohne_kinder_ergibt_leere_tags`
5. `test_tags_werden_sortiert_und_dedupliziert`
6. `test_filter_raum_30_vor_raum_9_druckt_nur_raum_9`
7. `test_erster_passender_raum_endet_ausgabe`
8. `test_room_fehlt_rmda_fallback_wird_genutzt`
9. `test_room_und_rmda_fehlen_kein_absturz`
10. `test_nicht_vorhandener_raum_meldet_nicht_gefunden`
11. `test_fehlendes_gid_gilt_als_null`
12. `test_gid_none_gilt_als_null`
13. `test_argv_ohne_raum_ergibt_index_error`

## git diff --stat

```text
 tests/test_raum_ebenen.py | 282 ++++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 282 insertions(+)
```

Zusaetzlich liegt dieser Bericht unter `reports/launcher/tests-raum-ebenen-report.md`.

## Builder-Kommando

```bash
./venv/bin/python3 tests/test_raum_ebenen.py
```

## Ausgabe (im Worktree mit vorhandenem Haupt-Repo-venv gefahren)

```text
.............
----------------------------------------------------------------------
Ran 13 tests in 0.006s

OK
```

Fakes: `FakeElement` (`attribs`, `children()`), `FakeResource`, `FakeGame` mit
`read_resources()`; `raum_ebenen.paths`, `open_game_resource`, `get_rooms` und
`sputm.find`/`sputm.findall` werden per `mock.patch.object` ersetzt. Kein
Dateizugriff auf echte Spielressourcen.

Builder-Prüfung: `./venv/bin/python3 tests/test_raum_ebenen.py` im Lane-Worktree
muss `Ran 13 tests` und `OK` liefern.
