# Issue #40: Launcher-EXE-Download-Link und Release-Weg

Stand: 2026-12-18. Rolle coder: kein Build, kein Emulator, kein Release, kein
Tag, kein Push. Nur `docs/RELEASE-LINK.md` und dieser Bericht.

## Ergebnis

- Release-Weg belegt in `.github/workflows/release.yml`:
  - Trigger auf Tag-Push `v*` (`.github/workflows/release.yml:8-11`).
  - Job `launcher-build` (`.github/workflows/release.yml:26-61`) baut mit
    Matrix `windows-x64` (`.github/workflows/release.yml:39-41`) und
    `cargo build --release` (`.github/workflows/release.yml:45-51`) die
    Windows-EXE; Kopie als `launcher-windows-x64.exe`
    (`.github/workflows/release.yml:54-55`), Upload als Workflow-Artefakt
    `launcher-windows-x64` (`.github/workflows/release.yml:58-61`).
  - Job `release` (`.github/workflows/release.yml:150-261`) sammelt alle
    Dateien unter `dist/artifacts` (`.github/workflows/release.yml:256`) und
    legt bei Tag-Push per `gh release create` das Release an
    (`.github/workflows/release.yml:251-261`).
  - Kein `.github/workflows/launcher-release.yml` vorhanden; der Weg liegt
    vollstaendig in `release.yml`.
- Versionsquelle: Tag-Muster `v*`, Launcher-Version wird im Workflow aus dem
  Tag abgeleitet (`--launcher-version "${TAG#v}"`,
  `.github/workflows/release.yml:194-203`), Trockenlauf-Fallback
  `v0.1.0-dryrun` (`.github/workflows/release.yml:159`); Quelltextversion
  `launcher/Cargo.toml:3` = `0.1.0`; Rune-Pin `launcher/RUNE_REV:1` /
  `launcher/Cargo.toml:13,18-21`.
- Echte HTTP-Abfrage (2026-12-18): `releases/latest` 302 -> 200 auf
  `hd_assets_v1.0.11` (Textur-Release); Latest- und Versions-URL fuer
  `launcher-windows-x64.exe` sowie `v0.1.0/release.json` = 404; GitHub-API
  `releases?per_page=100` = 200 mit 81 Releases, keines mit Launcher-Asset,
  `release.json` oder `SHA256SUMS.txt`, kein Tag `v0.1*`.
- Ergebnis: Workflow-Weg vorhanden, aber **noch kein Release/Artefakt auf
  GitHub**. Fehlt: Tag-Push `v*` (nicht Agentenarbeit). Frage an Kolja steht am
  Ende von `docs/RELEASE-LINK.md`.

## Aenderungen

- `docs/RELEASE-LINK.md` (neu, kein Code).
- `reports/konform/issue40/release_link.md` (neu, dieser Bericht).

## Pruefungen

- `git diff --check` rc 0 (keine Whitespace-Fehler).
- `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp` = 21, unveraendert.
- Kein Build, kein Emulator, keine Messung.

## Vom Builder zu pruefen

- Nichts zu bauen; Doku-Aenderung. Bei Gelegenheit den Link nach einem
  `v*`-Tag-Push erneut per `curl -sS -o /dev/null -w '%{http_code}'` pruefen
  und den Statuscode in `docs/RELEASE-LINK.md` nachziehen.

## Offene Frage an Kolja

Soll fuer den ersten versionierten Launcher-Release ein `v*`-Tag (z. B.
`v0.1.0`) gesetzt und gepusht werden, damit `.github/workflows/release.yml` das
Release mit `launcher-windows-x64.exe` anlegt?
