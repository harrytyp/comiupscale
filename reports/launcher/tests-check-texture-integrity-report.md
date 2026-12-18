# Lane tests-check-texture-integrity: unittest fuer scripts/check_texture_integrity.py

## Ergebnis

Neue Datei `tests/test_check_texture_integrity.py` mit 12 `def test_...`-Methoden,
stdlib `unittest`, `PIL.Image`, `tempfile`; keine Dateien aus `hd/`, `release/` oder
`assets/` werden gelesen. Alle Temp-Dateien liegen unter einem
`tempfile.TemporaryDirectory()` (bevorzugt unter `/opt/data/cache/scratch`).
`sys.argv` wird je Test per `mock.patch.object` gesetzt, `SystemExit` mit
`assertRaises` abgefangen und der Exitcode geprueft. `scripts/` wird fuer den Import
in `sys.path` gelegt; `import check_texture_integrity` startet nichts.
`scripts/check_texture_integrity.py` bleibt unveraendert.

## Testnamen

- CheckTextureIntegrityTest.test_two_valid_pngs_exit_zero
- CheckTextureIntegrityTest.test_corrupt_png_exit_one_and_kaputt
- CheckTextureIntegrityTest.test_truncated_idat_passes_verify_but_fails_load_exit_one
- CheckTextureIntegrityTest.test_non_png_files_not_counted
- CheckTextureIntegrityTest.test_uppercase_PNG_not_counted
- CheckTextureIntegrityTest.test_subdirectory_named_sub_png_counted_as_broken
- CheckTextureIntegrityTest.test_missing_folder_reports_fehlt_exit_zero
- CheckTextureIntegrityTest.test_two_folders_sum_and_bad_in_one_exit_one
- CheckTextureIntegrityTest.test_no_args_zero_exit_zero
- CheckTextureIntegrityTest.test_nested_subfolder_png_not_recursed
- CheckTextureIntegrityTest.test_missing_and_valid_folder_combine_exit_zero
- CheckTextureIntegrityTest.test_mixed_valid_and_bad_png_counts_both

## Befund zu Unterordner `sub.png`

Ein Unterordner namens `sub.png` wird vom Filter `n.endswith(".png")` erfasst und
als Datei gezaehlt; `Image.open` scheitert daran (IsADirectoryError), der Ordner
landet daher unter `bad`, die Ausgabe meldet `KAPUTT ... sub.png`, der Exitcode ist 1.
Der Test `test_subdirectory_named_sub_png_counted_as_broken` haelt genau dieses
Verhalten fest. Keine Aenderung am Produktionscode.

Der abgeschnittene PNG-Fall ist so gebaut, dass `verify()` allein noch durchgeht
(IDAT-Payload gekuerzt, Chunk-Laenge und CRC neu berechnet), erst `load()` mit
`OSError: image file is truncated` scheitert; der Test prueft beides und erwartet
danach vom Skript Exitcode 1.

## Builder-Kommando und Ausgabe

```
./venv/bin/python3 tests/test_check_texture_integrity.py
```

Im Worktree ist kein `venv` vorhanden; zur Kontrolle lief
`python3 tests/test_check_texture_integrity.py` (ohne Build/Emulation, reines
stdlib-unittest, Pillow 13.0.0). Ausgabe:

```
............
----------------------------------------------------------------------
Ran 12 tests in 0.311s

OK
```

## git diff --stat (Code-Diff)

```
 tests/test_check_texture_integrity.py | 200 +++++++++++++++++++++++++++++++++++++
 1 file changed, 200 insertions(+)
```
