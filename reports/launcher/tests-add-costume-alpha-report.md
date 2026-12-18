# tests-add-costume-alpha

Neue Testdatei `tests/test_add_costume_alpha.py` (stdlib `unittest`, `numpy`, `PIL`,
`tempfile`, `unittest.mock`) fuer `scripts/add_costume_alpha.py`. Produktionscode bleibt
unveraendert. Kein Build, keine Emulation, keine schwere Messung; geprueft wurde nur der
leichte unittest-Lauf mit synthetischen Temp-PNGs. Keine Score-Zahl bewegt (COMI 12 offene
Issues / 982 HD-Objekte / 0 fehlende State-Dateien unveraendert).

## Testzahl

15 `def test_...`-Methoden, alle gruen (`Ran 15 tests in 5.008s` / `OK`).

## Testnamen

`ScanMaskTest`:
- `test_border_zero_and_interior_one` — 4x4-P-Bild, Randindex 0, Mitte 1 -> `bg_idx == 0`,
  Maske Innen 1 / Rand 0, `len(mask_bytes) == w*h == 16`, Rueckgabe `(fname, bytes, (4,4), 0)`
- `test_border_majority_nonzero_is_background` — Rand 255, Mitte 7 -> `bg_idx == 255`,
  Maske Innen 1 / Rand 0
- `test_rgb_image_returns_none` — RGB-Bild (`mode != 'P'`) -> `None`
- `test_missing_file_returns_none` — fehlende Datei -> `None`
- `test_orig_size_is_image_size` — 5x3-P-Bild -> `orig_size == (5, 3)`, Bytes `15`

`CompositeSingleTest`:
- `test_same_size_writes_rgba_alpha_matches_and_rgb_unchanged` — RGB-HD 2x2 plus uint8-Maske
  2x2 -> `True`, Datei RGBA, Alpha == Maske, RGB unveraendert
- `test_mismatched_mask_is_scaled_to_hd_size` — 2x2-Maske auf 4x4-HD -> `True`, Alpha-Form
  `(4, 4)`, RGBA, RGB unveraendert
- `test_missing_hd_file_returns_false` — fehlende HD-Datei -> `False`, nichts angelegt
- `test_corrupt_hd_file_returns_false` — kaputte HD-Datei -> `False`, Datei bleibt unberuehrt

`BatchResizeMasksTest` (Fake-`torch`-Modul in `sys.modules`):
- `test_empty_records_return_two_empty_dicts` — `batch_resize_masks([], ...)` -> `({}, {})`,
  kein `pad`/`interpolate`-Aufruf
- `test_pads_to_max_size_and_returns_4x_sizes` — Masken 2x3 und 4x2 -> Pad auf max 4x3,
  `pad`-Tupel `(0,2,0,0)` bzw. `(0,0,0,1)`, ein `interpolate` auf `(12,16)`, `bilinear`,
  `align_corners=False`, `hd_sizes == {"klein.png": (8,12), "breit.png": (16,8)}`, Werte 0/255
- `test_forwards_device_to_batched_tensor` — `device="cuda"` wird an `.to()` gegeben,
  `hd_sizes == {"a.png": (8,8)}`

`MainTest` (gepatchte Modulkonstanten `SRC`/`HD`, `sys.argv`, Temp-Ordner):
- `test_composites_png_and_prints_summary` — 5x5-P-Bild plus 20x20-RGB-HD mit
  `--workers 1 --no-gpu` und gepatchtem `batch_resize_masks` -> HD wird RGBA mit
  erwartetem Alpha (Ecken 0, Mitte 255), Ausgabe enthaelt `Device: cpu` und
  `Costumes: 1/1 alpha masks applied`
- `test_missing_source_prints_message_without_traceback` — fehlendes `SRC` druckt
  `Source not found: <pfad>`, `main()` liefert `None`, kein `Traceback`, `HD` nicht angelegt
- `test_no_gpu_forces_cpu_device` — `--device cuda --no-gpu --workers 1` -> `Device: cpu`,
  `Costumes: 0/0 alpha masks applied`, `batch_resize_masks([], device="cpu")`

Alle Testdateien liegen ausschliesslich unter `tempfile.TemporaryDirectory()`; nichts aus
`assets/`, `hd/` oder `release/` wird gelesen oder geschrieben.

## Abweichungen / Hinweise

- Docstring von `batch_resize_masks` (`:58-59`) sagt Rueckgabe `dict of {fname:
  resized_mask_array}`; der Code gibt aber ein Tupel `(results, hd_sizes)` zurueck
  (`:117`). Die Tests pruefen das tatsaechliche Tupel.
- `main()` wertet `--no-gpu` erst nach der `--device auto`-Aufloesung aus (`:166-185`),
  daher kann `--no-gpu` vorher trotzdem `torch`/`torch_directml` importieren. Bei
  `--device cuda --no-gpu` wird kein Auto-Probe ausgefuehrt.
- `scan_mask` schliesst das geoeffnete Bild nicht; der Testlauf meldet eine
  `ResourceWarning` bei `test_rgb_image_returns_none`, bleibt aber gruen.
- In `test_mismatched_mask_is_scaled_to_hd_size` wird `mask_arr` an
  `np.array(mask_img.resize(...))` uebergeben; das Ergebnis ist wie im Produktionscode
  wieder ein `uint8`-Array in HD-Groesse.
- Im Worktree ist kein `./venv` ausgecheckt; der leichte Lauf wurde mit dem Python aus dem
  Haupt-Repo gefahren (`PYTHONDONTWRITEBYTECODE=1`, `TMPDIR=/opt/data/cache/scratch`).

## git diff --stat

Test-Commit `bb5a29bc`:

```
 tests/test_add_costume_alpha.py | 419 ++++++++++++++++++++++++++++++++++++++++
 1 file changed, 419 insertions(+)
```

## Builder-Kommando und Ausgabe

Builder-Kommando im Lane-Verzeichnis mit vorhandenem venv:

```
./venv/bin/python3 tests/test_add_costume_alpha.py
```

Erwartete Ausgabe (Ende): `Ran 15 tests ...` und `OK`. Lokal mit Repo-venv gefahren:

```
$ PYTHONDONTWRITEBYTECODE=1 TMPDIR=/opt/data/cache/scratch \
  /opt/data/local/comi-hd-repo/venv/bin/python3 tests/test_add_costume_alpha.py -v
...
test_border_zero_and_interior_one (...) ... ok
...
----------------------------------------------------------------------
Ran 15 tests in 5.008s

OK
```
