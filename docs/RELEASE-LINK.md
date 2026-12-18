# Launcher-Download-Link und Release-Weg

Stand: 2026-12-18 (Issue #40, Punkt 1: Launcher-EXE-Download-Link und versionierter Release).

## Kurzfassung

Der Workflow `.github/workflows/release.yml` baut die Windows-Launcher-EXE und
haengt sie bei einem Tag-Push an das GitHub-Release. Ein solches Release ist
**noch nicht angelegt**: Es gibt keinen `v*`-Release mit Launcher-Asset, und die
EXE-Download-URLs antworten mit HTTP 404 (siehe unten). Der Link ist daher im
Dokument festgehalten, aber derzeit nicht abrufbar.

## Workflow, Job und Artefakt

- **Workflow:** `.github/workflows/release.yml` (`name: release`, Z. 1).
  - Trigger: Push auf Tags `v*` (`.github/workflows/release.yml:8-11`), dazu
    `pull_request` und `workflow_dispatch` als Trockenlauf
    (`.github/workflows/release.yml:12-20`).
- **Launcher-Build-Job:** `launcher-build` (`.github/workflows/release.yml:26-61`),
  Matrix `launcher-build` mit `platform: windows-x64`, `os: windows-latest`,
  `ext: '.exe'` (`.github/workflows/release.yml:31-41`).
  - Baut `comi-hd-launcher` und `update_helper` mit
    `cargo build --release` (`.github/workflows/release.yml:45-51`).
  - Kopiert das Launcher-Binary nach
    `dist/artifacts/windows-x64/launcher-windows-x64.exe`
    (`.github/workflows/release.yml:53-55`) und den Helper nach
    `dist/artifacts/windows-x64/update_helper-windows-x64.exe`
    (`.github/workflows/release.yml:56-57`).
  - Laedt als Workflow-Artefakt `launcher-windows-x64` hoch
    (`.github/workflows/release.yml:58-61`).
- **Release-Job:** `release` braucht `launcher-build` und die drei Engine-Jobs
  (`.github/workflows/release.yml:150-156`).
  - Laedt die Artefakte nach `dist/artifacts/<platform>/`
    (`.github/workflows/release.yml:166-189`).
  - Erzeugt `release.json`, `SHA256SUMS.txt`, `hd_versions.json` und
    `engine_versions.json` (`.github/workflows/release.yml:191-231`).
  - Legt das Release nur bei einem Tag-Push an (`PUBLISH` aus
    `github.event_name == 'push' && github.ref_type == 'tag'`,
    `.github/workflows/release.yml:159-160`); alle Dateien unter
    `dist/artifacts` werden per `find` eingesammelt
    (`.github/workflows/release.yml:251-261`), also auch
    `launcher-windows-x64.exe`.
- Ein getrennter `.github/workflows/launcher-release.yml` existiert nicht; der
  Release-Weg liegt komplett in `release.yml`.

## Artefaktname der EXE

- Workflow-Artefakt: `launcher-windows-x64`
  (`.github/workflows/release.yml:60`).
- Dateiname im Artefakt und im GitHub-Release:
  **`launcher-windows-x64.exe`** (`.github/workflows/release.yml:54-55`,
  eingesammelt in `.github/workflows/release.yml:256`).
- Update-Helfer daneben: `update_helper-windows-x64.exe`
  (`.github/workflows/release.yml:56-57`).

## Versionsquelle und Tag-Muster

- **Tag-Muster:** `v*` (`.github/workflows/release.yml:8-11`); fuer einen
  Trockenlauf ist der Fallback-Tag `v0.1.0-dryrun` gesetzt
  (`.github/workflows/release.yml:159`). Beim Release wird der Tag direkt als
  Engine-Version und ohne fuehrendes `v` als Launcher-Version uebergeben
  (`.github/workflows/release.yml:194-203`, `--launcher-version "${TAG#v}"`).
- **Launcher-Version im Quelltext:** `launcher/Cargo.toml:3` (`version = "0.1.0"`).
  Der Workflow setzt die Release-Version aber aus dem Tag, nicht aus dieser
  Cargo-Version.
- **Rune-Pin:** `launcher/RUNE_REV:1` = `10bb7a6ce9b1091a23865652ffe6fefdb19ce8fd`;
  derselbe Commit ist in `launcher/Cargo.toml:13` und den `[patch.crates-io]`-
  Eintraegen `launcher/Cargo.toml:18-21` gepinnt.

## Direkte Links und HTTP-Abfrage

Latest-Form:

```
https://github.com/harrytyp/comiupscale/releases/latest/download/launcher-windows-x64.exe
```

Versionsform (Beispiel-Tag `v0.1.0`, Muster `v*`):

```
https://github.com/harrytyp/comiupscale/releases/download/v0.1.0/launcher-windows-x64.exe
```

Ergebnis der echten HTTP-Abfrage am 2026-12-18 mit
`curl -sS -o /dev/null -w '%{http_code}'` bzw. `-L` fuer Redirects:

| URL | Status | Hinweis |
| --- | --- | --- |
| `https://github.com/harrytyp/comiupscale/releases/latest` | 302 -> 200 | Redirect auf `.../releases/tag/hd_assets_v1.0.11`; das ist ein Textur-Release, kein Launcher-Release |
| `.../releases/latest/download/launcher-windows-x64.exe` | 404 (nach Redirect) | Redirect zeigt auf `.../releases/download/hd_assets_v1.0.11/launcher-windows-x64.exe` |
| `.../releases/download/v0.1.0/launcher-windows-x64.exe` | 404 | kein Release `v0.1.0` |
| `.../releases/download/v0.1.0/release.json` | 404 | kein Release `v0.1.0` |
| `https://api.github.com/repos/harrytyp/comiupscale/releases?per_page=100` | 200 | 81 Releases; keines enthaelt `launcher-*`, `release.json` oder `SHA256SUMS.txt`, kein Tag `v0.1*` |

**Es existiert noch kein Launcher-Release und kein Launcher-Artefakt auf
GitHub.** `releases/latest` zeigt auf das neueste Textur-Release
(`hd_assets_v1.0.11`), nicht auf einen Launcher.

## Was fehlt und Vorschlag

Der Workflow-Job ist vorhanden; es fehlt der ausfuehrende Tag-Push:

1. Ein Tag passend zu `v*` (z. B. `v0.1.0`) auf einem Commit mit dem
   Release-Workflow, damit `.github/workflows/release.yml:8-11` ausloest und
   `.github/workflows/release.yml:251-261` das Release anlegt.
2. Dieser Tag-Push und das Release sind nicht Agentenarbeit (kein Tag, kein
   Push, kein Release in diesem Auftrag).
3. Danach waeren die beiden URLs oben unter dem gewaehlten Tag bzw. ueber
   `releases/latest` abrufbar; `releases/latest` wuerde dann auf das
   Launcher-Release zeigen.

## Offene Frage an Kolja

Soll fuer den ersten versionierten Launcher-Release ein `v*`-Tag (z. B.
`v0.1.0`) gesetzt und gepusht werden, damit `.github/workflows/release.yml` das
Release mit `launcher-windows-x64.exe` anlegt?
