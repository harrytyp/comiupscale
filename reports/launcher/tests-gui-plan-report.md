# test-gui-plan: setup_wizard/gui.py mit unittest festhalten

Branch `tests-gui-plan`, Datei `tests/test_gui_plan.py` (neu), `setup_wizard/gui.py` unveraendert.

## Testzahl und Testnamen (16 Tests, alle gruen)

1. `test_plan_alle_zehn_aktionen_nichtleer`
2. `test_plan_erste_elemente`
3. `test_plan_python_skripte_existieren`
4. `test_plan_install_nutzt_setup_sh`
5. `test_plan_check_pack_argumente`
6. `test_plan_list_packs_argumente`
7. `test_plan_extract_argumente`
8. `test_plan_textures_install_und_update`
9. `test_plan_filtert_leere_strings`
10. `test_plan_unbekannte_aktion_wirft_systemexit`
11. `test_versions_hd_json_gueltig`
12. `test_versions_hd_json_fehlt_oder_kaputt`
13. `test_versions_manifest_mit_und_ohne_v_tag`
14. `test_versions_manifest_ignoriert_kommentar_und_ohne_pipe`
15. `test_versions_manifest_fehlt`
16. `test_self_test_in_diesem_repo`

Abgedeckt: alle zehn Aktionen aus `plan`, `PY`/`bash` als `cmd[0]`, vorhandene Skripte,
Argumente fuer `check_pack`/`list_packs`/`extract`/`textures_install`/`textures_update`,
Filterung leerer Strings, `SystemExit` bei unbekannter Aktion, `versions` mit
`tempfile`-Fixture (`hd.json` gueltig/fehlend/kaputt, Manifest mit `_v`/ohne `_v`,
`#`-Zeilen und Zeilen ohne `|`, fehlendes Manifest) sowie `self_test()` mit fuenf `OK  `-Zeilen.

## git diff --stat

```
 tests/test_gui_plan.py | 176 +++++++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 176 insertions(+)
```

## Builder-Kommando und Ausgabe

Kommando:

```
./venv/bin/python3 tests/test_gui_plan.py
```

Im Lane-Worktree gab es kein `./venv/bin/python3`; zur Syntaxkontrolle lief dieselbe Datei mit
System-`python3`:

```
................
----------------------------------------------------------------------
Ran 16 tests in 0.037s

OK
```

Der Builder muss den Lauf mit `./venv/bin/python3 tests/test_gui_plan.py` im Haupt-Repo
bestaetigen (erwartet: `OK`, 16 Tests). Kein Build, keine Emulation, keine schwere Messung.
