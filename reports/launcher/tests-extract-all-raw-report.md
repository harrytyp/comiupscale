# tests-extract-all-raw

Neue Testdatei `tests/test_extract_all_raw.py` (stdlib `unittest`, `json`, `tempfile`,
`unittest.mock`) fuer `scripts/extract_all_raw.py`. Produktionscode nicht veraendert.
Kein Build, keine Emulation, keine schwere Messung; nur der leichte unittest-Lauf mit
synthetischen Bestaenden in `tempfile.TemporaryDirectory()`. Keine Score-Zahl bewegt
(COMI 12 offene Issues / 982 HD-Objekte / 0 fehlende State-Dateien unveraendert).

## Testzahl

18 Tests (alle gruen, `Ran 18 tests in 0.223s` / `OK`).

## Testnamen

`TestMissingGame`:
- `test_missing_comi_la0_exits_one_and_prints_error` — fehlende `COMI.LA0`: `SystemExit(1)`,
  `ERROR: ... not found`, kein Ausgabeverzeichnis angelegt

`TestEmptyExtraction` (gemocktes `open_game_resource` mit leerer Wurzelliste, leeres
`RESOURCE`-Verzeichnis):
- `test_empty_inventory_creates_subdirs_and_empty_mask_json` — `backgrounds`, `objects`,
  `objects_layers`, `fonts`, `costumes` und `mask_indices.json` (`{}`) entstehen
- `test_empty_inventory_summary_lists_zero_counts` — `Backgrounds: 0 | Objects: 0 | Layers: 0`,
  `Font PNGs: 0`, `Costume frames: 0`, `TOTAL: 0 files`
- `test_empty_inventory_writes_no_png_anywhere` — keine PNGs, nur `mask_indices.json`

`TestSyntheticRoom` (Fake-`lflf` mit `gid=9`, gepatchte `read_room_settings`, `read_room`,
`read_objects`, `room_mask_index -> (39, 2, 2)`, `save_with_mask`, `resize_pil_image`):
- `test_synthetic_room_writes_background_png` — `backgrounds/0009_bg.png` existiert
- `test_synthetic_room_mask_manifest_entry` — `"9": {"index": 39, "votes": 2, "objects": 2}`
- `test_synthetic_room_calls_room_mask_index_with_images_and_palette` — Aufruf mit
  Objektbildliste und Raum-Palette
- `test_synthetic_room_calls_save_with_mask_for_object_and_layer` — je Objekt fuer
  `objects/` und `objects_layers/` (Maske 39), `resize_pil_image` aufgerufen
- `test_synthetic_room_summary_counts_one_background` — Summary zaehlt
  `Backgrounds: 1 | Objects: 1 | Layers: 1` und `TOTAL: 3 files`
- `test_synthetic_room_prints_mask_vote_line` — `Room 9: mask index 39 (2/2 objects agree)`
  und `bg + 1 objects saved`
- `test_missing_gid_falls_back_to_room_zero` — `gid=None` -> Raum 0,
  `backgrounds/0000_bg.png`, Manifest-Schluessel `"0"`

`TestRobustness`:
- `test_empty_read_room_and_read_objects_reaches_summary` — leere Rueckgaben brechen die
  Summary nicht ab, Zaehlung 0, Maske `None`/0/0
- `test_read_room_error_is_not_caught_by_extract_all` — Fehler aus `read_room` wird im
  Produktionscode nicht gefangen und propagiert (Charakterisierung, siehe Hinweise)
- `test_read_objects_error_is_not_caught_by_extract_all` — Fehler aus `read_objects` wird
  nicht gefangen und propagiert (Charakterisierung, siehe Hinweise)
- `test_font_decode_error_is_caught_and_summary_continues` — `FONT0.NUT`-Decodefehler wird
  gefangen, `Font PNGs: 0`, Summary laeuft weiter
- `test_costume_akos_error_is_caught_and_summary_continues` — `read_akos_resource`-Fehler
  wird gefangen, `Costume frames: 0`, Summary laeuft weiter

`TestMain`:
- `test_main_with_argv_writes_output_only_under_temp` — gepatchtes `sys.argv` mit
  `game_path` und `-o <temp>`: Ausgabe nur unter `<temp>/out`, Arbeitsverzeichnis bleibt
  leer, Spielverzeichnis unveraendert
- `test_main_missing_arguments_raises_system_exit` — fehlende Argumente: argparse
  `SystemExit(2)` mit `usage:`

## Abweichungen / Hinweise

- Docstring verspricht "All saved as raw 8-bit palette PNGs": Hintergruende/Objekte/Layer
  sind Paletten-PNGs, aber die Font-Sheets werden als RGBA (`chars.png`) geschrieben;
  Objekte/Layer tragen zusaetzlich tRNS. Produktionscode bleibt unangetastet.
- Docstring nennt nur `python extract_all_raw.py /path/to/COMI/ [--outdir ./raw_extracted]`;
  tatsaechlich akzeptiert argparse `-o`/`--outdir` und `main()` reicht beides an
  `extract_all` weiter.
- `read_room`/`read_objects` sind in Step 1 nicht in `try/except` gekapselt: leere
  Rueckgaben laufen bis zur Summary durch (Zaehlung 0), Exceptions brechen dagegen vor
  der Summary ab. Nur Step 2 (je Font) und Step 3 (je AKOS) fangen Fehler und drucken sie.
  Die Tests halten dieses Verhalten fest, ohne den Produktionscode zu aendern.
- `extract_all_raw.py` setzt beim Import `logging.disable(logging.CRITICAL)` und
  `sys.path` auf `tools/`; die Testdatei setzt `sys.dont_write_bytecode = True`, damit
  keine `__pycache__`-Dateien entstehen.
- Im Lane-Worktree ist kein `venv/` ausgecheckt; der leichte Lauf wurde mit
  `/opt/data/local/comi-hd-repo/venv/bin/python3` gefahren.

## git diff --stat

```
 reports/launcher/tests-extract-all-raw-report.md | 107 +++++++
 tests/test_extract_all_raw.py                    | 388 +++++++++++++++++++++++++++++++
 2 files changed, 495 insertions(+)
```

## Builder-Kommando und Ausgabe

Builder-Kommando im Lane-Verzeichnis mit vorhandenem venv:

```
./venv/bin/python3 tests/test_extract_all_raw.py
```

Erwartete Ausgabe (Ende): `Ran 18 tests ...` und `OK`. Lokal mit Repo-venv gefahren:

```
$ PYTHONDONTWRITEBYTECODE=1 TMPDIR=/opt/data/cache/scratch \
  /opt/data/local/comi-hd-repo/venv/bin/python3 tests/test_extract_all_raw.py
...
test_synthetic_room_writes_background_png (__main__.TestSyntheticRoom.test_synthetic_room_writes_background_png) ... ok

----------------------------------------------------------------------
Ran 18 tests in 0.223s

OK
```
