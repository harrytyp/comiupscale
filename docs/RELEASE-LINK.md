# Launcher download link and release path

Status: 2026-12-18 (Issue #40, item 1: launcher EXE download link and versioned release).

## Summary

The workflow `.github/workflows/release.yml` builds the Windows launcher EXE and
attaches it to the GitHub release on a tag push. Such a release does
**not exist yet**: there is no `v*` release with a launcher asset, and the
EXE download URLs answer with HTTP 404 (see below). The link is therefore recorded in the
document, but currently not retrievable.

## Workflow, job and artifact

- **Workflow:** `.github/workflows/release.yml` (`name: release`, line 1).
  - Trigger: push to tags `v*` (`.github/workflows/release.yml:8-11`), plus
    `pull_request` and `workflow_dispatch` as a dry run
    (`.github/workflows/release.yml:12-20`).
- **Launcher build job:** `launcher-build` (`.github/workflows/release.yml:26-61`),
  matrix `launcher-build` with `platform: windows-x64`, `os: windows-latest`,
  `ext: '.exe'` (`.github/workflows/release.yml:31-41`).
  - Builds `comi-hd-launcher` and `update_helper` with
    `cargo build --release` (`.github/workflows/release.yml:45-51`).
  - Copies the launcher binary to
    `dist/artifacts/windows-x64/launcher-windows-x64.exe`
    (`.github/workflows/release.yml:53-55`) and the helper to
    `dist/artifacts/windows-x64/update_helper-windows-x64.exe`
    (`.github/workflows/release.yml:56-57`).
  - Uploads it as workflow artifact `launcher-windows-x64`
    (`.github/workflows/release.yml:58-61`).
- **Release job:** `release` needs `launcher-build` and the three engine jobs
  (`.github/workflows/release.yml:150-156`).
  - Downloads the artifacts to `dist/artifacts/<platform>/`
    (`.github/workflows/release.yml:166-189`).
  - Creates `release.json`, `SHA256SUMS.txt`, `hd_versions.json` and
    `engine_versions.json` (`.github/workflows/release.yml:191-231`).
  - Creates the release only on a tag push (`PUBLISH` from
    `github.event_name == 'push' && github.ref_type == 'tag'`,
    `.github/workflows/release.yml:159-160`); all files under
    `dist/artifacts` are collected via `find`
    (`.github/workflows/release.yml:251-261`), so also
    `launcher-windows-x64.exe`.
- A separate `.github/workflows/launcher-release.yml` does not exist; the
  release path lies completely in `release.yml`.

## Artifact name of the EXE

- Workflow artifact: `launcher-windows-x64`
  (`.github/workflows/release.yml:60`).
- File name in the artifact and in the GitHub release:
  **`launcher-windows-x64.exe`** (`.github/workflows/release.yml:54-55`,
  collected in `.github/workflows/release.yml:256`).
- Update helper next to it: `update_helper-windows-x64.exe`
  (`.github/workflows/release.yml:56-57`).

## Version source and tag pattern

- **Tag pattern:** `v*` (`.github/workflows/release.yml:8-11`); for a
  dry run the fallback tag `v0.1.0-dryrun` is set
  (`.github/workflows/release.yml:159`). On release the tag is passed directly as
  engine version and without leading `v` as launcher version
  (`.github/workflows/release.yml:194-203`, `--launcher-version "${TAG#v}"`).
- **Launcher version in the source:** `launcher/Cargo.toml:3` (`version = "0.1.0"`).
  The workflow sets the release version from the tag, however, not from this
  Cargo version.
- **Rune pin:** `launcher/RUNE_REV:1` = `10bb7a6ce9b1091a23865652ffe6fefdb19ce8fd`;
  the same commit is pinned in `launcher/Cargo.toml:13` and the `[patch.crates-io]`
  entries `launcher/Cargo.toml:18-21`.

## Direct links and HTTP query

Latest form:

```
https://github.com/harrytyp/comiupscale/releases/latest/download/launcher-windows-x64.exe
```

Version form (example tag `v0.1.0`, pattern `v*`):

```
https://github.com/harrytyp/comiupscale/releases/download/v0.1.0/launcher-windows-x64.exe
```

Result of the real HTTP query on 2026-12-18 with
`curl -sS -o /dev/null -w '%{http_code}'` or `-L` for redirects:

| URL | Status | Note |
| --- | --- | --- |
| `https://github.com/harrytyp/comiupscale/releases/latest` | 302 -> 200 | redirect to `.../releases/tag/hd_assets_v1.0.11`; that is a texture release, not a launcher release |
| `.../releases/latest/download/launcher-windows-x64.exe` | 404 (after redirect) | redirect points to `.../releases/download/hd_assets_v1.0.11/launcher-windows-x64.exe` |
| `.../releases/download/v0.1.0/launcher-windows-x64.exe` | 404 | no release `v0.1.0` |
| `.../releases/download/v0.1.0/release.json` | 404 | no release `v0.1.0` |
| `https://api.github.com/repos/harrytyp/comiupscale/releases?per_page=100` | 200 | 81 releases; none contains `launcher-*`, `release.json` or `SHA256SUMS.txt`, no tag `v0.1*` |

**No launcher release and no launcher artifact exist on GitHub yet.**
`releases/latest` points to the newest texture release
(`hd_assets_v1.0.11`), not to a launcher.

## What is missing and proposal

The workflow job exists; what is missing is the executing tag push:

1. A tag matching `v*` (e.g. `v0.1.0`) on a commit with the
   release workflow, so `.github/workflows/release.yml:8-11` triggers and
   `.github/workflows/release.yml:251-261` creates the release.
2. This tag push and the release are not agent work (no tag, no
   push, no release in this task).
3. Afterwards both URLs above would be retrievable under the chosen tag or via
   `releases/latest`; `releases/latest` would then point to the
   launcher release.

## Open question for Kolja

Should a `v*` tag (e.g. `v0.1.0`) be set and pushed for the first versioned launcher release,
so that `.github/workflows/release.yml` creates the release with `launcher-windows-x64.exe`?
