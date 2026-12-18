# Lane tests-zip-remote-list: unittest fuer scripts/zip_remote_list.py

## Ergebnis

Neue Datei `tests/test_zip_remote_list.py` mit 16 `def test_...`-Methoden,
stdlib `unittest`, ohne Netz, ohne `subprocess`, ohne echte URLs.
`scripts/zip_remote_list.py` bleibt unveraendert.

Testnamen:

- EntriesTest.test_two_entries_in_order
- EntriesTest.test_third_block_with_wrong_prefix_ignored
- EntriesTest.test_invalid_utf8_replaced
- EntriesTest.test_extra_and_comment_skipped
- EntriesTest.test_buffer_shorter_than_46_returns_empty
- CentralDirectoryTest.test_simple_eocd_returns_second_fetch
- CentralDirectoryTest.test_tail_start_clamped_for_small_size
- CentralDirectoryTest.test_missing_eocd_raises
- CentralDirectoryTest.test_zip64_without_locator_raises
- CentralDirectoryTest.test_zip64_path_uses_record
- CentralDirectoryTest.test_zip64_bad_prefix_raises
- RemoteSizeTest.test_returns_int_content_length
- RemoteSizeTest.test_missing_content_length_raises
- FetchTest.test_status_200_with_start_positive_raises
- FetchTest.test_status_200_with_start_zero_allowed
- FetchTest.test_range_header_and_body

## Hinweis zu Docstring vs. Code

Der Modul-Docstring beschreibt den ZIP64-Record als "am Dateiende". Der Code
liest ihn ueber den Offset aus dem ZIP64-Locator (`fetch(url, z64_offset,
z64_offset + 55)`), also an der dort referenzierten Position und nicht
zwingend unmittelbar am Dateiende. Keine Aenderung am Produktionscode.

## Builder-Kommando und Ausgabe

```
./venv/bin/python3 tests/test_zip_remote_list.py
```

Erwartete Ausgabe (Ende):

```
----------------------------------------------------------------------
Ran 16 tests in 0.003s

OK
```

## git diff --stat (Code-Diff)

```
 tests/test_zip_remote_list.py | 187 ++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 187 insertions(+)
```
