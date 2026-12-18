# tests-check-masks-and-old

Neue Testdatei `tests/test_check_masks_and_old.py` (stdlib `unittest`, `tempfile`, `pathlib`,
`unittest.mock`, `io`, `contextlib`, dazu `PIL`) fuer `harness/check_masks_and_old.py`.
`harness/check_masks_and_old.py` bleibt unveraendert. Kein Build, keine Emulation, keine
schwere Messung; nur der leichte unittest-Lauf mit winzigen synthetischen PNGs. Die echten
HD-Ordner und `/tmp` werden nie gelesen. COMI bleibt bei 12 offenen Issues / 982 HD-Objekten
/ 0 fehlenden State-Dateien (`data/agent-runs/scores.md` unveraendert).

## Testzahl

20 `def test_...`-Methoden, alle gruen (`Ran 20 tests in 0.320s` / `OK`).

## Testnamen

`MagentaShareTest` (4x2-PNGs in `tempfile.TemporaryDirectory()`):
- `test_all_magenta_4x2_returns_100_and_size` — alles `(255,0,255)` -> `100.0`, `size == (4,2)`
- `test_all_black_returns_0` — alles `(0,0,0)` -> `0.0`
- `test_pixel_201_79_201_counts` — ein Pixel von 8 -> `12.5`
- `test_pixel_200_0_255_does_not_count` — ein Pixel von 8 -> `0.0`
- `test_pixel_255_0_200_does_not_count` — ein Pixel von 8 -> `0.0`
- `test_pixel_255_0_201_counts` — ein Pixel von 8 -> `12.5` (siehe Hinweis unten)
- `test_pixel_255_80_255_does_not_count` — ein Pixel von 8 -> `0.0`
- `test_pixel_255_0_255_counts` — ein Pixel von 8 -> `12.5`
- `test_rgba_alpha_does_not_change_share` — RGBA mit Alpha 0/200 gegen RGB-Vorlage: gleicher
  Anteil `50.0`, gleiche Groesse `(4,2)`
- `test_palette_mode_matches_rgb_share` — Palettenbild `mode="P"` liefert denselben Anteil wie
  das RGB-Bild (`50.0`)

`MainTest` (`HD` per `mock.patch.object(mod, "HD", tmpdir)`, `/tmp`-Globs per
`mock.patch.object(mod.glob, "glob", ...)`, Ausgabe per `redirect_stdout`):
- `test_two_folders_with_50_percent_magenta_each` — je ein 4x2-PNG mit 50 % Magenta in
  `objects_layers` und `objects` -> zweimal `1 von 1 geprueft, 1 mit ueber 2% Magenta`,
  `schlimmster Fall: ... 50.0% 4x2`, `main()` liefert `None`
- `test_2x2_all_magenta_is_100_percent` — 2x2 komplett Magenta -> `100.0% 2x2`
- `test_threshold_not_exceeded_gives_no_worst_line` — 1 von 100 Pixeln Magenta (1.0 %) ->
  `0 mit ueber 2% Magenta`, keine `schlimmster Fall`-Zeile
- `test_missing_folders_print_keine_dateien_twice` — beide Ordner leer -> zwei Zeilen
  `keine Dateien`, keine Ausnahme, `None`
- `test_corrupt_png_prints_error_and_continues` — `x.png` mit `b"kein png"` -> `  Fehler bei
  x.png:` in der Ausgabe, `1 von 1 geprueft, 0 mit ueber 2% Magenta`, kein `schlimmster Fall`
- `test_240_files_sample_every_second_120_of_240` — 240 Dateien, `step == 2` -> `120 von 240
  geprueft`
- `test_121_files_step_one_checks_all_121` — 121 Dateien, `step == 1` -> `121 von 121 geprueft`
- `test_120_files_checks_all_120` — 120 Dateien, `step == 1` -> `120 von 120 geprueft`
- `test_point6_prints_zero_for_rooms_16_and_20` — leere `/tmp`-Suche -> `Raum 16: 0 Bilder
  gefunden` und `Raum 20: 0 Bilder gefunden`
- `test_point6_prints_middle_picture_of_fake_found_list` — erfundene `hd_fg`-Liste mit 5
  Eintraegen -> `Raum 16: 5 Bilder gefunden` und mittlere Datei `found[2]`
  (`/tmp/hd_fg/raum16_c.ppm`) gedruckt

## Hinweise zur Ausgangslage

- Die Vorgabe nannte `(255, 0, 201)` als Nichttreffer; der Produktionscode prueft aber
  `b > 200`, also zaehlt `b == 201` tatsaechlich. Der Test haelt das echte Verhalten fest
  (`test_pixel_255_0_201_counts`) und prueft die echte Blau-Grenze mit `(255, 0, 200)` als
  Nichttreffer.
- Bei einer kaputten Datei zaehlt `main()` sie in `len(sampled)` als "geprueft", obwohl
  `magenta_share` mit `Exception` uebersprungen wird; die Ausgabe lautet daher
  `1 von 1 geprueft, 0 mit ueber 2% Magenta`. Der Test haelt auch das fest.

## git diff --stat

Test-Commit (nur neue Testdatei):

```
 tests/test_check_masks_and_old.py | 261 ++++++++++++++++++++++++++++++++++++++
 1 file changed, 261 insertions(+)
```

## Builder-Kommando und Ausgabe

Builder-Kommando im Lane-Verzeichnis mit vorhandenem venv:

```
./venv/bin/python3 tests/test_check_masks_and_old.py
```

Lokal mit Repo-venv gefahren (Worktree hat kein `./venv`):

```
$ PYTHONDONTWRITEBYTECODE=1 TMPDIR=/opt/data/cache/scratch \
  /opt/data/local/comi-hd-repo/venv/bin/python3 tests/test_check_masks_and_old.py
....................
----------------------------------------------------------------------
Ran 20 tests in 0.320s

OK
```

Erwartete Ausgabe (Ende): `Ran 20 tests ...` und `OK`.
