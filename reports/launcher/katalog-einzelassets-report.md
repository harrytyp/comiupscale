# COMI Katalog: Einzelassets je HD-Version in Generator und Parser

Branch: `katalog-einzelassets` (Basis `origin/main`, Stand `f03a1ec7`).
Rolle: coder. Kein Build, kein `cargo`, keine Emulation, kein Emulator-/Messlauf.

## Ziel und Ausgangslage

`docs/LAUNCHER_PLAN.md:51` verlangt je HD-Release eine Liste der einzelnen
Assets mit Bausteinen, Verwendung und Optional-Kennzeichnung. Bisher enthielt
`hd_versions.json` nur Versionszeilen, Rezept und Delta; der Parser kannte kein
Asset-Feld. Dieser Lauf ergaenzt Generator und Parser; die Darstellung im
Screen ist ein Folge-Lauf.

## Schema (`assets` je Version)

Jeder Eintrag in `versions[].assets` hat:

| Feld | Typ | Bedeutung |
| --- | --- | --- |
| `filename` | String | Dateiname aus dem GitHub-Release-Asset |
| `url` | String | `browser_download_url` bzw. `url` (http/https) |
| `size` | Ganzzahl > 0 | Groesse in Bytes |
| `sha256` | 64 Hex | aus `digest` (`sha256:...`) oder `sha256`, klein geschrieben |
| `components` | Liste | Bausteine aus passender `assets_manifest.txt`-Zeile, sonst `[]` |
| `usage` | String | `recipe`, wenn das Asset in der Rezeptkette der Version steht, sonst `optional` |
| `optional` | Bool | `true` ausserhalb der Rezeptkette, sonst `false` |

Die Liste je Version ist nach `filename` sortiert. In aelteren Katalogen ohne
`assets` liest der Launcher eine leere Liste; `complete` bleibt unveraendert.
Assets ohne positive Groesse oder SHA-256 werden mit Warnung uebergangen und
nicht in `assets` geschrieben. Rein optionale Assets beeinflussen `complete`
nicht.

## Aenderungen

`scripts/generate_release_catalog.py`:

- Z. 263: `split_components` zerlegt die Bausteinspalte des Manifests in eine Liste.
- Z. 267: `version_assets` baut je Release die sortierte Asset-Liste; ordnet
  `usage`/`optional` ueber die Rezept-URLs zu, ergaenzt Bausteine aus dem
  Manifest und warnt bei fehlender Groesse/SHA-256 bzw. URL.
- Z. 334: `build_catalog` merkt sich `manifest_components` je `(version, filename)`.
- Z. 421: `build_catalog` haengt `assets` an jede Version an; `complete`-Logik
  bleibt fuer optionale Assets unveraendert.

`launcher/src/services/catalog.rs`:

- Z. 11-56: Dateikopf-Schema und Doku um `assets` und Rueckwaertskompatibilitaet ergaenzt.
- Z. 82-103: `CatalogVersion.assets: Vec<CatalogAsset>` und neues Struct
  `CatalogAsset` mit den sieben Feldern.
- Z. 376: `parse_catalog_asset` prueft Pflichtfelder, Dateiname, http(s)-URL,
  positive Groesse, SHA-256, Bausteine, `usage` (`recipe`/`optional`) und
  boolesches `optional` mit klaren Kontextmeldungen.
- Z. 491: `parse_version` liest `assets` optional (`null`/fehlend = leer) und
  lehnt falsche Typen ab. Recipe-, Delta- und Plan-Logik unveraendert.

Fixtures und Tests:

- `tests/data/github_releases_fixture.json`: `hd_assets_v1.0.9` additiv um
  `hd_assets_part2.zip` (1475696390 Byte, SHA `2...`) und
  `comi-original-assets.zip` (123456 Byte, SHA `3...`) erweitert.
- `tests/data/hd_versions_fixture.json`: additive `assets`-Listen passend zum
  Generatorlauf ohne Manifest.
- `tests/test_release_catalog.py`: Shape-Pruefung fuer `assets`; bestehender
  Manifest-Test vergleicht nun mit normalisierten Bausteinen und prueft die
  Manifest-Befuellung; zwei neue Faelle:
  `test_version_assets_lists_names_sizes_sha_usage_and_components` (Z. 338) und
  `test_version_assets_skip_missing_sha_or_size_with_warning` (Z. 400).
- `launcher/tests/version_catalog.rs`: zwei neue Faelle:
  `version_assets_parse_and_default_to_empty_without_breaking_complete` (Z. 610)
  und `malformed_version_asset_entry_is_rejected_with_clear_message` (Z. 663).

## Beispielliste aus der Fixture (Version 1.0.9, mit Manifest-Bausteinen)

```json
[
  {
    "filename": "comi-original-assets.zip",
    "url": "https://github.com/harrytyp/comiupscale/releases/download/hd_assets_v1.0.9/comi-original-assets.zip",
    "size": 123456,
    "sha256": "3333333333333333333333333333333333333333333333333333333333333333",
    "components": [],
    "usage": "optional",
    "optional": true
  },
  {
    "filename": "hd_assets_part2.zip",
    "url": "https://github.com/harrytyp/comiupscale/releases/download/hd_assets_v1.0.9/hd_assets_part2.zip",
    "size": 1475696390,
    "sha256": "2222222222222222222222222222222222222222222222222222222222222222",
    "components": ["costumes"],
    "usage": "optional",
    "optional": true
  },
  {
    "filename": "hd_patch_v1.0.9.zip",
    "url": "https://github.com/harrytyp/comiupscale/releases/download/hd_assets_v1.0.9/hd_patch_v1.0.9.zip",
    "size": 31416497,
    "sha256": "2677cabeec353596ced39acb02c4cda7418e1a78ebe602a7d9076a121442ed91",
    "components": ["backgrounds", "objects"],
    "usage": "recipe",
    "optional": false
  }
]
```

## Tests, die der Builder fahren muss

```
python3 -m unittest tests.test_release_catalog
./launcher/cargo.sh check
./launcher/cargo.sh test --test version_catalog
```

Erwartung: Python `rc=0` mit 11 Testmethoden (9 bestehende, 2 neue); Rust
`check` `rc=0`; `version_catalog` gruen mit 6 Testmethoden (4 bestehende, 2 neue).
Der Python-Test lief lokal bereits gruen (`Ran 11 tests ... OK`); Rust wurde
wegen der Coder-Rolle nicht gebaut.

## Offene Punkte

- Screen-Darstellung der Einzelassets je Version (Liste mit Bausteinen,
  Verwendung, Optional-Markierung) in `launcher/src/screens.rs` ist Folge-Lauf.
- Produktionskatalog `hd_versions.json` wurde nicht offline neu erzeugt; er hat
  weiterhin kein `assets` und wird vom Parser als leere Liste gelesen. Ein
  Generatorlauf gegen die echten GitHub-Releases ergaenzt ihn.
- Optional-Ansicht/Filterung (nur notwendige Assets vs. alle) im UI offen.
