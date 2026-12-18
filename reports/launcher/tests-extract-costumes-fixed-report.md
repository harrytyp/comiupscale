# tests-extract-costumes-fixed

Neue Testdatei `tests/test_extract_costumes_fixed.py` (stdlib `unittest`, `numpy`, `PIL`).
`scripts/extract_costumes_fixed.py` bleibt unveraendert. Keine Builds, keine Emulation,
keine echten Spieldateien geoeffnet; alle Temp-Dateien nur unter `TemporaryDirectory()`.

## Testzahl

17 `def test_...`-Methoden, alle gruen.

## Testnamen

RoomPaletteTest
- test_full_chain_returns_apal_bytes_as_list
- test_missing_room_returns_none
- test_missing_pals_returns_none
- test_missing_wrap_returns_none
- test_empty_apal_list_returns_none

BuildPaletteTest
- test_codec5_room_palette_raw
- test_codec16_room_palette_raw
- test_codec5_without_room_palette_is_empty
- test_codec1_rgbs_uses_construct_palette
- test_codec1_dense_akpl_maps_into_room_palette
- test_codec1_without_rgbs_and_room_is_empty
- test_codec1_sparse_akpl_room_direct_fallback

DecodeFrameTest
- test_unknown_codec_returns_none_without_decoder
- test_codec1_passes_size_stream_and_colors_to_decoder
- test_codec16_reads_bpp_and_calls_smap_with_pixel_count
- test_codec5_calls_bomp_with_fill_and_builds_p_image

AlphaRuleTest
- test_extract_marks_fill_255_and_index0_transparent

## Abweichung Docstring/Code

Im Docstring von `build_palette` steht "codec 1 without RGBS but max_akpl > 15: AKPL maps
into room palette". Der Code mappt `max_akpl > 15` mit Raum-Palette auch bei
`codec != 1`, sofern nicht vorher `codec in (5, 16)` greift. Zusaetzlich existiert der
Docstring-im Code nicht genannte Zweig `room_direct` (wenn `max_akpl <= 15`, kein RGBS,
aber Raum-Palette). Produktionscode nicht angepasst.

## git diff --stat

```
 .../tests-extract-costumes-fixed-report.md         |  79 ++++++
 tests/test_extract_costumes_fixed.py               | 270 +++++++++++++++++++++
 2 files changed, 349 insertions(+)
```

## Builder-Kommando und Ausgabe

Der Worktree ist sparse und hat kein `./venv`; verifiziert wurde mit dem Python aus dem
Haupt-Repo (ohne Bytecode-Schreiben im Worktree):

```
$ PYTHONDONTWRITEBYTECODE=1 /opt/data/local/comi-hd-repo/venv/bin/python3 tests/test_extract_costumes_fixed.py
=== Extraction Complete ===
Rooms: 1
Costumes: 1
Frames: 1
Fill pixels fixed: 8
Palette modes: {'room': 0, 'rgbs': 0, 'room_direct': 0, 'empty': 0, 'room_palette_raw': 1}
Output: /opt/data/cache/scratch/tmppo3b7snn
.................
----------------------------------------------------------------------
Ran 17 tests in 0.031s

OK
```

Builder-Kommando im Repo mit venv:

```
./venv/bin/python3 tests/test_extract_costumes_fixed.py
```
