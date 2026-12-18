# Merge-Pruefung 1218k (Issue #40, Branch `issue40-release-link`)

- Stand: 2026-12-18
- Lane-Branch mit Report: `build/sichtbranches-1218k` (Report-Commit; nicht gemergt, nicht gepusht)
- Gepruefter Coder-Branch: `issue40-release-link` (`001a3cb94356322fe42148b67b1a629921826317`)
- Merge auf `origin/main`: bereits vorhanden als `a3020504220806165b62808e07838aa2199d2202` (aus Lane 1218j, vor diesem Lauf); `origin/main` beim Start `8bda5bd8b1553a6f143f246dbb683c39ebea6130`
- Arbeitsbaum: `/opt/data/worktrees/comi-build`; Rolle: build (Pruefung, Build, Bericht; kein Quelltextfix)

## Ausgangslage / Abweichung

- `git fetch origin`: `origin/main` stand nicht auf `f7dd46d7`, sondern auf
  `8bda5bd8` (`Revert "Merge branch 'alligator59-anker'"`). Darin enthalten ist
  der Merge von `issue40-release-link` als `a3020504` (Eltern `e34073cb` und
  `001a3cb9`), durch Lane 1218j.
- `git merge-base --is-ancestor 001a3cb9 origin/main` = **rc 0**. Der Branch ist
  also bereits in `origin/main`; kein doppelter Merge, kein Push auf `main`
  durch diese Lane.
- Der Branch-Delta gegen die Merge-Basis `4b6592db` ist genau die zwei
  erwarteten Dateien: `docs/RELEASE-LINK.md` (+116) und
  `reports/konform/issue40/release_link.md` (+58), 2 Dateien, +174, keine
  Loeschungen, kein Code, keine Assets.
- `git diff --check 4b6592db..001a3cb9`: **rc 0**.
- `grep -c getenv scummvm/fork/engines/scumm/gfx.cpp`: **21**.

## Behauptungen aus `docs/RELEASE-LINK.md` geprueft

Gegen `.github/workflows/release.yml` (`name: release`):

- Tag-Trigger `v*`: Z. 8-11 (`on: push: tags: - 'v*'`) stimmt.
- Job `launcher-build`: Z. 26-61 stimmt.
- Matrix `windows-x64` / `windows-latest` / `ext: '.exe'`: Z. 39-41 (Matrix
  Z. 31-41) stimmt.
- `cargo build --release` fuer `comi-hd-launcher` und `update_helper`:
  Z. 45-51 stimmt.
- Kopie nach `dist/artifacts/windows-x64/launcher-windows-x64.exe`: Z. 53-55;
  Helper `update_helper-windows-x64.exe`: Z. 56-57; Upload-Artefakt
  `launcher-windows-x64`: Z. 58-61 stimmt.
- Job `release`: Z. 150-261, `needs` Z. 150-156; Artefakt-Downloads Z. 166-189;
  Manifeste Z. 191-231; `PUBLISH` Z. 159-160; `find`/`gh release create`
  Z. 251-261 stimmt.
- Kein `.github/workflows/launcher-release.yml`: vorhanden sind nur `build.yml`
  und `release.yml`.
- Versionsquelle Tag: Launcher-Version `--launcher-version "${TAG#v}"`
  Z. 194-203, Fallback-Tag `v0.1.0-dryrun` Z. 159; `launcher/Cargo.toml:3` =
  `version = "0.1.0"`; Rune-Pin `launcher/RUNE_REV:1` =
  `10bb7a6ce9b1091a23865652ffe6fefdb19ce8fd`, in `launcher/Cargo.toml:13` und
  `:18-21` gepinnt.

HTTP/API-Abfrage am 2026-12-18 per `curl` und GitHub-API:

- `releases/latest` -> 302/200 auf `releases/tag/hd_assets_v1.0.11`.
- `releases/latest/download/launcher-windows-x64.exe` -> 404 (Ende auf
  `.../download/hd_assets_v1.0.11/launcher-windows-x64.exe`).
- `releases/download/v0.1.0/launcher-windows-x64.exe` -> 404.
- `releases/download/v0.1.0/release.json` -> 404.
- `api.github.com/repos/harrytyp/comiupscale/releases?per_page=100` -> 200,
  **81** Releases; keines mit Launcher-Asset, `release.json` oder
  `SHA256SUMS.txt`; kein Tag `v0.1*`.
Alle Aussagen der Doku stimmen; keine Abweichung.

## Build im Lane-Verzeichnis

- `scummvm/fork/build-x11` aus dem Haupt-Repo in den Lane-Worktree kopiert
  (unversioniert, ignoriert/untracked), da ein frischer Worktree das
  Build-Verzeichnis nicht enthaelt.
- Build ueber den Wrapper
  `bash /opt/data/projects/comi-hd/autopilot/build-lane.sh "$PWD/scummvm/fork/build-x11"`
  mit globalem `CCACHE_DIR=/opt/data/cache/ccache` und dem vorhandenen
  ccache-Binary unter `/opt/data/cache/scratch/opencode/ccache-deb/root/usr/bin`
  (inkl. `LD_LIBRARY_PATH` fuer `libfmt.so.10`; `ccache` lag nicht im
  Standard-PATH). Ergebnis: `LINK scummvm`, **rc 0**.
- Kein Quelltextfix, keine Assets, kein `hd/`, kein `harness/`, keine fremden
  `reports/sicht/`-Ordner, kein Tag, kein Release, nichts geloescht.

## Unangetastet

- Fremde Arbeitsbaum-Aenderungen: `scummvm/fork/test/cxxtest/sample/msvc/FixFiles.bat`
  (`M`), `opencode.json`, `run/` blieben unberuehrt und uncommittet.
- Haupt-Repo/Lane-Regeln eingehalten; kein eigener Worktree, kein Wechsel auf
  `main`.

## Score-Zeile

`COMI: 12 offene Issues, 982 HD-Objekte, 0 fehlende State-Dateien`
