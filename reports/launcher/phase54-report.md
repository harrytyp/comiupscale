# COMI Launcher Phase 5.4: Release-CI und Katalog-Generator

Stand 2026-12-16, Branch `launcher-54` von lokalem `main` (`b1ddde87`, Merge
Phase 5.3). Auftrag Task 5.4 aus `docs/LAUNCHER_PLAN.md:374-377`. Kein Push,
kein Merge, kein Tag, kein echtes GitHub-Release, keine Score-Aenderung
(weiter 14 offene Issues / 982 HD-Objekte / 0 fehlende State-Dateien).

## Dateien

Neu:

- `scripts/generate_release_catalog.py` — liest GitHub-Releases (`gh api`,
  urllib/API-Fallback oder `--releases`-Fixture), prueft jedes Rezeptpaket aus
  `scripts/patches_manifest.txt` gegen das Release-Asset (URL, Groesse,
  SHA-256 aus `digest`/`sha256`), baut die kumulative Paketkette (Basis zuerst,
  dann Patches) und schreibt `hd_versions.json`. Fehlende Releases, fehlende
  Assets, Groessen-/Hash-Abweichungen oder fehlende Rezeptketten setzen
  `complete: false`; `--strict` macht Warnungen zum Fehler. Kern:
  `fetch_releases` (`:84`), `verify_entry` (`:148`), `build_catalog` (`:197`).
- `scripts/release_manifest.py` — sammelt
  `launcher-<platform>[.exe]`, `update_helper-<platform>[.exe]` und
  `comi-hd-engine-<platform>.zip` je Plattform (`linux-x64`, `windows-x64`,
  `macos-arm64`), schreibt `SHA256SUMS.txt` und ein `release.json` im
  `parse_release`-Format (`manifest.rs:229`). Fehlt ein Plattform-Artefakt,
  wird `INCOMPLETE.txt` geschrieben, `release.json`/`SHA256SUMS.txt` entstehen
  nicht und der Lauf endet mit rc=1 (`scripts/release_manifest.py:105-122`).
- `launcher/tests/catalog_freshness.rs` — 5 Offline-Fixture-Tests: aktueller
  Katalog gruen (`:162`), neues HD-Release fehlt im Katalog rot (`:176`), neues
  Engine-Release fehlt im Engine-Katalog rot (`:187`), Rezept zeigt auf
  fehlendes Asset rot (`:198`), erzeugtes `release.json` besteht
  `parse_release` (`:216`).
- `.github/workflows/release.yml` — Launcher-Build je Plattform inkl.
  `update_helper` (`:25`), Engine-Artefakte `linux-x64` (`:62`),
  `macos-arm64` (`:87`), `windows-x64` (`:112`), Release-Job (`:149`) mit
  Manifest (`:193`), Katalog (`:208`), Notes aus Commits/geschlossenen Issues
  und `gh release create` nur bei Tag (`:244`). PR-/`workflow_dispatch`-Laeufe
  sind Trockenlaeufe ohne Release.
- `hd_versions.json` — erzeugter Produktionskatalog aus echtem GitHub-API-Abruf
  (9 HD-Releases, 3 komplett: 1.0.8/1.0.9/1.0.10; 1.0.3-1.0.7 und 1.0.11
  sichtbar mit `complete: false`, weil die Rezepttabelle nur bis 1.0.10
  reicht). Format/Rezept sind gegen `catalog.rs:3-34` und
  `test_release_catalog.py` geprueft.
- `tests/data/github_releases_fixture.json`, `tests/data/release_artifacts/**`,
  `tests/data/release_manifest_fixture/{release.json,SHA256SUMS.txt}` —
  kleine Offline-Fixtures fuer Generator, Trockenlauf und `parse_release`.

Geaendert:

- `tests/test_release_catalog.py` — 4 Tests (unveraendert 4 Testmethoden);
  prueft zusaetzlich den erzeugten Root-Katalog `hd_versions.json` (`:22`,
  `:144`) und die Generatorausgabe gegen das Release-Fixture (`:101`,
  `:141`), inklusive Hash-Abweichung -> `complete: false`. Rezept-/Formtest
  gilt fuer Fixture und Generatorkatalog (`:174-196`).

## Verifikation

| Pruefung | Ergebnis |
| --- | --- |
| `python3 tests/test_release_catalog.py` | 4 passed, 0 failed |
| `./launcher/cargo.sh test --test catalog_freshness` | 5 passed, 0 failed |
| `./launcher/cargo.sh check` | rc=0 |
| `./launcher/cargo.sh test --bin comi-hd-launcher` | 91 passed, 0 failed |
| `./launcher/cargo.sh test --test update_rollback` | 6 passed, 0 failed |
| `./launcher/cargo.sh test --test update_check` | 8 passed, 0 failed |
| `./launcher/cargo.sh test --test update_apply` | 11 passed, 0 failed |
| `./launcher/cargo.sh test --test engine_versions` | 3 passed, 0 failed |
| `./launcher/cargo.sh test --test version_catalog` | 4 passed, 0 failed |
| `./launcher/cargo.sh test --test versions_sicht` | 1 passed, 0 failed |

Bestehende Testzahlen aus `reports/launcher/phase53-report.md:58-65` sind
unveraendert gruen.

## Trockenlaeufe

Erfolgreicher Manifest-Trockenlauf auf Fixture-Artefakten (committete Ausgabe
unter `tests/data/release_manifest_fixture/`):

```console
$ python3 scripts/release_manifest.py --artifacts tests/data/release_artifacts \
    --out tests/data/release_manifest_fixture --tag v0.1.0 \
    --launcher-version 0.1.0 --engine-version v0.0.75 \
    --commit 0123456789abcdef --ref v0.1.0 --built-at 2026-12-16T19:24:00Z
tests/data/release_manifest_fixture: release.json + SHA256SUMS.txt fuer 3 Plattformen, 9 Artefakte
```

`release.json` besteht `parse_release` (`catalog_freshness.rs:216`), 9 Assets
(Launcher, Helfer, Engine je Plattform), `SHA256SUMS.txt` mit 9 Zeilen.

Fehlendes Plattform-Artefakt (`comi-hd-engine-macos-arm64.zip` entfernt):

```console
FEHLER: unvollstaendige Plattform-Artefakte, kein Voll-Paket-Manifest:
  fehlt macos-arm64/engine: comi-hd-engine-macos-arm64.zip
Marker: <out>/INCOMPLETE.txt
rc=1
```

Im Zielordner lagen danach nur `INCOMPLETE.txt`, kein `release.json` und keine
`SHA256SUMS.txt`.

Generator-Trockenlauf offline:

```console
$ python3 scripts/generate_release_catalog.py \
    --releases tests/data/github_releases_fixture.json \
    --recipe scripts/patches_manifest.txt --output /tmp/gen.json
/tmp/gen.json: 4 versions, 3 complete, 0 warning(s)
```

Die Ausgabe ist bytegleich mit `tests/data/hd_versions_fixture.json`; eine
veraenderte 1.0.10-Asset-Summe im Fixture macht 1.0.10 zu `complete: false`,
waehrend 1.0.9 komplett bleibt.

## GitHub-/CI-Messstand

- Echter GitHub-Abruf: **gemessen** (GitHub-API erreichbar, `gh` nicht
  installiert, daher urllib-Fallback). Ergebnis: 9 HD-Releases, 3 komplett,
  6 unvollstaendig; zusaetzlich 57 Engine-Tags von `v0.0.1` bis `v0.0.75`
  gesehen (Generator-Log). Der committete `hd_versions.json` stammt aus diesem
  Lauf.
- Echter GitHub-Runner-Lauf des Release-Workflows (inkl. Tag -> Release):
  **nicht gemessen**, weil hier kein Runner/Tag/Release ausgeloest wird; die
  Workflow-Datei ist YAML-validiert und die gleichen Manifest-/Katalogschritte
  sind als Trockenlauf belegt.

## Offene Punkte

- Engine-Katalog `engine_versions.json` wird hier nur gelesen/gegen die
  Engine-Tags geprueft (Fixture), nicht als Produktionsdatei erzeugt;
  Engine-Release-Assets liefern in der GitHub-API keine Datei-Hash-Liste, die
  Task-5.4-Zieldefinition nennt nur `hd_versions.json`.
- Die Rezepttabelle hat auf diesem Stand drei Zeilen (1.0.8-1.0.10); 1.0.11
  bleibt deshalb korrekt `complete: false`. Die im Auftrag erwaehnte
  uncommittete vierte Zeile war im Lane-Arbeitsbaum nicht vorhanden und wurde
  nicht angelegt oder veraendert.
- Der Tag-Lauf mit echten Plattform-Artifakten und Release-Notes bleibt bis zu
  einem echten Runner-Lauf ungemessen.
