# Documentation Index

All docs currently in `docs/`. Status: `active` (current guidance or reference) or `reference` (background, partly historical, not authoritative for current workflow). The old index from 2026-07-01 is archived at `archive/docs-20261220/DOCS_INDEX.md`; every doc that existed on 2026-12-20 is listed here.

## Active docs

| File | Purpose | Status |
|---|---|---|
| `ASSET_PIPELINE.md` | HD asset pipeline from extraction to texture packs. | active |
| `ASSETS.md` | Overview of asset types, folders and naming. | active |
| `BUILD.md` | Short build instructions (linked from README). | active |
| `BUILD_MATRIX.md` | Build matrix per platform and toolchain. | active |
| `BUILD_WINDOWS.md` | Windows build notes. | active |
| `CD_QUALITY_MUSIC.md` | CD audio quality and music handling. | active |
| `DEBUG-FEATURES.md` | Debug flags, logs and diagnostic features. | active |
| `FAQ.md` | Frequently asked questions. | active |
| `HANDOFF-doppelasset.md` | Handoff notes on double assets. | active |
| `HD_FONTS.md` | HD font extraction and rendering notes. | active |
| `HD_PACKS.md` | HD texture pack format and contents. | active |
| `INSTALL-DETAILS.md` | Detailed installation and playback setup. | active |
| `LAUNCHER.md` | Launcher usage, options and troubleshooting. | active |
| `LAUNCHER_PLAN.md` | Launcher design and phase plan. | active |
| `MASKEN-MODELL.md` | Mask model for transparency and compositing. | active |
| `MODDING.md` | How to mod assets and packs. | active |
| `OFFENE-FEHLER.md` | Known open issues and workarounds. | active |
| `REGEL1-8BIT-FUELLUNG.md` | Rule 1: 8-bit fill for alpha and masks. | active |
| `RELEASE-LINK.md` | Launcher release path and release status. | active |
| `RELEASE-PROCESS.md` | Texture patch and release process (binding). | active |
| `RELEASE_CHECKLIST.md` | Checklist before a release. | active |
| `RENDER-RULES.md` | Rendering rules for the HD fork (binding). | active |
| `REPO_STRUCTURE.md` | Current repository tree, folder purposes and archive layout (2026-12-20). | active |
| `STRUCTURE.md` | One-repo layout, tracked vs untracked content, workstation setup. | active |
| `TEXTURE_MASK_PIPELINE.md` | Texture mask generation pipeline. | active |
| `VERIFY.md` | Verification steps and gates. | active |
| `WINDOWS-CROSS-PITFALLS.md` | Cross-compiling for Windows from Linux: pitfalls. | active |

## Reference docs

| File | Purpose | Status |
|---|---|---|
| `DOCS_INDEX.md` | This index. | active |
| `FORK_PLAN.md` | ScummVM HD fork architecture and HD asset manager design. | reference |
| `HD-LUECKEN.md` | Historical list of HD gaps; many links point to removed reports. | reference |
| `HD_COSTUME_PLAN.md` | Early costume upscale plan (June 2026). | reference |
| `HD_MANIFEST_SPEC.md` | Specification of `hd_manifest.json`. | reference |
| `HD_QUALITY_ANALYSIS.md` | Early quality analysis of upscaling (June 2026). | reference |
| `INPUT_SESSION_20260706.md` | Session log from 2026-07-06. | reference |
| `INVENTORY_FIX.md` | Notes on the inventory fix (July 2026). | reference |
| `PATH_A_ANALYSIS.md` | Analysis of path A (June 2026). | reference |
| `PLAN.md` | Original project plan (June 2026). | reference |
| `PLAN_QUALITY_FIX.md` | Quality fix plan (June 2026). | reference |
| `RESEARCH.md` | Early research notes (June 2026). | reference |
| `TECHNICAL_REPORT.md` | Technical overview of extraction, upscale, build and runtime overlay. | reference |
| `v8-rendering-pipeline.md` | Rendering pipeline notes for the v8 engine path. | reference |
| `zaehler-versatz.md` | Notes on counter offsets in room scripts. | reference |
| `issue-extraction-mask-alpha.md` | Issue comment on extraction mask alpha. | reference |
| `issue-layer-mask-39.md` | Issue comment on layer masks. | reference |
| `issue-magenta-mask.md` | Issue comment on magenta masks. | reference |
| `issue19-plan-comment.md` | Issue #19 plan comment. | reference |
| `issue22-correction-comment.md` | Issue #22 correction comment. | reference |
| `issue23-resolution-comment.md` | Issue #23 resolution comment. | reference |
| `release-hd-assets-1.0.5.md` | Release notes for hd_assets 1.0.5. | reference |

## Non-markdown files in docs/

| File | Purpose | Status |
|---|---|---|
| `asset-manifest.txt` | Generated asset manifest data. | reference |
| `fehlende-objekte.txt` | List of missing objects. | reference |
| `rooms-excluded.txt` | Rooms excluded from HD generation. | reference |
| `magenta-anteil-scrollende-raeume.csv` | Magenta share per scrolling room. | reference |
| `screenshots/` | Screenshots used by README (`room9.png`, `hd_background_room9.png`). | active |

Archived docs from 2026-12-20 (`AGENTS.md`, `INDEX.md`, `CHANGE_PLAN.md`, `SCRIPT_INVENTORY.md`, `AUDIT_SUMMARY.md`, `STATUS.md`, `RELEASE-STAND.md`, old `REPO_STRUCTURE.md`, old `DOCS_INDEX.md`) live in `archive/docs-20261220/` with manifest and restore script.
