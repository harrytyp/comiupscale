# Testbericht: `tests/test_upscale_fonts_esrgan.py`

Datum: 2026-12-18
Branch: `tests-upscale-fonts-esrgan` (Basis `origin/main` `c1c422b7`, enthaelt `b57124c7`)
Rolle: coder (kein Build, keine Emulation, kein torch-Lauf, keine schwere Messung)

## Aenderungen

- Neu: `tests/test_upscale_fonts_esrgan.py` (stdlib `unittest`, `unittest.mock`,
  `tempfile`, echte `PIL`/`numpy`; `torch`, `spandrel` und das Modell als Attrappen
  in `sys.modules`).
- `scripts/upscale_fonts_esrgan.py` bleibt unveraendert.

## Testzahl und Testnamen

12 Testmethoden in `UpscaleFontsEsrganTest`:

1. `test_output_filename_mode_and_4x_size_16x16`
2. `test_second_size_32x24_scales_to_128x96`
3. `test_constant_rgb_output_has_equal_channels`
4. `test_alpha_comes_from_source_mask_with_4x_size`
5. `test_dst_created_including_missing_parent`
6. `test_skip_folder_without_chars_png`
7. `test_non_matching_folders_ignored_and_literal_sorted_order`
8. `test_model_loader_and_model_lifecycle`
9. `test_set_num_threads_uses_cpu_count`
10. `test_set_num_threads_falls_back_to_4_when_cpu_count_none`
11. `test_main_returns_none`
12. `test_fewer_than_three_args_raises_index_error`

Abgedeckt: Zielname `FONT<N>.NUT_chars.png`, 4x-Skalierung beider Achsen
(16x16 -> 64x64, 32x24 -> 128x96), RGBA-Modus, konstantes RGB-Netzausgangsbild
mit gleichen Kanaelen, Alpha aus Quell-Alpha per 4x-LANCZOS, `dst` mit fehlender
Elternstufe, Skip-Regel `FONT2 (no chars.png)`, Ignorieren von `XFONT3`/`MYFONT4`,
sortierte Reihenfolge `FONT10` vor `FONT9`, `ModelLoader().load_from_file` genau
einmal mit `model_path`, `model.cpu()`/`model.eval()`/`torch.no_grad()`,
`torch.set_num_threads(os.cpu_count() or 4)` in beiden Faellen, Rueckgabe `None`,
`IndexError` bei `len(argv) == 2`.

## git diff --stat (neue Testdatei, vor Commit)

```
 tests/test_upscale_fonts_esrgan.py | 329 +++++++++++++++++++++++++++++++++++++
 1 file changed, 329 insertions(+)
```

Der neue Bericht `reports/launcher/tests-upscale-fonts-esrgan-report.md` kommt
zusammen mit der Testdatei in den Commit.

## Builder-Pruefung

Kommando im Lane-Verzeichnis:

```
./venv/bin/python3 tests/test_upscale_fonts_esrgan.py -v
```

Erwartete Ausgabe (Ende):

```
Ran 12 tests in 0.124s

OK
```

Der Coder hat die Datei nur mit dem vorhandenen Repo-Interpreter
(`/opt/data/local/comi-hd-repo/venv/bin/python3`, `PYTHONDONTWRITEBYTECODE=1`)
laufen lassen; 12 Tests, `OK`. Kein torch-/spandrel-Import, kein Modell geladen.
Der Builder soll den Lauf im Lane-Verzeichnis mit dem Build-Wrapper bestaetigen.

## Offene Scores

Keine Score-Zahl bewegt sich: COMI 12 offene Issues / 982 HD-Objekte / 0 fehlende
State-Dateien (`data/agent-runs/scores.md`, Stand 2026-12-18T12:43:52Z).
