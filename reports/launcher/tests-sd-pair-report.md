# Testbericht `tests-sd-pair`

Datum: 2026-12-18
Branch: `tests-sd-pair`
Neue Datei: `tests/test_sd_pair.py` (11 Testmethoden)
`harness/sd_pair.py` bleibt unveraendert.

## Testnamen

1. `test_min_quality_is_2_5`
2. `test_match_sorted_descending_with_paths_from_input`
3. `test_match_identical_pair_has_zero_shift`
4. `test_match_uses_quarter_size_for_best_shift`
5. `test_main_too_few_arguments_returns_1_and_prints_doc`
6. `test_main_empty_dirs_returns_1_and_reports_no_images`
7. `test_main_count_2_calls_compare_pair_twice`
8. `test_main_below_min_quality_skips_compare_pair`
9. `test_main_count_1_stops_after_one_comparison`
10. `test_main_same_sd_file_is_not_used_twice`
11. `test_main_default_count_is_3`

Alle PPM/PNG-Bilder werden in `tempfile.TemporaryDirectory()` selbst gebaut,
`sys.argv` und `stdout` per `mock.patch.object` bzw. `contextlib.redirect_stdout`
gesetzt. `match`/`compare_pair` werden dort ersetzt, wo nur die Auswahl geprueft
wird; das Gleichtest-Paar laeuft gegen die echten `load_rgb`/`best_shift`.
Keine Pfade unter `/opt/data/projects/...` werden geoeffnet.

## Befunde beim Schreiben

- Der Auftrag nennt fuer den `count=2`-Fall `argv = ["sd_pair.py", hddatei,
  sddir, outdir, "test", "2"]`. Ist `hddatei` eine einzelne Datei, enthaelt `hds`
  nur ein Element (`harness/sd_pair.py:47`); die Schleife laeuft dann nur einmal
  und `compare_pair` wird hoechstens einmal aufgerufen. Fuer die geforderten
  genau zwei Aufrufe `test_f1`/`test_f2` uebergibt der Test deshalb einen
  HD-Ordner mit zwei `*.ppm`-Dateien.
- Der Default-`count` ist ueber `len(argv) == 5` (ohne fuenftes Argument) mit vier
  HD- und vier SD-Bildern geprueft; erwartet und beobachtet sind genau drei
  `compare_pair`-Aufrufe (`test_f1` bis `test_f3`).
- `MIN_QUALITY` ist `2.5` (`harness/sd_pair.py:22`); die Schwelle wird sowohl als
  Konstante als auch ueber `match`/`main` geprueft.

## Builder-Kommando und Ausgabe

Kommando:

```
./venv/bin/python3 tests/test_sd_pair.py
```

Lauf mit dem Repo-venv (im Worktree ist `venv/` nicht ausgecheckt, verwendet wurde
`/opt/data/local/comi-hd-repo/venv/bin/python3`):

```
...........
----------------------------------------------------------------------
Ran 11 tests in 0.274s

OK
```

## `git diff --stat`

```
 reports/launcher/tests-sd-pair-report.md |  67 ++++++++++++++
 tests/test_sd_pair.py                    | 288 ++++++++++++++++++++++++++++++++++++++++++++++++++++++++++
 2 files changed, 355 insertions(+)
```
