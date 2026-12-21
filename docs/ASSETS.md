# HD assets: how they are produced and how changes stay reproducible

The HD assets are not in git (size). The binding state is in `release/linux/hd/`.
It is reproducible via the scripts in `scripts/`, which are all versioned.

## One call

    bash scripts/build_release_assets.sh          # pipeline and post-processing
    bash scripts/build_release_assets.sh --check  # checksums against the release state

The script calls the steps below in a fixed order. It aborts on any error
(`set -e`), so no half-finished state counts as done.

## Models (not in git, size)

    models/RealESRGAN_x4plus.pth          63,9 MB  sha256 4fa0d38905f75ac06eb49a7951b426670021be3018265fd191d2125df9d682f1
    models/RealESRGAN_x4plus_anime_6B.pth 17,1 MB  sha256 f872d837d3c90ed2e05227bed711af5671a6fd1c9f7d7e91c911a61f155e99da

Check both files against these sums before a run. Without the correct weight file
a different state is produced without it being noticed.

## Order

1. `scripts/full_pipeline.sh` - extraction with nutcracker, upscaling (RealESRGAN,
   `models/`, `.venv-upscale`), building the texture pack.
2. Post-processing that the pipeline run does not perform. Each script writes directly into the
   release folders and creates `.prev` backups:
   - `scripts/fix_missing_backgrounds.sh` - backgrounds that the extraction does not deliver
   - `scripts/fix_room25_background.sh` - room 25 upscaled from the raw archive
   - `scripts/fix_scroll_backgrounds.sh` - scrolling rooms, edge borders
   - `scripts/fix_shipcom_width.py` - width of the ship map backgrounds
   - `scripts/add_object_alpha_v7.py`, `scripts/fix_mask_alpha.py`, `scripts/fix_magenta_mask.py`
     - alpha channels of objects and costumes

## Packs

The three texture packs `release/hd_assets_part1..3.zip` are built from `release/linux/hd/`,
deterministic by file name:

    python3 scripts/rebuild_texture_packs.py

Assignment: `backgrounds/` and `audio/` to part1, `objects/`, `objects_layers/`, `fonts/`
and `object_map.json` to part3, costumes in turn by SHA-1 of the file name modulo 3 across
all three packs. At the end the script checks that every file is contained exactly once.

Shipping differs from the local build: the GitHub release `hd_assets_v1.0.7` contains an
archive with `backgrounds`, `objects`, `objects_layers`, `fonts` and `object_map.json`; the costumes
remain in the three parts of `hd_assets_v1.0.4`. `scripts/install.sh --holen` fetches exactly these
four packages; the split into `release/hd_assets_part1..3.zip` is only for local test runs.

Status 19.10.2026: the packs from 18.07.2026 did not contain 436 files that were in the HD folder
(backgrounds 0039 to 0094, audio). They are therefore rebuilt; the previous state
moves to `.prev` on the rebuild.

## Checking

`scripts/asset_manifest.py` writes path, size and SHA-256 of every file under
`release/linux/hd/` to `docs/asset-manifest.txt` (26662 files, 5.3 GB). `--check` reports
missing, new and deviating files. That makes the shipped texture state verifiable,
even without the assets in git.

`harness/final_sweep.py` runs every room headless, loads it via a savegame
(`harness/make_save.sh`) and compares the 8-bit image with the HD composition **of the same frame**.
Result: `abweichung` per pixel and `ueber40_prozent` (share of strong deviations).

Status of 19.10.2026: 91 rooms, none above 10 percent, mean 0.6 percent.

## Template for missing content

If a room lacks content that the original shows, the order is:

1. Check whether the content is in the HD background (`hd/backgrounds/<raum>_<name>.png`).
2. Check whether it is in the extraction (`nutcracker sputm room decode`).
3. If it is in neither, it is not an asset but is drawn at runtime.
   Then it is the engine's turn, not the texture's (room 89: figure under the hand costume,
   room 25: inventory object above the close-up).
