# Setup-Config-Regeln mit Tests festgehalten (`tests-setup-config`)

Stand 2026-12-18, Branch `tests-setup-config` auf `origin/main` `4e425788` (Briefing-Kopf
`56f5364c` war beim Start bereits in `origin/main` enthalten; `origin/main` stand auf
`4e425788`). Rolle coder: nur `tests/test_setup_config.py` und dieser Bericht neu;
`setup_wizard/config.py` unveraendert, kein Build, kein `cargo`, keine Emulation.

## Ergebnis

- Neue Testdatei `tests/test_setup_config.py` mit **20** `def test_...`-Methoden, stdlib
  `unittest`, Fixturen per `copy.deepcopy(config.DEFAULT_CONFIG)`.
- Testzahl (Python-`def test_` in `tests/*.py`): **vorher 37, nachher 57** (+20).
  Bestehende Dateien unveraendert: `test_alpha_key.py` 3, `test_launcher_contract.py` 8,
  `test_launcher_sicht.py` 6, `test_pack_manifest.py` 5, `test_release_catalog.py` 13,
  `test_release_manifest.py` 2.
- Keine neue Abhaengigkeit, kein Netz, keine Aenderung an `config.yaml` im Repo
  (`save`/`load` laufen ausschliesslich gegen `tempfile.TemporaryDirectory` bzw.
  gepatchten `config.config_path`).

## Testnamen (20)

`ValidateTest`:
1. `test_default_config_has_single_express_warning`
2. `test_complete_express_config_has_no_warnings`
3. `test_unknown_mode_warns`
4. `test_unknown_filter_warns`
5. `test_unknown_edge_warns`
6. `test_unknown_backend_warns`
7. `test_full_mode_without_game_path_warns`
8. `test_full_mode_with_invalid_model_warns`
9. `test_kaggle_backend_without_slugs_and_key_warns`
10. `test_kaggle_backend_with_slugs_and_key_has_no_warnings`

`DeepMergeTest`:
11. `test_missing_key_is_added`
12. `test_nested_dict_is_merged`
13. `test_overlay_wins`
14. `test_lists_are_replaced`

`FmtTest`:
15. `test_express_shows_asset_source_and_hides_upscale_model`
16. `test_bleed_shows_alpha_keyfill`

`LoadTest`:
17. `test_explicit_missing_path_raises_file_not_found`
18. `test_load_without_file_returns_defaults_via_patched_config_path`
19. `test_load_explicit_file_merges_defaults`

`SaveTest`:
20. `test_save_writes_to_patched_temp_config_path`

Die Kaggle-Tests patchen `os.environ` mit
`unittest.mock.patch.dict(os.environ, ..., clear=True)`.

## Befund (Docstring vs. Verhalten, nichts am Produktionscode geaendert)

- `validate(DEFAULT_CONFIG)` ist nicht leer: `DEFAULT_CONFIG` steht auf `mode: express`,
  hat aber keine `assets.*_url`, daher genau eine Warnung. Das ist verhaltenskonform zum
  Code (`:139-141`), aber `DEFAULT_CONFIG` ist damit nicht selbst-valid.
- `validate` ist fuer den Kaggle-Zweig nicht rein: es liest `os.environ["KAGGLE_KEY"]`
  (`:123`). Die Tests halten beide Faelle (gesetzt/nicht gesetzt) mit gepatchter Umgebung
  fest.
- `validate` prueft das Upscale-Modell nur bei `upscale.enabled and mode == "full"`
  (`:132-134`); in `express` ist ein ungueltiges Modell folgenlos. Tests fuer Modell nur
  im `full`-Fall.
- `_deep_merge` (`:147-153`) rekursiert nur, wenn *beide* Seiten ein `dict` sind; Listen
  oder Skalar-vs-Dict werden komplett durch das Overlay ersetzt. Entspricht dem Docstring,
  wird aber als eigene Regel getestet.
- `load()` ohne expliziten Pfad wirft bei fehlender Datei nicht, sondern liefert die
  Defaults; nur ein expliziter fehlender Pfad wirft `FileNotFoundError` (`:81-82`).

## git diff --stat (neue Datei)

```
 tests/test_setup_config.py | 193 +++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 193 insertions(+)
```

## Builder-Pruefung

Im Worktree gibt es kein lokales `venv`; getestet wurde mit dem Venv des Hauptrepos
(`/opt/data/local/comi-hd-repo/venv/bin/python3`, PyYAML vorhanden). Das Builder-Kommando
im Lane-/Hauptrepo ist:

```
venv/bin/python3 tests/test_setup_config.py
```

Ausgabe (Lauf im Worktree, Testpfad derselbe):

```
.........  Config saved → /opt/data/cache/scratch/tmp88sk0n2j/config.yaml
...........
----------------------------------------------------------------------
Ran 20 tests in 0.011s

OK
```

Geprueft: `git diff -- setup_wizard/config.py` ist leer (CRLF unveraendert); nach dem Lauf
ist die echte `config.yaml` nicht im `git status`. Fremde Aenderungen (`opencode.json`,
`run/`, `scummvm/.../FixFiles.bat`) wurden nicht angefasst.
