# tests-fix-shipcom-width

## Ergebnis

- Neue Testdatei: `tests/test_fix_shipcom_width.py`
- 12 `test_...`-Methoden, alle gruen (`Ran 12 tests`, `OK`)
- `scripts/fix_shipcom_width.py` unveraendert
- Kein Build, keine Emulation, keine Messung; nur der unittest-Lauf

## Testnamen

1. `test_normal_run_resizes_4x4_to_4992x4800`
2. `test_dry_run_keeps_file_bytes_and_reports_probe`
3. `test_already_target_size_reports_ist_schon_and_keeps_file`
4. `test_empty_dir_reports_missing_file`
5. `test_two_files_in_same_room_both_resized`
6. `test_other_room_file_not_touched`
7. `test_1x1_png_resized_to_target`
8. `test_multiple_rooms_each_counted`
9. `test_target_size_and_small_file_mixed_counts_only_changed`
10. `test_dry_run_with_two_files_counts_zero_and_keeps_both`
11. `test_unmatched_filenames_are_ignored`
12. `test_scale_is_applied_to_target_size`

Jeder Test setzt `fix_shipcom_width.BG` auf ein `tempfile.TemporaryDirectory()`
und stellt `BG`, `ROOMS`, `SCALE` sowie `sys.argv` per `addCleanup` wieder her.
Das Grossbild `4992x4800` wird einmal in `setUpClass` erzeugt.

## git diff --stat (Basis `df52b4d7`)

```
 tests/test_fix_shipcom_width.py | 184 ++++++++++++++++++++++++++++++++++++++++
 1 file changed, 184 insertions(+)
```

## Builder-Kommando

```
./venv/bin/python3 tests/test_fix_shipcom_width.py
```

Erwartete Ausgabe: `OK`, mindestens 10 Tests (12).

## Lauf im Worktree (ohne lane-lokales `venv`, daher `python3` mit Pillow 13.0.0)

```
Ran 12 tests in 7.026s

OK
```

## Abweichungen / Hinweise

- Im Worktree existiert kein `./venv`; der Lauf erfolgte mit `python3`
  (`/opt/hermes/.venv/bin/python3`, Pillow 13.0.0). Der Builder nutzt den
  vorgegebenen Pfad `./venv/bin/python3`.
- `Image.open(path)` in `scripts/fix_shipcom_width.py:37` erzeugt unter
  Python 3.12+ `ResourceWarning` (unclosed file), weil die Produktionsdatei
  nicht angefasst werden durfte. Die Tests bleiben gruen.
- Gepruefte Sollwerte stammen direkt aus `main()`: Zielgroesse
  `1248*SCALE x 1200*SCALE`, Meldungen `Raum <n>: keine Datei gefunden`,
  `ist schon`, `(Probe)`, `Geaenderte Dateien: <n>`.
