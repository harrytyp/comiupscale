# Testbericht `tests-sd-compare`

Datum: 2026-12-18
Branch: `tests-sd-compare`
Neue Datei: `tests/test_sd_compare.py` (11 Testmethoden, stdlib `unittest`).
`harness/sd_compare.py` und `harness/ab_compare.py` bleiben unveraendert.

## Testzahl

11 `def test_...`-Methoden, alle gruen (`Ran 11 tests in 0.112s` / `OK`).

## Testnamen

`ConstantsTest`:
- `test_constants` — `TILE == 128`, `STRUCT_STD == 8.0`, `EMPTY_STD == 3.0`,
  `LOCAL_LIMIT == 4`

`EdgeTest`:
- `test_edge_constant_image_has_no_true` — einfarbiges 32x32-Bild liefert kein `True`
- `test_edge_vertical_step_only_at_boundary` — 0 links / 255 rechts: `True` an der
  Kante (x=31,32), `False` in den Flaechen (x=5,50)
- `test_edge_threshold_is_monotonic` — hoeheres `thr` (1, 28, 100, 300) liefert nie
  mehr `True`-Pixel

`ComparePairTest` (zwei 64x48-PNGs in `tempfile.TemporaryDirectory()`):
- `test_compare_pair_writes_images_and_returns_row` — legt `probe_sd_ab.png`,
  `probe_sd_mark.png` und `sd_befunde.csv` an, Rueckgabe ist `dict`
- `test_compare_pair_row_has_csv_keys` — Schluessel `name`, `versatz`, `guete`,
  `fehlt`, `verrutscht`, `abweichend`
- `test_compare_pair_csv_appends_rows_and_header_once` — ein Aufruf: Kopf plus eine
  Datenzeile; zweiter Aufruf auf denselben Ordner: drei Zeilen, Kopf nur einmal, je
  sechs Semikolon-Felder

`MainTest`:
- `test_main_without_arguments_returns_1` — `argv = ["sd_compare.py"]` -> `1`
- `test_main_with_three_argv_entries_returns_1` — `argv` mit drei Eintraegen
  (`sd_compare.py`, `sd.ppm`, `hd.ppm`) -> `1`
- `test_main_with_name_passes_name_and_returns_0` — `argv[4] == "eigen"`:
  `compare_pair` wird mit genau diesem `name` aufgerufen, Rueckgabe `0`
- `test_main_without_name_derives_basename_before_first_dot` — ohne `argv[4]` wird
  `/tmp/raum41_f1_sd.ppm` zu `raum41_f1_sd`, Rueckgabe `0`

Der schwere Teil von `main` ist per `mock.patch.object(mod, "compare_pair")` ersetzt;
es werden keine Pfade unter `/opt/data/projects/...` geoeffnet.

## Builder-Kommando und Ausgabe

Kommando:

```
./venv/bin/python3 tests/test_sd_compare.py
```

Im Worktree ist `venv/` nicht ausgecheckt; verwendet wurde das Venv des Haupt-Repos:

```
/opt/data/local/comi-hd-repo/venv/bin/python3 tests/test_sd_compare.py
```

Ausgabe:

```
...........
----------------------------------------------------------------------
Ran 11 tests in 0.112s

OK
```

## `git diff --stat`

```
 reports/launcher/tests-sd-compare-report.md |   76 ++++++++++
 tests/test_sd_compare.py                    |  168 +++++++++++++++++++++++++
 2 files changed, 244 insertions(+)
```
