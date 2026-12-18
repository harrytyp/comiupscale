# tests-render-cels

Neue Testdatei `tests/test_render_cels.py` (stdlib `unittest`, `struct`, `zlib`,
`tempfile`, `subprocess`) fuer `scripts/render_cels.py`. Produktionscode nicht veraendert.
Kein Build, keine Emulation, keine schwere Messung; nur der leichte unittest-Lauf mit
synthetischen Temp-PNG/PPM-Dateien. Keine Score-Zahl bewegt (COMI 12 offene Issues /
982 HD-Objekte / 0 fehlende State-Dateien unveraendert).

## Testzahl

12 Tests (alle gruen, `Ran 12 tests in 0.029s` / `OK`).

## Testnamen

`TestReadPng`:
- `test_2x2_rgba_returns_dimensions_ct_and_raw_bytes` — 2x2-PNG, ct=6, ungefilterte
  Rohbytes inkl. Filterbyte zurueck
- `test_rgb_ct_2_is_passed_through` — ct=2 wird durchgereicht
- `test_two_idat_chunks_are_concatenated` — zwei IDAT-Chunks ergeben dasselbe wie ein Chunk

`TestRenderWithBg`:
- `test_opaque_rgba_pixel_returns_exact_rgb` — 1x1 RGBA, Alpha 255
- `test_zero_alpha_uses_default_bg_color` — Alpha 0 -> `(64, 64, 64)`
- `test_alpha_128_white_blends_with_default_bg` — Alpha 128, Weiss, Formel aus dem Code
  (`int(255*alpha + 64*(1-alpha))`, hier 159)
- `test_rgb_ct_2_returns_values_without_blending` — ct=2, 3 Bytes, keine Mischung
- `test_custom_bg_used_for_transparent_pixel` — eigener `bg_color=(1, 2, 3)`
- `test_pixel_past_raw_data_end_uses_bg_color` — Pixel jenseits des Rohdatenendes
- `test_missing_row_pixels_use_bg_and_length_matches_w_times_h` — fehlende Zeile -> BG,
  `len(pixels) == w * h`

`TestWritePpm`:
- `test_write_ppm_header_pixel_bytes_and_return_value` — Header `P6\n2 1\n255\n`,
  6 Pixelbytes in Reihenfolge, Rueckgabe `None`

`TestImportSideEffect`:
- `test_import_does_not_crash_or_create_files` — Import in Subprozess (`-B`, cwd im
  Temp-Ordner), Exitcode 0, nur `cel...`-Status-/NOT-FOUND-Zeilen, keine Datei im
  Temp-Ordner, keine neu angelegten `cel{22,105,188}_on_gray.ppm` unter
  `/opt/data/local/scummvm-build/hd`

Die Testdatei setzt zusaetzlich `sys.dont_write_bytecode = True` und startet den
Import-Subprozess mit `-B`, damit die Pruefung keine `__pycache__`-Dateien ausserhalb des
Temp-Ordners erzeugt.

## Abweichungen / Hinweise

- Docstring: "Render HD costume PNGs with alpha onto a gray background for visual
  inspection." Der Code liest PNG-Scanlines roh und ueberspringt nur das erste Byte je
  Zeile; PNG-Scanline-Filtertypen werden nicht aufgeloest und CRC wird verworfen. Die
  Tests bauen daher PNGs mit Filtertyp 0 (Filterbyte `0x00`); echte gefilterte PNGs
  koennten falsch gerendert werden. Ausserdem schreibt das Skript PPM (`write_ppm`), nicht
  PNG. Produktionscode bleibt unangetastet.
- Im Worktree ist kein `venv/` ausgecheckt; der leichte Lauf wurde mit
  `/opt/data/local/comi-hd-repo/venv/bin/python3` gefahren.

## git diff --stat

Test-Commit `58594395`:

```
 tests/test_render_cels.py | 187 ++++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 187 insertions(+)
```

## Builder-Kommando und Ausgabe

Builder-Kommando im Lane-Verzeichnis mit vorhandenem venv:

```
./venv/bin/python3 tests/test_render_cels.py
```

Erwartete Ausgabe (Ende): `Ran 12 tests ...` und `OK`; zusaetzlich drei `cel...: NOT FOUND`
bzw. Statuszeilen vom Modul-Import. Lokal mit Repo-venv gefahren:

```
$ PYTHONDONTWRITEBYTECODE=1 TMPDIR=/opt/data/cache/scratch \
  /opt/data/local/comi-hd-repo/venv/bin/python3 tests/test_render_cels.py -v
cel22: NOT FOUND at /opt/data/local/scummvm-build/hd/costumes/LFLF_0001_AKOS_0002_aframe_22.png
cel105: NOT FOUND at /opt/data/local/scummvm-build/hd/costumes/LFLF_0001_AKOS_0002_aframe_105.png
cel188: NOT FOUND at /opt/data/local/scummvm-build/hd/costumes/LFLF_0001_AKOS_0002_aframe_188.png
test_import_does_not_crash_or_create_files (...) ... ok
...
----------------------------------------------------------------------
Ran 12 tests in 0.029s

OK
```
