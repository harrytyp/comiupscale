# Repository Structure (COMI-HD)

State: 2026-12-20, after the cleanup tracked in issue #68. Branch `main`.

## Top-level layout

| Path | Purpose |
|---|---|
| `.github/` | CI workflows: `build.yml` (builds and tests) and `release.yml` (launcher + engine release builds, tag `v*` publishes a GitHub release). |
| `archive/` | Nothing is deleted; old files and docs are moved here with a `MANIFEST.txt` (path, size, mtime, original path, reason) and a `restore.sh`. |
| `assets/` | Source and generated HD assets (backgrounds, objects, costumes, fonts) used to build texture packs. |
| `autopilot/` | Issue autopilot support files and decision data. |
| `config/` | Configuration for asset upscale and pipeline runs. |
| `docs/` | Project documentation. Start at `DOCS_INDEX.md` for the full list. |
| `dumps/` | Old debug dumps and memory dumps (legacy reference material). |
| `harness/` | Verification and measurement helpers (`vision_gate.py`, `room_by_room.py`, `seq_metrics.py`, `ab_*`, `sd_*`, ...). |
| `launcher/` | Rust + Rune launcher (installer, UI, patch handling). |
| `LICENSES/` | Third-party license texts. |
| `models/` | Upscaler model files. |
| `release/` | Build output and release artifacts (per platform). |
| `reports/` | Verification evidence: `sicht/` (visual reviews), `konform/` (conformance findings), `launcher/` (launcher phase reports), `vision_gate/` (gate runs). |
| `scripts/` | Production pipeline scripts (asset export, upscale, texture packs, release, install). |
| `scummvm/` | ScummVM engine fork (`scummvm/fork/`); no structural changes in this tree. |
| `setup_wizard/` | Python setup wizard and its pipeline component definitions. |
| `tests/` | Python test suite, fixtures under `tests/data/`, and harness tests. |
| `tools/` | Standalone tools, including `tools/nutcracker/` (bundled third-party library). |

Local-only, not tracked: `.agent-runs/`, `.codegraph/`, `.pipeline/`, `.variants/`, `.venv-upscale/`, `venv/`, `build/`, `game` and `hd` symlinks.

## Where new files belong

- Never put new files in the repository root. The root stays limited to `README.md`, `LICENSE`, `LICENSING.md`, `setup.py`, `setup.sh`, `requirements*.txt`, `scummvm.ini`, `hd_versions.json` and git/config files.
- Scripts go to `scripts/` (production) or `harness/` (verification/measurement).
- Docs go to `docs/` and must be added to `docs/DOCS_INDEX.md`.
- Test fixtures go to `tests/data/`; test files to `tests/`.
- Evidence and gate output go to `reports/`; one-off leftovers belong in `archive/` with a manifest and restore script.
- New docs and comments are written in English, ASCII only, with `-` instead of em-dashes.

## Archive layout (2026-12-20)

- `archive/repo-20261220/`: root and top-level cleanup (old root files, stray binaries, candidate folders).
- `archive/dead-scripts-20261220/`: 28 unreferenced one-off scripts (25 in `harness/`, 3 in `scripts/`), with `MANIFEST.txt` and `restore.sh`.
- `archive/docs-20261220/`: 9 stale or duplicate docs (`AGENTS.md`, `INDEX.md`, `CHANGE_PLAN.md`, `SCRIPT_INVENTORY.md`, `AUDIT_SUMMARY.md`, `STATUS.md`, `RELEASE-STAND.md`, old `REPO_STRUCTURE.md`, old `DOCS_INDEX.md`), with `MANIFEST.txt` and `restore.sh`.
- `archive/aufraeumen68/`: earlier cleanup of agent leftovers.

Rules: never delete without approval; move to `archive/<topic>-YYYYMMDD/` and add `MANIFEST.txt` plus `restore.sh`.
