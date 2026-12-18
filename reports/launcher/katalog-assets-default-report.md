# Katalog: `scripts/assets_manifest.txt` als Standardquelle

Branch `katalog-assets-default` auf `origin/main` (`08867b8d`). Rolle: coder.
Kein Build, kein `cargo`, keine Emulation, keine Messung durch den Coder.

## Ausgangslage

- `scripts/generate_release_catalog.py:40` hatte kein Default-Manifest;
  `--assets-manifest` war standardmaessig `None`, der Generator las ohne Flag
  keine Asset-Eintraege.
- `.github/workflows/release.yml:17-18` triggerte nur auf
  `scripts/patches_manifest.txt`, nicht auf `scripts/assets_manifest.txt`;
  beide Generatoraufrufe (`:208-219`) liefen ohne Manifest-Flag.
- Offener Punkt: `reports/launcher/summary.md:197` („`assets_manifest.txt`
  nicht als Generatorquelle belegt“), Vorarbeit zu
  `docs/LAUNCHER_PLAN.md:64-81`.

## Aenderungen

`scripts/generate_release_catalog.py`:

- `:40` `DEFAULT_ASSETS_MANIFEST = ROOT / "scripts" / "assets_manifest.txt"`.
- `:555-560` ohne `--assets-manifest`: nutzt das Default-Manifest, wenn die
  Datei existiert, sonst leere Liste wie bisher; ein expliziter Pfad gewinnt
  weiterhin. Die Datei wird nur bei Existenz gelesen, eine fehlende
  Standarddatei bricht nicht ab.
- `:97,226-230` Manifest-Eintraege tragen ihren Quellpfad; Warnungen aus
  `verify_assets_entry` nennen ihn einmal als
  `assets_manifest <pfad>: <version> <datei>: ...` und duplizieren die
  Fundstelle nicht.

`.github/workflows/release.yml`:

- `:19` Pfad-Trigger `scripts/assets_manifest.txt` ergaenzt.
- `:211,220` beide Generatoraufrufe setzen
  `--assets-manifest scripts/assets_manifest.txt` und erzeugen weiter
  `dist/hd_versions.json` bzw. `dist/engine_versions.json`.

`tests/test_release_catalog.py`:

- `:165` Helfer `stage_generator_with_default_manifest` legt eine temporaere
  Generator-Kopie mit/ohne `scripts/assets_manifest.txt` an; bestehende Tests
  laufen mit explizit leerem Manifest weiter unveraendert.
- `:458` neuer Test `test_default_assets_manifest_is_used_without_flag`: Lauf
  ohne Flag gegen die Release-Fixture mit `assets_manifest_fixture.txt` als
  `scripts/assets_manifest.txt` uebernimmt deren `components`
  (`backgrounds,objects`) fuer 1.0.8; falsche Groesse erzeugt Warnung mit
  Manifestpfad und `complete: false`; abweichender Release-SHA erzeugt
  `sha256 mismatch` und `complete: false`; expliziter Pfad schlaegt ein
  fehlerhaftes Default-Manifest.
- `:552` neuer Test `test_missing_default_assets_manifest_does_not_abort`:
  ohne vorhandenes `scripts/assets_manifest.txt` rc=0, Katalog wie
  Fixture-Katalog, keine `assets_manifest`-Warnung, `engine_versions.json`
  wird geschrieben.

Nicht angefasst: `scripts/assets_manifest.txt`, `scripts/patches_manifest.txt`,
`hd_versions.json`, `launcher/`, `scummvm/`, `hd/`, Score-Skript, Sicht-HTML.

## Builder-Kommandos

```
python3 -m unittest tests.test_release_catalog
```

Erwartung: rc=0, `Ran 13 tests ... OK` (mindestens 12). Coder-Nachweis vor
Commit: 13 Tests gruen.

Optionaler Generatorlauf mit Produktionsmanifest gegen die Fixture (erwartet
rc=0 mit Warnungen fuer die im Fixture fehlenden Releases 1.0.4/1.0.7):

```
python3 scripts/generate_release_catalog.py \
  --releases tests/data/github_releases_fixture.json \
  --recipe scripts/patches_manifest.txt \
  --assets-manifest scripts/assets_manifest.txt \
  --output /tmp/hd_versions.json \
  --engine-output /tmp/engine_versions.json
```

Im CI-Release-Job (`release.yml:205-222`) pruefen, dass beide Schritte mit
Default-/Manifest-Flag laufen und `dist/hd_versions.json` sowie
`dist/engine_versions.json` hochgeladen werden.
