# Testbericht: convert_ost.py mit stdlib-unittest

Branch: `tests-convert-ost`
Basis: `origin/main` (`19e8d6c0`)
Neue Datei: `tests/test_convert_ost.py` (106 Zeilen)
`tools/music_map/convert_ost.py`: unveraendert

## Testzahl

12 Tests, stdlib `unittest`, keine Abhaengigkeiten ausser `tools/music_map/convert_ost.py`
und dessen `hq_music_map.json`. `main()` wird nicht aufgerufen, `ffmpeg`/`subprocess`
werden nicht gestartet, kein Netz.

## Testnamen

1. `test_ost_prefix_finds_underscore_flac`
2. `test_ost_prefix_finds_spaced_flac`
3. `test_flac_wins_over_mp3`
4. `test_uppercase_flac_is_accepted`
5. `test_lowercase_mp3_used_when_no_flac`
6. `test_uppercase_mp3_used_when_no_flac`
7. `test_underscore_file_beats_spaced_file`
8. `test_wav_alone_is_not_accepted`
9. `test_name_without_ost_prefix_is_handled_the_same`
10. `test_name_without_ost_prefix_converts_underscores_to_spaces`
11. `test_empty_dir_returns_none_without_error`
12. `test_missing_dir_returns_none`

## git diff --stat

```
 tests/test_convert_ost.py | 106 ++++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 106 insertions(+)
```

## Builder-Kommando und Ausgabe

Im Lane-Verzeichnis mit vorhandener venv:

```
./venv/bin/python3 tests/test_convert_ost.py
```

Erwartete Ausgabe (hier mit System-`python3` verifiziert, da im frischen
Worktree keine `./venv` liegt):

```
............
----------------------------------------------------------------------
Ran 12 tests in 0.006s

OK
```

Der Builder muss den Lauf mit `./venv/bin/python3 tests/test_convert_ost.py`
bestaetigen (`OK`, mindestens 8 Tests, 12 gefunden).
