# updater.rs: Tests fuer Plattform- und Versionslogik

Branch: `updater-tests`, Basis `5e7d4cc2`.

## Ergebnis

- 20 `#[test]`-Funktionen in `#[cfg(test)] mod tests` am Dateiende von
  `launcher/src/services/updater.rs`.
- Kein Produktionscode geaendert, keine neue Abhaengigkeit, keine Netzaufrufe,
  keine Dateisystemzugriffe.

## Testnamen

Plattform (`Platform::parse`, `id`):
- `parse_windows_x64`
- `parse_linux_x86_64`
- `parse_linux_aarch64`
- `parse_windows_arm64`
- `parse_accepts_uppercase_with_underscores`
- `parse_rejects_unknown_platform`
- `parse_macos_variants`
- `platform_and_component_ids`

Versionen (`compare_release_versions`, `classify_version`):
- `compare_equal_versions`
- `compare_older_and_newer`
- `compare_ignores_v_prefix`
- `compare_multidigit_segments`
- `compare_prerelease_below_stable`
- `classify_none_installed_is_newer`
- `classify_same_version`
- `classify_newer_and_older`

Metadaten (`load_release_metadata`):
- `load_release_metadata_accepts_valid_document`
- `load_release_metadata_rejects_broken_json`
- `load_release_metadata_rejects_wrong_schema`
- `load_release_metadata_rejects_missing_launcher`

## git diff --stat

```
 launcher/src/services/updater.rs | 220 +++++++++++++++++++++++++++++++++++++++
 1 file changed, 220 insertions(+)
```

(plus dieser Bericht)

## Builder-Kommando

```
./launcher/cargo.sh test -j1 updater
```

Hinweis fuer den Builder: Alle Erwartungen stammen aus der Implementierung;
Abweichungen wurden nicht festgestellt (kein Lauf in der Coder-Rolle).
