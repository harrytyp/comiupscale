# Bericht `tests-ab-scroll`: unittest fuer `harness/ab_scroll.py`

Datum: 2026-12-18
Branch: `tests-ab-scroll`
Rolle: coder

Neue Testdatei: `tests/test_ab_scroll.py` (12 `def test_...`-Methoden).
`harness/ab_scroll.py` und `harness/ab_compare.py` bleiben unveraendert.
Keine echten Dumps, keine Emulation, kein Build noetig.

## Testnamen

- `RoomOfTests.test_room_of_extracts_number_from_ref_and_hd_names`
- `RoomOfTests.test_room_of_returns_minus_one_without_pattern`
- `FrameNoTests.test_frame_no_extracts_leading_letter_and_digits`
- `FrameNoTests.test_frame_no_returns_zero_without_leading_letter_and_digits`
- `FrameNoTests.test_frame_no_uses_basename_only`
- `AnalysePairTests.test_analyse_pair_identical_images_has_zero_shift_and_valid_ranges`
- `AnalysePairTests.test_analyse_pair_upscales_ref_to_hd_height_and_width`
- `AnalysePairTests.test_analyse_pair_shifted_hd_differs_from_unshifted`
- `MainTests.test_main_with_fewer_than_four_arguments_returns_one_and_skips_analysis`
- `MainTests.test_main_with_empty_dirs_returns_one_and_prints_keine_paare`
- `MainTests.test_main_with_matching_ppm_pair_writes_csv_header_and_row`
- `MainTests.test_main_with_patched_analysis_and_videodir_calls_montage`

## `git diff --stat`

```
 tests/test_ab_scroll.py | 199 ++++++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 199 insertions(+)
```

## Builder-Kommando und Ausgabe

```
./venv/bin/python3 tests/test_ab_scroll.py
```

Im frischen Worktree fehlt `./venv`; die Testdatei wurde mit dem vorhandenen
Repo-Interpreter geprueft (`PYTHONDONTWRITEBYTECODE=1 /opt/data/local/comi-hd-repo/venv/bin/python3 -B tests/test_ab_scroll.py -v`):

```
Ran 12 tests in 0.340s

OK
```

Der Builder muss mit `./venv/bin/python3 tests/test_ab_scroll.py` erneut `OK`
(12 Tests) bestaetigen.
