# build.rs: Tests fuer die reinen Regeln

Branch: `tests-build`, Basis `fa8c7c31` (`origin/main`, Merge `updater-tests`).

## Ergebnis

- 19 `#[test]`-Funktionen in `#[cfg(test)] mod tests` am Dateiende von
  `launcher/src/services/build.rs` (vorher 1120 Zeilen, 0 Tests).
- Kein Produktionscode geaendert, keine neue Abhaengigkeit, kein Netz, keine
  externen Werkzeuge.
- Temp-Verzeichnisse nur unter `std::env::temp_dir()` mit PID im Namen
  (`comi-hd-build-<tag>-<pid>`) und am Testende mit `remove_dir_all` aufgeraeumt.
- Kein Build/Testlauf in der Coder-Rolle ausgefuehrt; Builder prueft.

## Testnamen (19)

Pfad-/Ref-Regeln:
- `validate_ref_name_accepts_plain_and_slash_names`
- `validate_ref_name_rejects_empty_and_whitespace`
- `validate_ref_name_currently_accepts_dotdot_and_leading_dash`
- `encode_path_segment_encodes_special_and_unicode_bytes`
- `encode_path_segment_empty_stays_empty`
- `normalize_commit_sha_accepts_forty_hex_and_lowercases`
- `normalize_commit_sha_rejects_short_and_non_hex`
- `validate_source_paths_rejects_missing_folder`
- `validate_source_paths_accepts_complete_fixture`
- `validate_source_paths_rejects_missing_script_and_fork`

Werkzeug-/Format-Regeln:
- `candidate_names_has_direct_name_and_windows_extensions`
- `detect_format_recognizes_elf_pe_and_macho`
- `detect_format_returns_none_for_unknown_or_short_input`
- `parse_version_finds_version_tokens`
- `parse_version_returns_none_without_match`

Fortschritt-/Entpack-Regeln:
- `parse_progress_line_handles_step_and_percent`
- `parse_progress_line_returns_none_for_garbage`
- `find_extracted_root_returns_single_subdirectory`
- `find_extracted_root_returns_extract_dir_when_script_is_direct`

## git diff --stat

```
 launcher/src/services/build.rs | 204 +++++++++++++++++++++++++++++++++++++++++
 1 file changed, 204 insertions(+)
```

(plus dieser Bericht)

## Builder-Kommando

```
./launcher/cargo.sh test -j1
```

Nachweis der eindeutigen Testnamen in der Ausgabe (vom Builder nach dem Lauf
auszufuehren; erwartet wird je `1`):

```
./launcher/cargo.sh test -j1 2>&1 | tee /tmp/tests-build.log
for t in \
  validate_ref_name_accepts_plain_and_slash_names \
  validate_ref_name_rejects_empty_and_whitespace \
  validate_ref_name_currently_accepts_dotdot_and_leading_dash \
  encode_path_segment_encodes_special_and_unicode_bytes \
  encode_path_segment_empty_stays_empty \
  normalize_commit_sha_accepts_forty_hex_and_lowercases \
  normalize_commit_sha_rejects_short_and_non_hex \
  validate_source_paths_rejects_missing_folder \
  validate_source_paths_accepts_complete_fixture \
  validate_source_paths_rejects_missing_script_and_fork \
  candidate_names_has_direct_name_and_windows_extensions \
  detect_format_recognizes_elf_pe_and_macho \
  detect_format_returns_none_for_unknown_or_short_input \
  parse_version_finds_version_tokens \
  parse_version_returns_none_without_match \
  parse_progress_line_handles_step_and_percent \
  parse_progress_line_returns_none_for_garbage \
  find_extracted_root_returns_single_subdirectory \
  find_extracted_root_returns_extract_dir_when_script_is_direct; do
  printf '%s %s\n' "$t" "$(grep -c "services::build::tests::$t " /tmp/tests-build.log)"
done
```

## Befund

- `validate_ref_name` trimmt Rand-Leerzeichen und lehnt danach nur leere Namen
  sowie innere Leer-/Steuerzeichen ab. `..` und fuehrender Bindestrich (`-main`)
  werden akzeptiert; der Test haelt dieses Ist-Verhalten fest, statt Produktionscode
  umzubauen. In `resolve_remote_ref_with` landet der Name via
  `encode_path_segment` unveraendert in der API-URL (`commits/..` bzw.
  `commits/-main`), falls das eine Haertung wert ist, waere das ein separater
  Produktions-Fix.
- `candidate_names("...")` liefert auf Unix nur `[tool]`; `.exe`/`.cmd`/`.bat`
  kommen nur unter `#[cfg(windows)]` vor. Der Test prueft daher plattformabhaengig:
  auf Windows alle Windows-Namen inklusive `.exe`, auf Unix exakt `[tool]`. Die
  Auftragsformulierung "Windows- und Unix-Namen enthalten `.exe`" passt nicht zum
  Ist-Code auf Unix.
