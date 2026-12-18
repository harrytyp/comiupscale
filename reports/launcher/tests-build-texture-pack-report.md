# Tests fuer `scripts/build_texture_pack.py`

Branch: `tests-build-texture-pack` (Basis `df52b4d7`)

Neue Testdatei: `tests/test_build_texture_pack.py` (stdlib `unittest`, `zipfile`, `tempfile`).
`scripts/build_texture_pack.py` bleibt unveraendert. Keine Abweichungen zwischen Code und
Erwartung festgestellt.

## Testzahl

14 Tests, alle gruen (`Ran 14 tests ... OK`).

Testnamen:

1. `test_objects_zip_genau_sortierte_eintraege`
2. `test_default_folders_nimmt_objects_und_objects_layers`
3. `test_default_folders_meldet_fehlendes_objects_layers`
4. `test_unterordner_datei_wird_nicht_eingepackt`
5. `test_unterordner_selbst_erzeugt_keinen_eintrag`
6. `test_nicht_png_direkt_im_ordner_wird_mitgenommen`
7. `test_object_map_json_in_wurzel_wird_eingepackt`
8. `test_ohne_object_map_json_fehlt_der_eintrag`
9. `test_object_map_json_im_unterordner_zaehlt_nicht`
10. `test_eintraege_sind_zlib_deflated`
11. `test_abschlusszeile_enthaelt_gesamtanzahl`
12. `test_abschlusszeile_zaehlt_object_map_mit`
13. `test_fehlender_ordner_meldet_fehlt_und_leeres_zip`
14. `test_zeile_je_ordner_zeigt_anzahl`

Abgedeckt: Arcnames `hd/<folder>/<name>`, Sortierung, Default-Folders inkl. `fehlt:`-Meldung,
Ausschluss von Unterordnern und deren Dateien, Mitnahme von Nicht-PNG-Dateien, Einbindung von
`object_map.json` nur aus der Wurzel, `ZIP_DEFLATED` (`compress_type == 8`), Abschlusszeile mit
Gesamtzahl. Alle Laeufe nutzen ausschliesslich `tempfile.TemporaryDirectory()`; kein Schreiben
nach `release/`, `hd/` oder `/opt/data/dist`.

## git diff --stat

```
 tests/test_build_texture_pack.py | 160 +++++++++++++++++++++++++++++++++++++++
 1 file changed, 160 insertions(+)
```

(Der Commit enthaelt zusaetzlich diesen Bericht.)

## Builder-Kommando und Ausgabe

Im Worktree war kein `venv/` ausgecheckt; die Testdatei wurde mit dem System-`python3` geprueft.
Der Builder faehrt das vorgegebene Kommando:

```
./venv/bin/python3 tests/test_build_texture_pack.py
```

Ausgabe des Coder-Laufs (`python3 tests/test_build_texture_pack.py`, identischer Code):

```
test_abschlusszeile_enthaelt_gesamtanzahl (__main__.BuildTexturePackTest.test_abschlusszeile_enthaelt_gesamtanzahl) ... ok
test_abschlusszeile_zaehlt_object_map_mit (__main__.BuildTexturePackTest.test_abschlusszeile_zaehlt_object_map_mit) ... ok
test_default_folders_meldet_fehlendes_objects_layers (__main__.BuildTexturePackTest.test_default_folders_meldet_fehlendes_objects_layers) ... ok
test_default_folders_nimmt_objects_und_objects_layers (__main__.BuildTexturePackTest.test_default_folders_nimmt_objects_und_objects_layers) ... ok
test_eintraege_sind_zlib_deflated (__main__.BuildTexturePackTest.test_eintraege_sind_zlib_deflated) ... ok
test_fehlender_ordner_meldet_fehlt_und_leeres_zip (__main__.BuildTexturePackTest.test_fehlender_ordner_meldet_fehlt_und_leeres_zip) ... ok
test_nicht_png_direkt_im_ordner_wird_mitgenommen (__main__.BuildTexturePackTest.test_nicht_png_direkt_im_ordner_wird_mitgenommen) ... ok
test_object_map_json_im_unterordner_zaehlt_nicht (__main__.BuildTexturePackTest.test_object_map_json_im_unterordner_zaehlt_nicht) ... ok
test_object_map_json_in_wurzel_wird_eingepackt (__main__.BuildTexturePackTest.test_object_map_json_in_wurzel_wird_eingepackt) ... ok
test_objects_zip_genau_sortierte_eintraege (__main__.BuildTexturePackTest.test_objects_zip_genau_sortierte_eintraege) ... ok
test_ohne_object_map_json_fehlt_der_eintrag (__main__.BuildTexturePackTest.test_ohne_object_map_json_fehlt_der_eintrag) ... ok
test_unterordner_datei_wird_nicht_eingepackt (__main__.BuildTexturePackTest.test_unterordner_datei_wird_nicht_eingepackt) ... ok
test_unterordner_selbst_erzeugt_keinen_eintrag (__main__.BuildTexturePackTest.test_unterordner_selbst_erzeugt_keinen_eintrag) ... ok
test_zeile_je_ordner_zeigt_anzahl (__main__.BuildTexturePackTest.test_zeile_je_ordner_zeigt_anzahl) ... ok

----------------------------------------------------------------------
Ran 14 tests in 0.029s

OK
```
