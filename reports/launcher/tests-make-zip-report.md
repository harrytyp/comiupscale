# Tests fuer `scripts/make_zip.py`

Stand: 2026-12-18
Branch: `tests-make-zip` (Basis `df52b4d7`, `origin/main`)
Neue Datei: `tests/test_make_zip.py` (stdlib `unittest`, `zipfile`, `tempfile`)
Geaenderter Produktionscode: keiner (`scripts/make_zip.py` unveraendert)

## Testzahl und Testnamen

11 `def test_...`-Methoden in `MakeZipTest`:

1. `test_arcnames_enthalten_ordnernamen`
2. `test_ziel_in_anderem_temp_ordner_wird_angelegt`
3. `test_ausgabe_nennt_ziel_und_dateianzahl`
4. `test_leerer_quellordner_erzeugt_leeres_zip`
5. `test_nicht_existierender_quellordner_ergibt_zwei`
6. `test_datei_im_wurzel_und_zwei_ebenen_tief`
7. `test_eintraege_sind_deflated`
8. `test_vorhandenes_ziel_wird_ueberschrieben`
9. `test_dateien_werden_sortiert_eingetragen`
10. `test_schlussschraegstrich_aendert_arcnames`
11. `test_fehlendes_zweites_argument_ergibt_indexerror`

Alle Tests laufen unter `tempfile.TemporaryDirectory()`, patchen `sys.argv` und
rufen `make_zip.main()` direkt als Funktion auf. `scripts/` wird fuer den Import
in `sys.path` gelegt; `import make_zip` startet nichts (`__name__`-Guard).

## Abweichungen im beobachteten Verhalten

- **Schlussschraegstrich:** Der Auftrag erwartet gleiche Arcnames mit und ohne
  Schlussschraegstrich. `scripts/make_zip.py:21` berechnet den Arcname aber mit
  `os.path.relpath(voll, os.path.dirname(quelle))`. Bei `<tmp>/quelle/` liefert
  `os.path.dirname` den Pfad ohne Ordnernamen (`<tmp>/quelle`), daher entstehen
  `a.txt` und `sub/b.txt` statt `quelle/a.txt` und `quelle/sub/b.txt`. Die
  ungenutzte Variable `basis` (`:16`, `rstrip("/")`) aendert daran nichts.
  `test_schlussschraegstrich_aendert_arcnames` haelt das tatsaechliche Verhalten
  fest (beide Laeufe rc=0); Produktionscode wurde nicht angepasst.
- **Fehlendes zweites Argument:** `main()` faengt den `IndexError` aus
  `sys.argv[2]` nicht ab. `test_fehlendes_zweites_argument_ergibt_indexerror`
  haelt das fest.

## `git diff --stat` (Basis `df52b4d7` .. Commit)

```
 reports/launcher/tests-make-zip-report.md |  80 ++++++++++++++
 tests/test_make_zip.py                    | 175 ++++++++++++++++++++++++++++++
 2 files changed, 255 insertions(+)
```

## Builder-Kommando und Ausgabe

Im Lane-Verzeichnis mit vorhandener venv:

```
./venv/bin/python3 tests/test_make_zip.py
```

Erwartete Ausgabe (11 Tests, `OK`):

```
test_arcnames_enthalten_ordnernamen (__main__.MakeZipTest.test_arcnames_enthalten_ordnernamen) ... ok
test_ausgabe_nennt_ziel_und_dateianzahl (__main__.MakeZipTest.test_ausgabe_nennt_ziel_und_dateianzahl) ... ok
test_datei_im_wurzel_und_zwei_ebenen_tief (__main__.MakeZipTest.test_datei_im_wurzel_und_zwei_ebenen_tief) ... ok
test_dateien_werden_sortiert_eingetragen (__main__.MakeZipTest.test_dateien_werden_sortiert_eingetragen) ... ok
test_eintraege_sind_deflated (__main__.MakeZipTest.test_eintraege_sind_deflated) ... ok
test_fehlendes_zweites_argument_ergibt_indexerror (__main__.MakeZipTest.test_fehlendes_zweites_argument_ergibt_indexerror) ... ok
test_leerer_quellordner_erzeugt_leeres_zip (__main__.MakeZipTest.test_leerer_quellordner_erzeugt_leeres_zip) ... ok
test_nicht_existierender_quellordner_ergibt_zwei (__main__.MakeZipTest.test_nicht_existierender_quellordner_ergibt_zwei) ... ok
test_schlussschraegstrich_aendert_arcnames (__main__.MakeZipTest.test_schlussschraegstrich_aendert_arcnames) ... ok
test_vorhandenes_ziel_wird_ueberschrieben (__main__.MakeZipTest.test_vorhandenes_ziel_wird_ueberschrieben) ... ok
test_ziel_in_anderem_temp_ordner_wird_angelegt (__main__.MakeZipTest.test_ziel_in_anderem_temp_ordner_wird_angelegt) ... ok

----------------------------------------------------------------------
Ran 11 tests in 0.020s

OK
```

Im Worktree ohne `venv/` wurde dieselbe Testdatei mit `python3 tests/test_make_zip.py`
verifiziert (11 Tests, `OK`). Kein Build, kein `cargo`, keine Emulation.
