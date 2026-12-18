# Tests fuer `scripts/deploy_hd.py` (Branch `tests-deploy-hd`)

Neue Datei: `tests/test_deploy_hd.py` (stdlib `unittest`, `tempfile`,
`unittest.mock`). `scripts/deploy_hd.py` bleibt unveraendert.

## Testzahl

16 `def test_...`-Methoden, alle gruen (`Ran 16 tests ... OK`).

## Testnamen

`TestShutilCopy`:
- `test_empty_source_returns_zero_zero`
- `test_two_pngs_into_empty_dst`
- `test_existing_png_is_not_overwritten`
- `test_non_png_is_ignored`
- `test_subdirectories_are_ignored`
- `test_nothing_to_copy_when_all_present`

`TestRobocopy`:
- `test_empty_output_returns_zero`
- `test_single_count_line`
- `test_bare_leading_number_line_is_not_counted`
- `test_last_matching_line_wins`
- `test_non_numeric_second_field_returns_zero`
- `test_command_arguments`

`TestMain`:
- `test_missing_source_prints_message_and_does_not_create_dst`
- `test_copies_png_and_reports_counts`
- `test_creates_destination_when_source_exists`
- `test_second_run_does_not_recopy`

## Abweichung / Befund

Auftrag nannte `"  5 files\n"` -> `5`. Der Code `:40-46` wertet jedoch das
**zweite** Feld (`parts[1].isdigit()`, `int(parts[1])`) aus; bei
`"  5 files\n"` ist `parts[1] == "files"`, Ergebnis also `0`. Der Test
`test_single_count_line` nutzt daher `"Copied 5 files\n"` -> `5`, und
`test_bare_leading_number_line_is_not_counted` haelt das tatsaechliche
Verhalten fuer `"  5 files\n"` (`0`) fest. Produktionscode nicht angepasst.

## `git diff --stat`

```
 tests/test_deploy_hd.py | 195 +++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 195 insertions(+)
```

## Builder-Kommando und Ausgabe

Kommando (im Worktree mit vorhandenem `venv`):

```
./venv/bin/python3 tests/test_deploy_hd.py
```

Erwartete Ausgabe (Tail):

```
----------------------------------------------------------------------
Ran 16 tests in 0.028s

OK
```

Hinweis: Im Lane-Worktree war kein `./venv` ausgecheckt; zur Verifikation
lief der identische Test mit `/opt/data/local/comi-hd-repo/venv/bin/python3`
(ohne Bytecode, nur Temp-Ordner). Der Builder soll den Lauf mit
`./venv/bin/python3 tests/test_deploy_hd.py` im Worktree wiederholen.
