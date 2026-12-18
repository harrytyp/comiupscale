# tests-root-fix Report

Datum: 2026-12-18
Branch: `tests-root-fix`
Basis: `origin/main` / `df52b4d7`

## Ergebnis

- Neue Testdatei: `tests/test_root_fix.py`
- Testrahmen: stdlib `unittest` (11 Testmethoden)
- `scripts/test_root_fix.py` und Produktionscode unveraendert.
- Kein Push, kein Merge, kein Tag, keine Assets geloescht.

## Testnamen

1. `TestLoadRaws.test_groups_by_room_and_returns_basename_bytes`
2. `TestLoadRaws.test_ignores_entries_outside_objects`
3. `TestLoadRaws.test_ignores_non_png_under_objects`
4. `TestLoadRaws.test_direct_file_under_objects_is_included`
5. `TestLoadRaws.test_empty_zip_returns_empty_dict`
6. `TestLoadRaws.test_room_key_is_part_before_first_underscore`
7. `TestLoadRaws.test_limit_per_room_is_not_applied_in_load_raws`
8. `TestTrnsRoundtrip.test_save_with_mask_writes_transparency_index`
9. `TestTrnsRoundtrip.test_mask_from_transparency_roundtrip`
10. `TestMainSmallRun.test_small_run_without_hd_returns_and_prints_sections`
11. `TestMainSmallRun.test_small_run_without_samples_does_not_write_sheet`

## Abweichung in der Erwartung (nur Bericht)

Die Auftragsbeschreibung erwartete fuer `objects/abc.png` den Schluessel `abc`.
`load_raws` bildet den Schluessel aber als `os.path.basename(n).split("_")[0]`, also
inklusive Endung -> `abc.png`. Der Test haelt das tatsaechliche Verhalten fest;
Produktionscode wurde nicht angefasst.

`load_raws(limit_per_room=...)` begrenzt nicht; die Begrenzung erfolgt erst in `main`
per `[:60]`. Das ist als Test festgehalten.

Alle Testdateien entstehen unter `tempfile.TemporaryDirectory()`; der tRNS-Rundlauf
ruft die Helfer direkt mit Temp-Pfad auf, der kleine `main`-Lauf leitet den festen
`/tmp/rootfix_trns.png`-Pfad auf eine Temp-Datei um. Nichts wird aus `/opt/data/dist`
oder `release/` gelesen.

## git diff --stat

```
 reports/launcher/tests-root-fix-report.md |  72 +++++++++++++++
 tests/test_root_fix.py                    | 219 +++++++++++++++++++++++++++++++++++++++
 2 files changed, 291 insertions(+)
```

## Builder-Kommando und Ausgabe

Kommando (im Lane-Verzeichnis):

```
./venv/bin/python3 tests/test_root_fix.py
```

Erwartete Ausgabe:

```
...........
----------------------------------------------------------------------
Ran 11 tests in 0.133s

OK
```

Hinweis: Der Coder hat keinen Build und keine Emulation ausgefuehrt; die Ausgabe
stammt aus einem leichten Lauf der Testdatei mit der vorhandenen Haupt-Venv
(`/opt/data/local/comi-hd-repo/venv/bin/python3`). Der Builder soll das Kommando
im Lane-Verzeichnis mit der dortigen `venv` bestaetigen.
