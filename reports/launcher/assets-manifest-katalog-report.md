# COMI Katalog-Generator: `scripts/assets_manifest.txt` als Basis-Quelle

Branch: `assets-manifest-katalog` (Worktree `comi-w1`), Stand vor Commit `0a061cff`.
Rolle: coder. Kein Build, kein `cargo`, kein Emulator, keine Messung.

## Ausgangslage

- `scripts/assets_manifest.txt` hat 31 Zeilen (2183 Byte) im Pipe-Format
  `Version | Dateiname | URL | Groesse in Bytes | enthaelt-Bausteine`; vier
  Datenzeilen (Z. 28-31): `hd_assets_v1.0.7` part1 sowie `hd_assets_v1.0.4`
  parts 2-4.
- `scripts/generate_release_catalog.py` las bisher nur `scripts/patches_manifest.txt`
  (`--recipe`) und prueft Rezeptpakete gegen die Release-Assets. Abweichungen
  setzen `complete: false` und erzeugen eine Warnung; `--strict` macht daraus Exit 1.
- `tests/test_release_catalog.py` hatte 7 bestehende Testmethoden (der Auftrag
  nannte 4; im Arbeitsstand sind es 7), alle gegen `tests/data/github_releases_fixture.json`.
  Die Fixture enthaelt die Releases 1.0.6, 1.0.8, 1.0.9, 1.0.10 und die
  Engine-Releases v0.0.1-v0.0.3, aber nicht 1.0.4/1.0.7.

## Aenderungen

`scripts/generate_release_catalog.py`:

- Z. 61: neuer Parser `parse_assets_manifest(path)` fuer das Pipe-Format
  (Kommentarzeilen `#`, Leerzeilen, 5 Spalten). Die Versionsspalte darf
  `hd_assets_v<version>` oder `<version>` sein; `tag` wird auf
  `hd_assets_v<version>` normalisiert. URL muss http(s), Groesse positiv sein.
- Z. 219: `verify_assets_entry(entry, releases_by_tag)` sucht das Release ueber
  den Tag und darin das Asset ueber den Dateinamen; vergleicht URL und Groesse.
  Fehlendes Release, fehlende Asset-Liste, fehlendes Asset sowie URL-/Groessen-
  Abweichung liefern einen Warnungstext mit Version (`version` und Tag) und
  Dateiname.
- Z. 291 ff.: `build_catalog(releases, recipe_entries, assets_entries=None)`
  nimmt optionale Manifest-Eintraege auf, ergaenzt deren Versionen in der
  Versionsliste (wie die Rezeptversionen) und prueft je Version alle
  zugehoerigen Manifestzeilen. Bei Abweichung wird `complete: false` gesetzt und
  `"<version>: assets_manifest <version> <dateiname>: ..."` als Warnung
  angehaengt. Ohne `assets_entries` ist der Ablauf unveraendert.
- Z. 452: neue CLI-Option `--assets-manifest` mit Default `None`. Z. 477:
  Manifest wird nur bei gesetztem Schalter geparst und an `build_catalog`
  durchgereicht. Ohne Option bleibt die Ausgabe bytegleich (`hd_versions.json`
  und Fixture-Katalog unveraendert).

`tests/test_release_catalog.py`:

- Z. 24: Pfad `ASSETS_MANIFEST_FIXTURE_PATH`.
- Z. 101-126: `run_generator_command` um optionalen Parameter
  `assets_manifest_path=None` erweitert; bestehende Aufrufe bleiben unveraendert.
- Neue Fixture `tests/data/assets_manifest_fixture.txt`: Kommentarkopf plus eine
  passende Zeile fuer `hd_assets_v1.0.8|hd_patch_v1.0.8.zip|...|9244|...`.
- Z. 236: neue Testmethode `test_assets_manifest_matching_fixture_row_adds_no_warning`
  (a): Lauf mit Fixture-Manifest gegen Release-Fixture liefert denselben Katalog
  wie der Baseline-Lauf, keine neue Warnung (`assets_manifest` nicht in stderr),
  `complete`-Werte unveraendert, 1.0.8 bleibt komplett.
- Z. 260: neue Testmethode `test_assets_manifest_mismatch_and_missing_release_mark_incomplete`
  (b): Manifest mit falscher Groesse fuer `hd_assets_v1.0.10.zip` (999 statt
  10696) und Zeile fuer fehlendes Release `hd_assets_v1.0.7|hd_assets_part1.zip`
  setzt 1.0.10 und 1.0.7 auf `complete: false`, 1.0.9 bleibt komplett; Warnungen
  enthalten Version und Dateiname bzw. den Hinweis auf das fehlende Release;
  `--strict` liefert Exit 1.

## Aufruf mit Produktionsmanifest

Voller Generatorlauf mit beiden Manifesten (vom Builder/CI auszufuehren, hier
nicht ausgefuehrt):

```
python3 scripts/generate_release_catalog.py \
  --releases tests/data/github_releases_fixture.json \
  --recipe scripts/patches_manifest.txt \
  --assets-manifest scripts/assets_manifest.txt \
  --output /tmp/hd_versions.json \
  --engine-output /tmp/engine_versions.json
```

Gegen den echten Release-Bestand (ohne `--releases`):

```
python3 scripts/generate_release_catalog.py \
  --recipe scripts/patches_manifest.txt \
  --assets-manifest scripts/assets_manifest.txt \
  --output hd_versions.json \
  --engine-output engine_versions.json
```

## Tests, die der Builder fahren muss

```
python3 tests/test_release_catalog.py
```

Erwartung: Exit 0, 0 failed, 9 Testmethoden gruen (7 bestehende unveraendert,
2 neue). Lokal als reiner Python-Test bereits gruen: `Ran 9 tests ... OK`.
Ohne `--assets-manifest` sind alle bestehenden Aufrufe/Erwartungen unveraendert.

## Offene Punkte

- Die Produktionszeilen `hd_assets_v1.0.4` (parts 2-4) und `hd_assets_v1.0.7`
  (part1) fehlen im Release-Fixture (`github_releases_fixture.json` enthaelt nur
  1.0.6, 1.0.8, 1.0.9, 1.0.10). Ein Lauf mit `--assets-manifest
  scripts/assets_manifest.txt` gegen dieses Fixture erzeugt deshalb fuer 1.0.4
  und 1.0.7 Warnungen (fehlendes Release) und setzt sie auf `complete: false`;
  im Echtlauf gegen die GitHub-Releases ist zu pruefen, ob die vier Zeilen
  assetgenau passen.
- `verify_assets_entry` prueft URL exakt (`browser_download_url` bzw. `url`).
  Falls GitHub abweichende Download-Hostnamen liefert, waere das eine echte
  Abweichung und muss im Echtlauf geprueft werden.
- `scripts/assets_manifest.txt` und `scripts/patches_manifest.txt`,
  `hd_versions.json`, `scripts/release_manifest.py`,
  `tests/data/github_releases_fixture.json` und `tests/data/release_manifest_fixture/`
  wurden nicht veraendert.
