# Tests `harness/sd_video.py` (`tests/test_sd_video.py`)

Stand: 2026-12-18, Rolle coder, Branch `tests-sd-video`.
Getestet wird `frame_no` und die Auswahl-/Abbruchlogik von `main` mit gemocktem
`best_shift`/`compare_pair` und synthetischen Bildern in `tempfile`-Ordnern.
Keine echten Projektpfade, kein Build, keine Emulation.

## Testzahl

12 `def test_...`-Methoden, stdlib `unittest`.

## Testnamen

1. `test_frame_no_h_praefix`
2. `test_frame_no_mit_pfad`
3. `test_frame_no_ohne_nummer`
4. `test_frame_no_name_mit_raum`
5. `test_main_zu_wenige_argumente`
6. `test_main_leerer_hd_ordner`
7. `test_main_leerer_sd_ordner`
8. `test_main_schreibt_f00000_mit_breite_1200`
9. `test_main_bricht_nach_14_bildern_ab`
10. `test_main_schwelle_verhindert_compare_pair`
11. `test_main_entfernt_alte_f_pngs`
12. `test_main_entfernt_temp_ordner`

## `git diff --stat`

Neu in diesem Commit:

```
 tests/test_sd_video.py | 176 +++++++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 176 insertions(+)
```

Dazu kommt dieser Bericht, `reports/launcher/tests-sd-video-report.md`.
`harness/sd_video.py` bleibt unveraendert.

## Builder-Kommando und Ausgabe

```
./venv/bin/python3 tests/test_sd_video.py
```

```
............
----------------------------------------------------------------------
Ran 12 tests in 0.492s

OK
```

Die Laufzeit-Ausgabe oben stammt aus der Vorabpruefung mit der vorhandenen
Python-Umgebung `/opt/data/local/venv/bin/python3` (der frische Worktree enthaelt
kein lokales `venv/`). Der Builder fuehrt das Kommando mit `./venv/bin/python3`
im Lane-Verzeichnis aus.
