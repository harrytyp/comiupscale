# tests-add-object-alpha-v5

Neue Testdatei `tests/test_add_object_alpha_v5.py` (stdlib `unittest`, `numpy`, `PIL`,
`tempfile`) fuer `scripts/add_object_alpha_v5.py`. Produktionscode nicht veraendert. Kein Build,
keine Emulation, keine schwere Messung; nur der leichte unittest-Lauf mit synthetischen
Temp-PNGs. Keine Score-Zahl bewegt (COMI 12 offene Issues / 982 HD-Objekte / 0 fehlende
State-Dateien unveraendert).

## Testzahl

13 Tests (alle gruen, `Ran 13 tests ... OK`).

## Testnamen

`TestProcess`:
- `test_process_missing_hd_returns_false` — fehlendes `hd_path` -> `False`
- `test_process_rgb_source_returns_false_and_leaves_hd_unchanged` — Quellmodus `RGB` -> `False`,
  HD-Datei bytegleich und weiter im Modus `RGB`
- `test_process_p_source_writes_rgba_with_alpha_mask` — 4x4-P-Quelle (Randindex `255`,
  Mittelindex `7`) auf 4x4-RGB-HD -> `True`, RGBA 4x4, Ecken Alpha `0`, Mittelbereich Alpha
  `255`, RGB deckungsgleich mit der urspruenglichen HD-RGB
- `test_process_scales_2x2_to_4x4` — 2x2-P-Quelle (Rand `255`, eine Ecke `7`) auf 4x4-RGB-HD ->
  `True`, RGBA 4x4, Eckpixel gegenueber Alpha `0`, RGB erhalten
- `test_process_all_background_gives_zero_alpha` — durchgehend Index `255` -> ueberall Alpha `0`
- `test_process_overwrites_hd_in_place_same_path` — gleicher Pfad/Inode, kein Zusatzfile, RGBA
- `test_process_uses_most_frequent_border_index_as_background` — haeufigster Randindex `3` wird
  Hintergrund, Mittelindex `7` bleibt opak

`TestProcessDir`:
- `test_process_dir_missing_src_returns_zero_and_does_not_create_hd` — fehlender Quellordner ->
  `0`, `hd_dir` wird nicht angelegt
- `test_process_dir_counts_two_pngs_and_ignores_txt` — zwei PNGs + `.txt` mit passenden
  HD-Gegenstuecken -> `2`, `.txt` bleibt unberuehrt
- `test_process_dir_skips_png_without_hd_counterpart` — PNG ohne HD-Gegenstueck wird
  uebersprungen -> `1`, Datei nicht im Zielordner
- `test_process_dir_creates_target_dir_for_empty_source` — leere Quelle -> `0`, Zielordner wird
  angelegt
- `test_process_dir_label_objects_and_layers_behave_the_same` — `label='objects'` und
  `label='layers'` liefern gleiche Anzahl und identische RGBA-Ausgabe
- `test_import_created_nothing_in_working_directory` — Import in leerem Temp-CWD legt nichts an;
  `SRC`/`HD`/`SRC_L`/`HD_L` sind relative Pfade

## Abweichungen / Hinweise

- Modul-Docstring nennt `NEAREST mask resize` und "pixel-precise", der Code nutzt aber
  `Image.BILINEAR` (`scripts/add_object_alpha_v5.py:40`); die Tests halten das tatsaechliche
  BILINEAR-Verhalten fest. Produktionscode nicht veraendert.
- Ein 2x2-P-Quellbild hat keinen echten Mittelbereich; bei 2x->4x-Skalierung erreicht Bilinear
  den Maximalwert `255` nur an den Ecken. Die Eckpixel-Alpha-`0`-/Mittelbereich-Alpha-`255`-
  Pruefung nutzt daher eine 4x4-P-Quelle auf 4x4-HD; zusaetzlich deckt
  `test_process_scales_2x2_to_4x4` die 2x2->4x4-Skalierung ab.
- Der Import wird in einem leeren `TemporaryDirectory()` als CWD ausgefuehrt, damit die
  Modul-Ende-Aufrufe von `process_dir` weder `assets/` noch `hd/` beruehren; danach wird das
  urspruengliche CWD wiederhergestellt.
- `ResourceWarning` beim RGB-Quelltest kommt aus den nicht geschlossenen `Image.open`-Handles
  im Produktionscode; der Testlauf bleibt gruen.
- Im Worktree ist kein `venv/` ausgecheckt; geprueft mit
  `/opt/data/local/comi-hd-repo/venv/bin/python3`.

## git diff --stat

```
 reports/launcher/tests-add-object-alpha-v5-report.md |  95 +++++++++++
 tests/test_add_object_alpha_v5.py                   | 267 +++++++++++++++++++
 2 files changed, 362 insertions(+)
```

## Builder-Kommando und Ausgabe

```
./venv/bin/python3 tests/test_add_object_alpha_v5.py
```

```
Objects: 0 converted
Layers: 0 converted
Done
test_process_all_background_gives_zero_alpha ... ok
test_process_missing_hd_returns_false ... ok
test_process_overwrites_hd_in_place_same_path ... ok
test_process_p_source_writes_rgba_with_alpha_mask ... ok
test_process_rgb_source_returns_false_and_leaves_hd_unchanged ... ok
test_process_scales_2x2_to_4x4 ... ok
test_process_uses_most_frequent_border_index_as_background ... ok
test_import_created_nothing_in_working_directory ... ok
test_process_dir_counts_two_pngs_and_ignores_txt ... ok
test_process_dir_creates_target_dir_for_empty_source ... ok
test_process_dir_label_objects_and_layers_behave_the_same ... ok
test_process_dir_missing_src_returns_zero_and_does_not_create_hd ... ok
test_process_dir_skips_png_without_hd_counterpart ... ok

----------------------------------------------------------------------
Ran 13 tests in 0.095s

OK
```
