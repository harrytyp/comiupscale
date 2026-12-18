# tests-wizard-upscale: Bericht

Branch: `tests-wizard-upscale` (Basis `19e8d6c0`)

## Testdatei

`tests/test_setup_wizard_upscale.py` mit stdlib `unittest`, 15 `def test_...`-Methoden,
kein Netz, kein `subprocess`, kein Kaggle; Dateiarbeit nur unter
`tempfile.TemporaryDirectory()`. `setup_wizard/upscale_backend.py` bleibt unveraendert.

Testnamen:

- `DefaultModelPathTest.test_ends_with_model_file_and_lives_under_repo`
- `BackendSettingsTest.test_empty_upscale_defaults_to_local`
- `BackendSettingsTest.test_missing_upscale_section_defaults_to_local`
- `BackendSettingsTest.test_explicit_kaggle_backend_is_returned`
- `BackendSettingsTest.test_partial_kaggle_dict_is_mixed_with_defaults`
- `BackendSettingsTest.test_empty_backend_falls_back_to_local`
- `UpscaleDirTest.test_unknown_backend_raises_value_error`
- `UpscaleDirTest.test_local_backend_missing_model_raises_file_not_found`
- `UpscaleDirTest.test_local_backend_missing_source_dir_raises_file_not_found`
- `SplitSlugTest.test_owner_name_splits_into_tuple`
- `SplitSlugTest.test_invalid_slugs_raise_value_error`
- `PngNamesTest.test_returns_sorted_png_names_and_ignores_other_files`
- `WriteZipTest.test_writes_given_names_with_prefix_and_same_content`
- `WriteZipTest.test_without_names_uses_sorted_pngs`
- `WriteCodeZipTest.test_contains_setup_wizard_python_entries`

## git diff --stat (Testcommit `8fdeea28`)

```
 tests/test_setup_wizard_upscale.py | 200 +++++++++++++++++++++++++++++++++++++
 1 file changed, 200 insertions(+)
```

## Builder-Pruefung

Kommando:

```
./venv/bin/python3 tests/test_setup_wizard_upscale.py
```

Erwartete Ausgabe: `OK` mit mindestens 10 Tests (15 Tests). Im hiesigen Worktree ohne
`venv/` mit `python3` gegengeprueft:

```
...............
----------------------------------------------------------------------
Ran 15 tests in 0.015s

OK
```
