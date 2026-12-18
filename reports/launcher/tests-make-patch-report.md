# Lane tests-make-patch: unittest fuer scripts/make_patch.py

## Ergebnis

Neue Datei `tests/test_make_patch.py` mit 12 `def test_...`-Methoden,
stdlib `unittest`, `zipfile`, `tempfile`. `scripts/make_patch.py` bleibt
unveraendert.

Die Tests arbeiten ausschliesslich mit `tempfile.TemporaryDirectory()`.
`mod.HD` wird in `setUp` auf den Temp-Baum gesetzt und in `tearDown` auf den
urspruenglichen Wert zurueckgesetzt. `sys.argv` wird vor jedem `main`-Aufruf
gesetzt und danach wiederhergestellt; `ROOT` wird nicht benutzt und
`release/linux/hd` nicht beruehrt. `scripts/` wird fuer den Import in
`sys.path` gelegt; `import make_patch` startet nichts.

Testnamen:

- MakePatchTest.test_sha256_bekannter_vektor_abc
- MakePatchTest.test_sha256_leere_datei
- MakePatchTest.test_sha256_gleiche_bytes_gleicher_digest
- MakePatchTest.test_sha256_geaenderte_bytes_anderer_digest
- MakePatchTest.test_main_einzelne_datei_zip_eintraege_und_sums
- MakePatchTest.test_main_ausgabe_sha256_und_dateien
- MakePatchTest.test_main_zwei_dateien_reihenfolge_und_keine_duplikate
- MakePatchTest.test_main_zip_enthaelt_nur_erwartete_dateien
- MakePatchTest.test_main_fehlende_datei_rueckgabe_eins_und_fehlt
- MakePatchTest.test_main_ohne_argumente_rueckgabe_zwei
- MakePatchTest.test_main_leere_datei_wird_gepackt_mit_leer_digest
- MakePatchTest.test_main_zip_kompression_deflated

## Hinweis zur Umgebung

Im Lane-Worktree gibt es kein lokales `./venv`. Fuer den schnellen Testlauf
wurde `/opt/data/local/comi-hd-repo/venv/bin/python3` verwendet; der Builder
fuehrt das vorgegebene Kommando im Haupt-Repo beziehungsweise im vollen
Worktree aus.

## Builder-Kommando und Ausgabe

```
./venv/bin/python3 tests/test_make_patch.py
```

Ausgabe:

```
............
----------------------------------------------------------------------
Ran 12 tests in 0.035s

OK
```

## git diff --stat (Code-Diff)

```
 tests/test_make_patch.py | 169 ++++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 169 insertions(+)
```
