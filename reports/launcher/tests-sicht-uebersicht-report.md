# Bericht: Tests fuer die Sicht-Uebersicht

Branch `tests-sicht-uebersicht` (Basis `a274e853`, `origin/main`).
Rolle: coder. Produktionscode `tools/sicht_uebersicht.py` unveraendert.
Neu: `tests/test_sicht_uebersicht.py`.

## Ergebnis

- 13 Testmethoden in 4 `TestCase`-Klassen, nur Standardbibliothek (`unittest`,
  `tempfile`, `pathlib`, `unittest.mock`, `contextlib`, `io`), kein Netz, kein
  `subprocess`, keine dauerhaften Dateien.
- `SICHT`/`OUT` werden in jedem Test per `mock.patch.object` auf ein
  `tempfile.TemporaryDirectory()` umgebogen; der Modulzustand bleibt unveraendert.
- Keine Aenderung ausser Testdatei und Bericht.

## Testnamen

1. `BildTest.test_bild_returns_empty_without_file`
2. `BildTest.test_bild_returns_relative_path_when_file_exists`
3. `DeTest.test_de_applies_every_uml_entry`
4. `DeTest.test_de_leaves_unknown_word_unchanged`
5. `DeTest.test_de_replaces_known_words`
6. `DeTest.test_uml_has_24_unique_keys`
7. `DeTest.test_uml_values_contain_no_key`
8. `MainTest.test_main_with_both_images_includes_pair`
9. `MainTest.test_main_without_images_has_no_image_pair`
10. `MainTest.test_main_writes_html_with_sections_options_and_header`
11. `PunkteTest.test_every_punkt_has_all_eight_keys`
12. `PunkteTest.test_every_punkt_has_exactly_three_options`
13. `PunkteTest.test_punkte_has_six_entries_with_expected_numbers`

## Abweichungen Kommentar/Code

- Keine inhaltlichen Abweichungen gefunden. Hinweis: `main()` nennt im festen
  Seitentitel und der Einleitung "sechs Punkte"; `PUNKTE` enthaelt genau diese
  sechs Eintraege. Die Kopfzeile der Einleitung ueberschreibt mit `de()` bereits
  korrekte Umlaute (`geändert`), was `str.replace` unveraendert laesst.

## git diff --stat

```
 tests/test_sicht_uebersicht.py | 137 +++++++++++++++++++++++++++++++++++++++++
 1 file changed, 137 insertions(+)
```

## Builder-Kommando und Ausgabe

Kommando im Lane-Verzeichnis:

```
./venv/bin/python3 tests/test_sicht_uebersicht.py
```

Die Lane hat kein eigenes `venv/`; der Lauf erfolgte mit dem Interpreter des
Haupt-Repos (`/opt/data/local/comi-hd-repo/venv/bin/python3`, symlink auf
`/usr/bin/python3`):

```
$ /opt/data/local/comi-hd-repo/venv/bin/python3 tests/test_sicht_uebersicht.py -v
test_bild_returns_empty_without_file (__main__.BildTest.test_bild_returns_empty_without_file) ... ok
test_bild_returns_relative_path_when_file_exists (__main__.BildTest.test_bild_returns_relative_path_when_file_exists) ... ok
test_de_applies_every_uml_entry (__main__.DeTest.test_de_applies_every_uml_entry) ... ok
test_de_leaves_unknown_word_unchanged (__main__.DeTest.test_de_leaves_unknown_word_unchanged) ... ok
test_de_replaces_known_words (__main__.DeTest.test_de_replaces_known_words) ... ok
test_uml_has_24_unique_keys (__main__.DeTest.test_uml_has_24_unique_keys) ... ok
test_uml_values_contain_no_key (__main__.DeTest.test_uml_values_contain_no_key) ... ok
test_main_with_both_images_includes_pair (__main__.MainTest.test_main_with_both_images_includes_pair) ... ok
test_main_without_images_has_no_image_pair (__main__.MainTest.test_main_without_images_has_no_image_pair) ... ok
test_main_writes_html_with_sections_options_and_header (__main__.MainTest.test_main_writes_html_with_sections_options_and_header) ... ok
test_every_punkt_has_all_eight_keys (__main__.PunkteTest.test_every_punkt_has_all_eight_keys) ... ok
test_every_punkt_has_exactly_three_options (__main__.PunkteTest.test_every_punkt_has_exactly_three_options) ... ok
test_punkte_has_six_entries_with_expected_numbers (__main__.PunkteTest.test_punkte_has_six_entries_with_expected_numbers) ... ok

----------------------------------------------------------------------
Ran 13 tests in 0.007s

OK
```
