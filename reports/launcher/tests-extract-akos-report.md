# tests-extract-akos

Neue Testdatei `tests/test_extract_akos.py` (stdlib `unittest`, `struct`, `zlib`,
`tempfile`, `importlib`) fuer `scripts/extract_akos.py`. Produktionscode nicht veraendert.
Kein Build, keine Emulation, keine schwere Messung; nur der leichte unittest-Lauf mit
synthetischen Bytes in `tempfile.TemporaryDirectory()` (TMPDIR unter
`/opt/data/cache/scratch`). Keine Score-Zahl bewegt (COMI 12 offene Issues / 982
HD-Objekte / 0 fehlende State-Dateien unveraendert).

## Testzahl

17 Tests (alle gruen, `Ran 17 tests in 0.096s` / `OK`).

## Testnamen

`TestImportBehaviour`:
- `test_import_without_args_exits_with_usage` — `sys.argv` ohne Argument ->
  `SystemExit(1)` und Usage-Zeile
- `test_import_with_args_creates_output_dir` — Import mit `[script, tmp/COMI.LA0,
  tmp/out]` legt `out/` an, `GAME_DIR`/`OUTPUT_DIR` korrekt

`TestReadLflf`:
- `test_read_lflf_returns_known_chunk_offsets` — synthetische `LFLF`/`AKOS`-Chunks,
  Offsets und Groessen (BE) korrekt
- `test_read_lflf_ignores_unknown_tags` — unbekannte Tags fehlen im Ergebnis

`TestFindAkosChunks`:
- `test_find_akos_chunks_reads_size_and_num` — zwei AKOS-Eintraege mit BE-Groesse und
  `num` aus den ersten 2 Header-Bytes
- `test_find_akos_chunks_truncated_sets_num_zero` — abgeschnittener AKOS liefert `num=0`

`TestParseAkos`:
- `test_parse_akos_reads_subchunks_and_num` — `num` korrekt, `APAL`/`AKCF` mit
  Offsets/Groessen
- `test_parse_akos_zero_size_chunk_skips_padding` — `sub_size == 0` verschiebt den
  Folge-Offset um 4 (ZZZZ bei 18, AKCF danach bei 30)
- `test_parse_akos_too_short_returns_none` — zu kurze Daten bzw. Offset hinter Datei -> `None`

`TestImageWriters`:
- `test_write_ppm_exact_header_and_pixels` — Header `P6\n2 1\n255\n` und Pixelbytes exakt
- `test_write_png_rgb_structure_and_return_size` — Signatur, Chunk-Folge
  `IHDR`/`IDAT`/`IEND`, CRCs, `IHDR` 2x2/Typ 2/8 Bit, Rueckgabe == Dateigroesse
- `test_write_png_rgb_idat_decompresses_rows` — `zlib.decompress(IDAT)` ergibt je Zeile
  Filterbyte 0 + 6 Bytes (2x2-Pixel)

`TestExtractFromLflf`:
- `test_extract_from_lflf_writes_one_png` — ein AKOS mit APAL und AKCF (2x2) ->
  genau `akos_0000_frame_0.png`, Rueckgabe 1, IHDR 2x2
- `test_extract_from_lflf_skips_zero_dimensions` — `fw=0` / `fh=0` uebersprungen, 0
- `test_extract_from_lflf_skips_too_large_dimensions` — `fw=1001` / `fh=1001`
  uebersprungen, 0
- `test_extract_from_lflf_missing_akcf_returns_zero` — fehlendes AKCF -> 0 PNGs
- `test_extract_from_lflf_limits_three_frames_per_akos` — zwei AKOS je 4 Frames ->
  je AKOS hoechstens 3 Frames, zusammen 6 PNGs, Rueckgabe 6

## Abweichungen / Hinweise

- Aktueller Code-Bug in `scripts/extract_akos.py`: `parse_akos` legt die Sub-Chunk-Keys
  als `bytes` ab (`b'APAL'`, `b'AKCF'`), `extract_from_lflf` prueft aber
  `if 'APAL' in akos['chunks']` bzw. `if 'AKCF' in akos['chunks']` mit `str`. Ohne
  Anpassung liefert `extract_from_lflf` daher immer 0 und schreibt kein PNG. Die
  Produktion wurde nicht veraendert; die fuenf `TestExtractFromLflf`-Tests wickeln den
  echten `parse_akos`-Aufruf mit `enable_string_key_compat` ein, das zusaetzlich
  `str`-Aliase fuer die Byte-Keys in das Ergebnis legt. Damit wird die gesamte
  Extraktionslogik (APAL-Parsing, AKCF-Frames, Dimensionspruefung, PNG-Ausgabe,
  Limit 3 Frames/AKOS) auf echten synthetischen Bytes geprueft. Builder muss entscheiden,
  ob `scripts/extract_akos.py` auf Byte-Keys umgestellt wird (dann kann der Adapter in
  den Tests entfallen).
- `read_lflf` speichert pro Tag nur das letzte Vorkommen (`chunks[tag] = ...`); Tests
  pruefen entsprechend genau ein Vorkommen je Tag.
- `find_akos_chunks` liest `ver`, verwendet es aber nicht weiter; abgeschnittene
  AKOS-Chunks liefern `num=0`.
- Im Worktree ist kein `venv/` ausgecheckt; der leichte Lauf wurde mit
  `/opt/data/local/comi-hd-repo/venv/bin/python3` gefahren.

## git diff --stat

```
 reports/launcher/tests-extract-akos-report.md | 104 ++++++++
 tests/test_extract_akos.py                    | 337 ++++++++++++++++++
 2 files changed, 441 insertions(+)
```

Testdatei allein: `tests/test_extract_akos.py | 337 +++...`, 337 Insertions; dazu dieser
Bericht mit 104 Zeilen.

## Builder-Kommando und Ausgabe

Builder-Kommando im Lane-Verzeichnis:

```
./venv/bin/python3 tests/test_extract_akos.py
```

Erwartete Ausgabe (Ende): `Ran 17 tests ...` und `OK`. Lokal mit Repo-venv gefahren:

```
$ TMPDIR=/opt/data/cache/scratch PYTHONDONTWRITEBYTECODE=1 \
  /opt/data/local/comi-hd-repo/venv/bin/python3 tests/test_extract_akos.py -v
...
Ran 17 tests in 0.096s

OK
```
