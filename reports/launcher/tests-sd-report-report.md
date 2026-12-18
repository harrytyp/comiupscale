# tests-sd-report

Neue Testdatei `tests/test_sd_report.py` (stdlib `unittest`, `tempfile`, `pathlib`-frei,
`io`, `contextlib`, `unittest.mock`) fuer `harness/sd_report.py`. Produktionscode bleibt
unveraendert. Kein Build, keine Emulation, keine schwere Messung; geprueft wurde nur der
leichte unittest-Lauf mit synthetischen Temp-CSV-Dateien. Keine Score-Zahl bewegt
(COMI 12 offene Issues / 982 HD-Objekte / 0 fehlende State-Dateien unveraendert).

## Testzahl

15 `def test_...`-Methoden, alle gruen (`Ran 15 tests in 0.012s` / `OK`).

## Testnamen

`LoadTests`:
- `test_load_missing_file_returns_empty_list` — fehlende Datei -> `[]`
- `test_load_reads_semicolon_csv_with_utf8` — Semikolon-CSV mit Kopf und zwei Zeilen,
  Umlaute/UTF-8 lesbar, zwei dicts

`NumTests`:
- `test_num_parses_decimal_point_and_trims` — `"2.75"` -> `2.75`, `" 3 "` -> `3.0`
- `test_num_strips_parentheses_and_comma_uses_first_part` — `"(2.5)"` -> `2.5`,
  tatsaechliches Verhalten `"(1,5)"` -> `1.0` und `"2,75"` -> `2.0`
- `test_num_invalid_values_return_zero_default` — `None`/`"abc"`/`""` -> `0.0`
- `test_num_invalid_values_return_custom_default` — `None`/`"abc"`/`""` mit Default `7.0`

`MainTests` (`sys.argv = ["sd_report.py", tmp]`, `redirect_stdout`):
- `test_main_missing_inputs_creates_empty_list` — fehlende `ab/`- und `sd/`-Dateien ->
  `gesamtiliste.csv` mit Kopfzeile und 0 Datenzeilen, Ausgabe `0 Raeume -> ...`, `main()`
  liefert `0`
- `test_main_points_formula_for_single_room` — `versatz_x=3`, `versatz_y=-2`,
  `fehlt%=4`, `verrutscht%=2`, `abweichend%=1` -> Zeile
  `5;43.4;3;-2;4.0;2.0;1.0`
- `test_main_sd_severity_keeps_highest_score_per_room` — zwei Zeilen fuer Raum `9`
  (`fehlt%` 1 gegen 2, plus 0) -> hoehere Punktzahl gewinnt, Dateizeile
  `9;5.0;0;0;2.0;0.0;0.0`
- `test_main_sd_only_room_has_zero_versatz` — nur im `sd` enthalten -> `versatz_x=0`,
  `versatz_y=0`, Zeile `3;7.9;0;0;1.0;2.0;3.0`
- `test_main_fork_only_room_has_zero_percentages` — nur im `fork` enthalten, `versatz_x`
  `"2.0"` -> int `2`, leeres `versatz_y` -> `0`, drei Prozentwerte `0.0`
- `test_main_sorts_numeric_rooms_numerically_on_tie` — gleiche `severity`: `2` vor `10`
- `test_main_non_numeric_room_sorts_as_zero_first_on_tie` — Schluessel `x` wie 0 vor `2`
- `test_main_sorts_rows_by_severity_descending` — Raemoe 1/2/3 mit `severity`
  10/50/30 -> Reihenfolge `2`, `3`, `1`
- `test_main_prints_only_first_25_rows_but_writes_all` — 30 Raeume: 30 Datenzeilen in
  `gesamtiliste.csv`, aber nur 25 im gedruckten Teil; die 5 niedrigsten fehlen in der
  Ausgabe

## Abweichungen der Auftragsannahmen zum unveraenderten Code

- `num("(1,5)")`: Der Auftrag nennt `1.5`, `harness/sd_report.py:23` macht aber
  `float(str(value).strip("()").split(",")[0])` und liefert damit `1.0`. Die Testdatei
  pinnt das tatsaechliche Verhalten; `harness/sd_report.py` bleibt unangetastet.
- Punkte-Formel: Der Auftrag nennt `42.4`, die Formel in `harness/sd_report.py:50` ergibt
  `10*3 + 2.5*4 + 1.2*2 + 1.0*1 = 30 + 10 + 2.4 + 1 = 43.4`. Die Testdatei prueft `43.4`.

## git diff --stat

```
 reports/launcher/tests-sd-report-report.md |  81 ++++++++++
 tests/test_sd_report.py                    | 227 +++++++++++++++++++++++++++++
 2 files changed, 308 insertions(+)
```

## Builder-Kommando und Ausgabe

Kommando im Worktree (dort liegt kein `./venv`; verwendet wurde das Venv des Haupt-Repos):

```
/opt/data/local/comi-hd-repo/venv/bin/python3 tests/test_sd_report.py
```

Ausgabe:

```
...............
----------------------------------------------------------------------
Ran 15 tests in 0.012s

OK
```
