# tests-validate-hd-mod: unittest fuer `scripts/validate_hd_mod.py`

- Branch: `tests-validate-hd-mod`
- Basis: `4aea9259` (`origin/main`)
- Code-Commit: `e2f35e7f` (`tests: validate_hd_mod mit unittest festhalten`)
- Neue Testdatei: `tests/test_validate_hd_mod.py`
- `scripts/validate_hd_mod.py`: unveraendert
- Testzahl: **17** `def test_...`-Methoden (stdlib `unittest`, `PIL`, `contextlib.redirect_stdout`, `unittest.mock.patch.object(sys, "argv", ...)`, nur `tempfile.TemporaryDirectory`, 2x2-PNGs via `PIL.Image.new("RGBA", (2, 2))`, kein Netz, kein `subprocess`, keine `hd/`- oder `release/`-Dateien)

## Testnamen

1. `test_missing_dir_returns_2`
2. `test_empty_valid_dir`
3. `test_backgrounds_valid_png`
4. `test_backgrounds_bad_name`
5. `test_objects_names`
6. `test_costumes_names`
7. `test_jpg_reports_kein_png`
8. `test_text_file_reports_keine_bilddatei`
9. `test_backgrounds_non_png_reports_name_mismatch`
10. `test_backgrounds_text_file_reports_name_mismatch`
11. `test_zero_byte_png_not_readable`
12. `test_unknown_folder_is_hint_only`
13. `test_fonts_names_and_extensions`
14. `test_root_file_counted_but_not_checked`
15. `test_referenz_reports_missing_file`
16. `test_max_meldungen_limits_error_lines`
17. `test_return_1_when_error_exists`

## `git diff --stat` (Code-Commit gegen Basis)

```
 tests/test_validate_hd_mod.py | 208 ++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 208 insertions(+)
```

`git show --stat --oneline e2f35e7f`:

```
e2f35e7f tests: validate_hd_mod mit unittest festhalten
 tests/test_validate_hd_mod.py | 208 ++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 208 insertions(+)
```

## Builder-Kommando und Ausgabe

Kommando (im Lane-Worktree bzw. nach Build-Setup):

```
./venv/bin/python3 tests/test_validate_hd_mod.py
```

Ausgabe des Builder-Laufs (offline mit dem Python aus dem Repo-venv und `PYTHONDONTWRITEBYTECODE=1`, da der frische Worktree noch keine lokale `venv` hat):

```
.................
----------------------------------------------------------------------
Ran 17 tests in 0.236s

OK
```

Mit `-v` wurden alle 17 Methoden einzeln mit `ok` aufgelistet (`Ran 17 tests in 0.225s`, `OK`).

## Befund / Abweichung zwischen Auftrag und Code

In `scripts/validate_hd_mod.py` laeuft die Musterpruefung (`:68-70`) **vor** der Endungspruefung (`:71-81`). Die Muster fuer `backgrounds`, `costumes`, `objects` und `objects_layers` enden auf `\.png$`; deshalb wird z.B. `backgrounds/bild.jpg` oder `backgrounds/notiz.txt` bereits als `Name passt nicht: ...` gemeldet und mit `continue` uebersprungen. Die Zweige `kein PNG` und `keine Bilddatei` sind nur fuer `fonts` erreichbar, weil dort das Muster `.+` jeden Namen akzeptiert. Die Tests halten das tatsaechliche Verhalten fest: `fonts/bild.jpg` -> `kein PNG`, `fonts/notiz.txt` -> `keine Bilddatei`, `backgrounds/bild.jpg` und `backgrounds/notiz.txt` -> `Name passt nicht`. Der Produktionscode wurde nicht geaendert.
