# Testbericht: sd_vs_hd_diff Raw-Dump-Auswertung

Datum: 18.12.2026
Branch: `tests-sd-hd-diff` (Basis `origin/main`, Kopf 4e425788; Auftragsstand 56f5364c)
Rolle: coder

## Ergebnis

`tests/test_sd_hd_diff.py` legt die Lese- und Auswertregeln von
`scripts/sd_vs_hd_diff.py` mit 9 stdlib-`unittest`-Tests fest. Alle Raw-Dateien
liegen in `tempfile.TemporaryDirectory()` und werden danach aufgeraeumt; keine
Fixtures im Repo, keine Datei ueber 100 KB. `scripts/sd_vs_hd_diff.py` und alle
anderen Produktionsdateien bleiben unveraendert.

## Testnamen (9)

- `test_load_raw_rgba_too_short_returns_none`
- `test_load_raw_rgba_4x2_returns_two_rows_of_four_tuples`
- `test_analyze_diff_all_gray`
- `test_analyze_diff_single_red_pixel`
- `test_analyze_diff_red_threshold_boundary`
- `test_analyze_diff_short_file_returns_none`
- `test_print_report_none_shows_keine_daten`
- `test_print_report_with_result_shows_bbox_and_grid`
- `test_save_png_writes_2x2_png`

## Abgedeckte Regeln

- `load_raw_rgba`: zu kurze Datei liefert `None` (Warnung auf stdout); 4x2-Bild aus
  32 Bytes liefert 2 Zeilen a 4 RGBA-Tupel in Dateireihenfolge.
- `analyze_diff`: alles grau -> `changed` 0, `pct` 0.0, `bbox` `None`; ein roter
  Pixel in 8x8 -> `changed` 1, `pct` 1.5625, `bbox` `(3,1,3,1)`, genau eine
  Rasterzelle; Schwelle exklusiv `r > 200 and g < 50 and b < 50` ((200,50,50)
  zaehlt nicht, (201,49,49) schon); fehlende/zu kurze Diff- oder SD-Datei -> `None`.
- `print_report`: `None` -> Ausgabe enthaelt `KEINE DATEN`; Ergebnisausgabe enthaelt
  Frame, BBox und Prozentwert.
- `save_png`: schreibt eine 2x2-PNG (Signatur und IHDR-Groesse geprueft) und
  liefert `True` (Pillow im venv vorhanden).

## Befund (nicht geaendert)

`analyze_diff` laedt `sd_path` per `load_raw_rgba` und prueft es nur auf `None`
(Z. 43/45); die Pixel aus `sd` werden danach nicht ausgewertet. Der Test
`test_analyze_diff_short_file_returns_none` haelt diese Regel fest.

## git diff --stat

```
 reports/launcher/tests-sd-hd-diff-report.md |  73 +++++++++++++
 tests/test_sd_hd_diff.py                    | 160 ++++++++++++++++++++++++++++
 2 files changed, 233 insertions(+)
```

## Builder-Kommando und Ausgabe

Im Lane-Worktree:

```
/opt/data/local/comi-hd-repo/venv/bin/python3 tests/test_sd_hd_diff.py
```

Ausgabe:

```
.........
----------------------------------------------------------------------
Ran 9 tests in 0.138s

OK
```

Der Builder kann denselben Aufruf mit `venv/bin/python3 tests/test_sd_hd_diff.py`
aus dem Worktree wiederholen. Kein Build, keine Emulation, kein Netz.
