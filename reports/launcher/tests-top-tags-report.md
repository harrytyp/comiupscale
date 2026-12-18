# tests-top-tags

Neue Testdatei `tests/test_top_tags.py` (stdlib `unittest`, `unittest.mock`, `io`,
`contextlib`) fuer `scripts/top_tags.py`. Produktionscode bleibt unveraendert. Kein
Build, keine Emulation, keine schwere Messung; geprueft wurde nur der leichte
unittest-Lauf mit synthetischen Fakes. Keine Score-Zahl bewegt (COMI 12 offene Issues /
982 HD-Objekte / 0 fehlende State-Dateien unveraendert).

## Testzahl

12 `def test_...`-Methoden, alle gruen (`Ran 12 tests in 0.003s` / `OK`).

## Testnamen

`TopTagsTest`:
- `test_returns_zero_with_no_output_for_empty_resources` — leere Ressourcenliste ->
  Ausgabe leer, Rueckgabe 0
- `test_childless_tree_produces_no_output` — `t` ohne Kinder -> keine Ausgabe, kein
  Absturz, Rueckgabe 0
- `test_open_game_resource_receives_sentinel_comi_la0` — `paths.GAME_DIR` auf Sentinel
  gepatcht, `open_game_resource` genau einmal mit
  `os.path.join(sentinel, "COMI.LA0")` aufgerufen
- `test_counts_nested_children_across_two_trees` — zwei `t`-Objekte mit verschachtelten
  Kindern (A 3x, B 2x, C 1x, plus `Element("A", [Element("Z")])`) -> genau drei Zeilen
  mit A/B/C und 3/2/1, kein Z
- `test_case_sensitive_tag_names` — `OBIM` (2x) und `obim` (1x) bleiben getrennt
- `test_output_format_left_tag_right_number_exact` — `'LECF       2\n'` exakt, Zeile 12
  Zeichen, `repr`-Vergleich
- `test_top_12_limit_drops_rank_13` — 13 verschiedene Tags (Zaehler 13..2 plus `LOW` 1)
  -> genau 12 Zeilen, `LOW` fehlt
- `test_ties_keep_first_occurrence_order` — `a`, `b` mit je 2 -> Reihenfolge `a`, `b`
  wie beim ersten Vorkommen
- `test_single_tree_with_children_counts` — ein `t` mit FLOB 2x, LECF 1x -> korrekte
  zwei Zeilen, Rueckgabe 0
- `test_only_direct_tree_children_are_counted` — nur direkte `t.children()` zaehlen,
  Enkel `Z` werden nicht gezaehlt
- `test_most_common_orders_by_descending_count` — unsortierte Eingabe C, B, A -> Ausgabe
  A 3, B 2, C 1
- `test_counts_accumulate_over_multiple_resources` — gleicher Tag ueber drei Ressourcen
  -> Summe 3

Alle Fakes sind eigene kleine `Element`-/`Tree`-/`FakeGame`-Klassen; `open_game_resource`
und `paths.GAME_DIR` werden gepatcht, es wird nie `COMI.LA0` oder `paths.GAME_DIR`
wirklich geoeffnet. `main()` wird nur in-process mit
`contextlib.redirect_stdout(io.StringIO())` aufgerufen.

## git diff --stat

Test-Commit `40be9188`:

```
 tests/test_top_tags.py | 196 +++++++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 196 insertions(+)
```

## Builder-Kommando und Ausgabe

Builder-Kommando im Lane-Verzeichnis mit vorhandenem venv:

```
./venv/bin/python3 tests/test_top_tags.py
```

Erwartete Ausgabe (Ende): `Ran 12 tests ...` und `OK`. Lokal mit Repo-venv gefahren:

```
$ PYTHONDONTWRITEBYTECODE=1 TMPDIR=/opt/data/cache/scratch \
  /opt/data/local/comi-hd-repo/venv/bin/python3 tests/test_top_tags.py -v
test_case_sensitive_tag_names (...) ... ok
test_childless_tree_produces_no_output (...) ... ok
test_counts_accumulate_over_multiple_resources (...) ... ok
test_counts_nested_children_across_two_trees (...) ... ok
test_most_common_orders_by_descending_count (...) ... ok
test_only_direct_tree_children_are_counted (...) ... ok
test_open_game_resource_receives_sentinel_comi_la0 (...) ... ok
test_output_format_left_tag_right_number_exact (...) ... ok
test_returns_zero_with_no_output_for_empty_resources (...) ... ok
test_single_tree_with_children_counts (...) ... ok
test_ties_keep_first_occurrence_order (...) ... ok
test_top_12_limit_drops_rank_13 (...) ... ok

----------------------------------------------------------------------
Ran 12 tests in 0.003s

OK
```

Hinweis: `./venv` ist im Worktree nicht ausgecheckt; der leichte Lauf nutzte das
Python aus `/opt/data/local/comi-hd-repo/venv`.
