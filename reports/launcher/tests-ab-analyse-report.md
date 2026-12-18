# tests-ab-analyse: Regeln von harness/ab_analyse.py mit unittest

Stand: 2026-12-18. Neue Datei: `tests/test_ab_analyse.py` (166 Zeilen).
`harness/ab_analyse.py` bleibt unveraendert.

## Testzahl

15 `def test_...`-Methoden, lokal gruen (`Ran 15 tests in 0.072s`, `OK`).
Verwendet: `/opt/data/local/comi-hd-repo/venv/bin/python3` (Worktree-venv ist im
sparsen Worktree nicht ausgecheckt).

## Testnamen

- `AnalyseTests.test_analyse_synthetic_ppms_returns_expected_structure`
- `BlockinessTests.test_blockiness_block_doubled_image_all_true`
- `BlockinessTests.test_blockiness_marks_deviating_pixel_false`
- `BlockinessTests.test_blockiness_truncates_to_factor_multiple`
- `BoxesTests.test_boxes_single_block_below_min_area_returns_empty`
- `BoxesTests.test_boxes_single_block_min_area_one_returns_rect`
- `BoxesTests.test_boxes_two_separate_blocks_larger_first`
- `ClassifyTests.test_classify_alignment_only_when_reliable`
- `ClassifyTests.test_classify_alignment_requires_offset_above_two`
- `ClassifyTests.test_classify_combines_hits_with_comma`
- `ClassifyTests.test_classify_ohne_hd_at_threshold`
- `ClassifyTests.test_classify_unauffaellig_and_nicht_bewertbar`
- `ClassifyTests.test_classify_verdeckt_at_threshold`
- `SeverityTests.test_severity_with_reliable_adds_offset`
- `SeverityTests.test_severity_without_reliable_ignores_offset`

## git diff --stat (der Commit-Aenderung)

```
 reports/launcher/tests-ab-analyse-report.md |  65 +++++++++++
 tests/test_ab_analyse.py                    | 166 ++++++++++++++++++++++++++++
 2 files changed, 231 insertions(+)
```

## Builder-Kommando und Ausgabe

Kommando im Lane-Worktree (Builder):

```
./venv/bin/python3 tests/test_ab_analyse.py
```

Erwartete Ausgabe (lokal mit der Python-Umgebung des Haupt-Repos geprueft):

```
----------------------------------------------------------------------
Ran 15 tests in 0.072s

OK
```

## Hinweise fuer den Builder

- Kein Build, kein `cargo`, keine Emulation, kein `subprocess`, kein Netz.
- `analyse` wird nur mit kleinen einfarbigen PPMs (32x32 -> 64x64) unter
  `tempfile.TemporaryDirectory()` aufgerufen; `main()` wird nicht aufgerufen.
- `harness/` wird fuer den Import in `sys.path` gelegt, damit `ab_compare` daneben
  gefunden wird.
- Kleine Abweichung zwischen Docstring und Code (nicht geaendert):
  `blockiness` beschreibt einen "Anteil Pixel", liefert aber ein Bool-Array mit
  `True` je Rasterzelle. `boxes` spricht von "(Kachelkoordinaten)", liefert aber
  bereits mit `BLOCK` multiplizierte Pixelkoordinaten.
