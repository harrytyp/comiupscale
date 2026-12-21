# Verification before every release

One call, four checks, exit code 0 only when everything passes:

    bash scripts/verify_release.sh

| Check | What is checked | Threshold |
|-------|-----------------|-----------|
| 1 | Linux engine present and able to start | must start |
| 1b | Windows binary newer than the engine sources | date |
| 2 | HD assets against `docs/asset-manifest.txt` | 26661 files (26662 manifest lines with header, 26661 paths), no deviation; runs `scripts/asset_manifest.py --check` |
| 3 | Texture packs contain every file exactly once | missing 0, duplicate 0, foreign 0 |
| 4 | Room comparison, newest `gleicher_frame.csv` under `reports/*/` (`/opt/data/projects/comi-hd/reports/*/gleicher_frame.csv`) | no room above 10 percent, mean below 1 percent |

## Measure the room comparison yourself

    bash harness/make_save.sh                      # create savegame, one time
    ./venv/bin/python3 harness/final_sweep.py $(ls -d reports/sd/*/ | xargs -n1 basename)

Result: `gleicher_frame.csv` with `abweichung` and `ueber40_prozent` per room. Measured is
the 8-bit image against the HD composition **of the same frame**, the room is entered via the
savegame and `startScene`.

Investigate a single room:

    ./venv/bin/python3 harness/steps_room.py 25        # deviation per build step
    ./venv/bin/python3 harness/steps_diff.py 25        # what a step changes

## What is measured and what is not

Measured is whether the HD layer shows what the engine shows in the 8-bit image. Not measured is
whether the HD art itself looks good; that is a different question and needs eyes.

## Captures

`projects/comi-hd/work/dumps/` (not /tmp, that can be lost at any time). The
capture run terminates itself via `HD_EXIT_AFTER`, so no partial files are left.
`harness/dumps.py` checks every file against its header before comparing.
