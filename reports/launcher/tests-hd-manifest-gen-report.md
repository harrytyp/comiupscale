# Tests fuer `scripts/hd_manifest_gen.py`

Branch: `tests-hd-manifest-gen`
Testdatei: `tests/test_hd_manifest_gen.py`
Produktionscode `scripts/hd_manifest_gen.py` unveraendert.

## Testzahl und Testnamen

10 Tests, alle gruen:

- `ExtractRoomIdTests.test_four_digit_prefix`
- `ExtractRoomIdTests.test_multi_digit_prefix_is_not_limited_to_four`
- `ExtractRoomIdTests.test_non_numeric_prefix_returns_none`
- `ExtractRoomIdTests.test_filename_without_prefix_returns_none`
- `MainManifestTests.test_missing_bg_dir_returns_one_and_prints_error`
- `MainManifestTests.test_two_rooms_generate_expected_manifest`
- `MainManifestTests.test_non_png_files_and_files_without_room_id_are_skipped`
- `MainManifestTests.test_uppercase_png_extension_is_counted`
- `MainManifestTests.test_hd_dir_backslashes_are_normalized_in_file_field`
- `MainManifestTests.test_empty_bg_dir_yields_zero_rooms_and_return_zero`

Abgedeckt: `extract_room_id` inkl. mehrziffriger IDs und `None`-Faelle, Fehlerfall
fehlendes `bg_dir` (Rueckgabe 1, `Error: background directory not found`), Manifestaufbau
(`version` 1, `scale` 4, `engine` `scumm`, `metadata.total_rooms`, 4x-Groessen,
`file`-Pfad), Ueberspringen von Nicht-PNG und Dateien ohne Raum-ID, Grossschreibung
`.PNG`, Normalisierung von Backslashes in `hd_dir`, leeres `bg_dir` (0 Raeume,
Rueckgabe 0) sowie die Ausgabe `Generated manifest with 2 rooms`.

## Hinweise fuer den Builder

- Keine Abweichung zwischen Docstring und Code gefunden. Der Docstring nennt nur ein
  Beispiel, der Code beschraenkt die ID nicht auf vier Ziffern.
- Beim Lauf meldet Produktionscode (`Image.open` ohne `close`) `ResourceWarning`s;
  Tests laufen trotzdem gruen. Nicht im Produktionscode geaendert.
- Kein Build, keine Emulation, kein `subprocess`, kein Netz; PNGs nur in
  `tempfile.TemporaryDirectory()`.

## Builder-Kommando und Ausgabe

```
./venv/bin/python3 tests/test_hd_manifest_gen.py
```

```
Ran 10 tests in 0.066s

OK
```

## git diff --stat

```
 reports/launcher/tests-hd-manifest-gen-report.md |  56 +++++++++
 tests/test_hd_manifest_gen.py                    | 150 +++++++++++++++++++++++
 2 files changed, 206 insertions(+)
```
