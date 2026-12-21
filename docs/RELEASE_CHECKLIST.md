# Release checklist

Status 2026-12-18. What is verified and what is not, so nobody builds a release on guesses. The column "done" means, unless proven otherwise, the status of 2026-11-23 and was not re-measured on 18.12.2026.

## Before every release

| Item | Command / evidence | Status |
|---|---|---|
| Exec bits in the fork | `git ls-files -s scummvm/fork/configure` shows `100755` | done, issue #33 |
| Upstream zips in the repo | `ls scummvm/fork/gui/themes/*.zip` finds four files | done, 12 files committed |
| Upscaler URL reachable | `curl -I` to `.../v0.2.5.0/realesrgan-ncnn-vulkan-20220424-windows.zip` returns 200 | done |
| Pack manifest | `python3 scripts/pack_manifest.py --pack <hd> --check` ends with 0 | done for the 1.0.5 pack |
| Unit tests manifest | `python3 tests/test_pack_manifest.py` | done, 5 cases green |
| GUI starts | `python3 setup_wizard/gui.py` | **open**, needs a machine with a screen |
| Fork builds | `make -j4` in the fork | **open**, fails here due to missing ALSA/X11 dev packages |
| Fresh clone builds | `git clone && bash build/build-all.sh linux` | **open**, needs the same toolchain |
| Conformance run | Tool for the sweep run is missing; related tools present: `harness/room_by_room.py`, `harness/final_sweep.py` | **open**, old evidence from 23.11. not reproducible (93 rooms, 53 pixel-exact, total 5.80 %) |
| Menu state (#32) | Capture with key press into the menu | **open** |

## What a release must contain

- Linux binary, stripped (`strip`)
- Windows binary plus `SDL2.dll` with audio and start files
- HD pack with `hd.json` (version, room coverage, object count)
- Release notes in English, with links to the store, HD assets and the 4K videos
- `setup.sh` and `setup_wizard` with the same tags as the release

## What does not happen without confirmation

- Publishing a tag or assets
- Changing the shipped assets in `comi-hd-final/`
- Deleting releases, tags or branches that are not fully contained in `main`

## Open bugs that should stop a release from being declared "done"

- Object composition in several rooms (room 22: wooden frame above the barrel), cause narrowed down, fix open
- Menu overlay (#32) not reproduced
- Rooms 41 to 43, 70: panning, evaluation unstable
- Room 81: run ends in the time limit
