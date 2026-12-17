# Bericht: Katalog-Generator erzeugt zusaetzlich `engine_versions.json`

## Ausgangslage

- `scripts/generate_release_catalog.py` erzeugte nur `hd_versions.json`
  (`DEFAULT_OUTPUT` Z. 32, Doku Z. 1-19). HD-Tags liefen ueber `HD_TAG_RE`
  (Z. 37) in den HD-Katalog; Engine-Tags wurden ueber `ENGINE_TAG_RE`
  (Z. 38) nur gesammelt (`engine_tags` Z. 199, 209) und auf stderr gemeldet
  (Z. 279-282).
- Das Zielformat `engine_versions.json` steht in
  `launcher/src/services/engine_versions.rs:1-48`; Parser `parse_catalog`
  (`engine_versions.rs:305`).
- Der Frische-Test `launcher/tests/catalog_freshness.rs:83-86` verlangt jeden
  Engine-Tag der Release-Liste im Engine-Katalog; Testfaelle
  `current_catalog_matches_releases_recipe_and_engine_catalog` (Z. 162) und
  `new_engine_release_missing_from_engine_catalog_is_stale` (Z. 187).
- Der Release-Workflow `.github/workflows/release.yml:204-218` erzeugte und
  luden nur `dist/hd_versions.json` hoch; Release-Zeile Z. 245 hatte keinen
  Engine-Katalog. Engine-Asset-Namen `comi-hd-engine-<platform>.zip` mit
  Plattformen `linux-x64`, `macos-arm64`, `windows-x64`
  (`scripts/release_manifest.py:7,42`).
- Fixture `tests/data/github_releases_fixture.json`: 7 Releases, 4 HD-Releases
  (`hd_assets_v1.0.6/8/9/10`) und 3 Engine-Releases (`v0.0.1`, `v0.0.2`,
  `v0.0.3`, ohne Assets).

## Aenderung

- `scripts/generate_release_catalog.py`:
  - Neue Funktion `build_engine_catalog(releases, warnings)`: baut
    `{"schema": 1, "releases": [...]}` absteigend nach Version. `version` und
    `tag` sind der Engine-Tag, `date` aus `published_at`/`created_at`
    (ISO `YYYY-MM-DD` wie HD und wie vom Parser verlangt), `notes_url` aus
    `html_url` (Fallback Release-Tag-URL).
  - Plattformzuordnung `ENGINE_PLATFORMS`: `linux-x64 -> linux`,
    `macos-arm64 -> macos`, `windows-x64 -> windows`. Asset-Felder:
    `url` aus `browser_download_url`/`url`, `size` aus `size`, `sha256` aus
    `digest` ohne `sha256:` Praefix (oder `sha256`, klein geschrieben),
    `files: []`.
  - Fehlende oder ungueltige Groesse/URL/SHA-256 erzeugen eine Warnung und das
    Asset wird weggelassen; unbekannte Plattform ebenfalls Warnung. Kein
    Raten, kein Netz in der Fixture-Ausgabe.
  - CLI-Flag `--engine-output PATH` (`-` = stdout). Default: neben `--output`
    `engine_versions.json` (bei `--output -` im Repo-Wurzelverzeichnis).
  - HD-Ausgabe und HD-Build-Logik bleiben unveraendert.
  - Warnungen fliessen gemeinsam in `--strict` (Exit 1 bei Warnungen).
- `tests/test_release_catalog.py`: neue Testfaelle
  - `test_engine_catalog_from_release_fixture_keeps_three_releases`: Fixture-Lauf
    liefert unveraendertes HD-Fach (`schema 1`, 10 Versionen) plus Engine-Katalog
    `schema 1` mit genau `v0.0.3`, `v0.0.2`, `v0.0.1` (absteigend), jeweils
    `version`/`tag`/`date`/`notes_url`/`assets`; ohne Assets leeres `assets`.
  - `test_engine_catalog_maps_engine_assets_to_platforms`: Release mit drei
    `comi-hd-engine-*.zip` Assets ergibt `linux`, `macos`, `windows` mit
    erwarteten URL-, Groessen-, SHA- und `files: []`-Werten; Release ohne Assets
    ergibt leeres `assets` ohne Absturz.
  - `test_engine_catalog_missing_sha_or_size_warns_and_strict_fails`: fehlender
    SHA bzw. fehlende Groesse sammeln Warnungen, lassen das jeweilige Asset
    weg, `--strict` endet mit Exit 1; leeres Rezept isoliert die Engine-Warnung.
  - Bestehende Tests der Datei bleiben unveraendert.
- `.github/workflows/release.yml`: neuer Schritt
  `engine_versions.json aus GitHub-Releases erzeugen` nach dem
  `hd_versions.json`-Schritt mit demselben Generatoraufruf und
  `--engine-output dist/engine_versions.json`; Upload-Pfad Z. 214-218 und
  Release-Aufruf Z. 245 um `dist/engine_versions.json` ergaenzt.

## Erwartete Zahlen (Fixture `tests/data/github_releases_fixture.json`)

Quelle: statische Auswertung der Fixture und `scripts/patches_manifest.txt`,
kein Lauf in diesem Coder-Schritt.

| Groesse | Erwartung |
| --- | --- |
| HD-Versionen (`hd_versions.json`) | 10 (unveraendert; `1.0.8`, `1.0.9`, `1.0.10` complete) |
| HD-Warnungen | 1 (`1.0.6: recipe has no base package`) |
| Engine-Releases (`engine_versions.json`) | 3 (`v0.0.3`, `v0.0.2`, `v0.0.1`) |
| Engine-Assets aus Fixture | 0 (Engine-Releases haben keine Assets) |
| Engine-Warnungen aus Fixture | 0 |
| Warnungen gesamt | 1 |

Mit `--output - --engine-output -` werden beide JSON-Dokumente deterministisch
(`indent=2`, `ensure_ascii=False`, abschliessendes Newline) nacheinander auf
stdout geschrieben.

## Offener Punkt

- Ein `files`-Manifest je Engine-Release/Plattform ist in der Release-Liste
  nicht enthalten und wird bewusst als leere Liste ausgegeben. Es muss erst vom
  Release-Job aus den erzeugten Engine-Paketen (`comi-hd-engine-<platform>.zip`)
  erstellt und in den Katalog eingearbeitet werden; die betroffenen Versionen
  bleiben sichtbar, aber ohne Dateien nicht auswaehlbar
  (`engine_versions.rs:38-41`).

## Noch vom Builder zu pruefen

- `python3 tests/test_release_catalog.py`
- `./launcher/cargo.sh test --test catalog_freshness`
- Generatorlauf mit dem Fixture (HD-Ausgabe unveraendert, 10 Versionen;
  Engine-Ausgabe 3 Releases, 1 Warnung gesamt, `schema == 1`).
- Kein Build/Testlauf in diesem Coder-Lauf ausgefuehrt.
