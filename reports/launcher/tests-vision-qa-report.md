# tests-vision-qa — Bericht

Datum: 2026-12-18
Branch: `tests-vision-qa` (Basis `df52b4d7`)
Rolle: coder, nur `tests/test_vision_qa.py` neu angelegt; `scripts/vision_qa.py` unveraendert.

## Inhalt

Neue Datei `tests/test_vision_qa.py` mit stdlib-`unittest` (25 Testmethoden),
`tempfile`, `unittest.mock`; `scripts/` wird fuer den Import in `sys.path` gelegt.
Kein Netz, kein echter API-Aufruf, Temp-Dateien nur unter `tempfile.TemporaryDirectory()`.
Abgedeckt: Konfig-Defaults und Env-Vorrang, MIME-/Base64-Helfer, `parse_vision_response`
(plain/fenced/Text drumherum/unparsebar/fehlende Kategorie/fehlende Felder/Original-
`raw_response`) und `call_vision_api`-Fehlerpfade inkl. `REQUEST_TIMEOUT == 120`, sowie
`main()`-Rueckgabefaelle (fehlende Datei, fehlender Key ohne Netzaufruf).

Keine Abweichung in `scripts/vision_qa.py` noetig; keine Produktionsdatei angefasst.

## Testzahl: 25

## Testnamen

- `ApiConfigTests.test_constants`
- `ApiConfigTests.test_custom_base_url_preserved_verbatim`
- `ApiConfigTests.test_default_base_with_primary_key`
- `ApiConfigTests.test_fallback_to_openai_key`
- `ApiConfigTests.test_no_keys_returns_empty_key`
- `ApiConfigTests.test_primary_key_precedes_fallback_key`
- `HelperTests.test_image_to_base64`
- `HelperTests.test_mime_types`
- `ParseVisionResponseTests.test_category_without_description_gets_empty_string`
- `ParseVisionResponseTests.test_category_without_score_gets_zero`
- `ParseVisionResponseTests.test_code_fence_is_stripped`
- `ParseVisionResponseTests.test_json_with_surrounding_text_found_by_regex`
- `ParseVisionResponseTests.test_missing_category_is_added`
- `ParseVisionResponseTests.test_plain_json_preserved_with_metadata`
- `ParseVisionResponseTests.test_raw_response_is_original_text`
- `ParseVisionResponseTests.test_unparseable_text_returns_parse_error`
- `CallVisionApiTests.test_error_object_in_urlopen_returns_request_failed`
- `CallVisionApiTests.test_http_error_returns_http_status`
- `CallVisionApiTests.test_invalid_json_response_returns_error`
- `CallVisionApiTests.test_json_without_choices_returns_unexpected_structure`
- `CallVisionApiTests.test_request_url_headers_timeout`
- `CallVisionApiTests.test_successful_call_without_network`
- `CallVisionApiTests.test_urlopen_exception_returns_request_failed`
- `MainTests.test_missing_file_exits_with_error_json`
- `MainTests.test_no_api_key_exits_without_network_call`

## git diff --stat

```
 tests/test_vision_qa.py | 299 ++++++++++++++++++++++++++++++++++++++++++++++++
 1 file changed, 299 insertions(+)
```

## Builder-Kommando

```
./venv/bin/python3 tests/test_vision_qa.py
```

## Builder-Ausgabe (erwartet)

```
----------------------------------------------------------------------
Ran 25 tests in ...s

OK
```

Vorabpruefung im Worktree ohne venv mit `python3 tests/test_vision_qa.py -v`:
`Ran 25 tests in 0.034s` — `OK`.
