# Open bugs from the visual review (priority, with locations)

These four bugs were not found by single-image measurement. They need image sequences
and a comparison of the layer offsets, not a pair of images.

## 1. Mixed scene in the banjo sequence

**Status (checked 17.12.2026 against origin/main 954aeb9b): fixed** - commit `3109d2f8` (21.10.2026) pulls the HD composition back before every HD layer while a SMUSH cutscene is running: `scummvm/fork/engines/scumm/gfx.cpp:2560-2563` (plus `:2742-2743`, rationale `:2550-2553`).

Symptom: banjo model in HD, a broken sky behind it, a game scene at the
hotel in front - two scenes in one image.

Suspicion: during a sequence the HD background of the room keeps being drawn,
although the game currently shows a different background (video or special image). The
background is swapped only in `ScummEngine::initRoomSubBlocks`/`room.cpp:318` on a room change,
not on a scene change within the room.

Locations: `room.cpp:310-340` (loading per room), `gfx.cpp` `renderHDComposite` Step 1
(background copy with `camX/camY`).

## 2. Strip offsets instead of one camera offset

**Status (checked 17.12.2026 against origin/main 954aeb9b): fixed** - commit `bb5b2032` (24.10.2026) replaces the fixed offset `vs->xstart * scale` with `hdWindowLeft()` including a check of the strip ring and camera position: `scummvm/fork/engines/scumm/gfx.cpp:2058-2074`, used for `sdLeft`/`camX` in `gfx.cpp:2782-2783`; the vertical axis (room 82) is supplied by `sdTop`/`camY` in `gfx.cpp:2797-2799` (commits `70b540f3`, `39326ce3`).

Symptom: in room 41 the crossbar above the water is missing and the water edge frays;
in room 82 the water scrolls along, while in the original it stands still.

Cause: ScummVM composes the background for V7+ from strips that can shift
independently (`Gdi::_scrollFeedStrips`, `scrollScreen`). The HD composition uses
exactly one offset for the entire background (`vs->xstart * scale`).

## 3. Flicker: 8-bit fallback under cutscenes

**Status (checked 17.12.2026 against origin/main 954aeb9b): fixed** - commit `3109d2f8` (21.10.2026) sets `hdActorDrawn[ai & 0xFF] = 2` when an HD cel is missing for a figure with an HD costume, instead of allowing the 8-bit fallback: `scummvm/fork/engines/scumm/gfx.cpp:4653-4654` (rationale `:4649-4652`, guard in Step 2.6b `:5550`).

Symptom: Guybrush flickers in 8-bit under a sequence in which he should not be visible.

Cause: the fallback draws the 8-bit figure when no HD image exists for the current cel
(`hdActorDrawn`, Step 2.6 in `gfx.cpp`). In a sequence the cel changes every
frame, so one frame has an HD cel and the next does not.

Rule: if a figure has an HD costume at all, no 8-bit fallback may apply.

## 4. Holes inside the sails

**Status (checked 17.12.2026 against origin/main 954aeb9b): fixed** - commit `3109d2f8` (21.10.2026) closes alpha holes in the textures (`hdFillAlphaHoles`, only where surrounded by at least two opaque sides, border stays): `scummvm/fork/engines/scumm/hd_costume_manager.cpp:850` (call `:1015`) and `scummvm/fork/engines/scumm/hd_object_manager.cpp:129` (sails are room objects, call `:519`).

Symptom (visual review): the sails are holey inside, not trimmed at the edge.

Cause: the retrieval of the background at transparent costume pixels (built in for
room 89, figure under the large hand costume) also takes effect INSIDE a connected
HD surface. Everywhere the 8-bit image does not recognize foreground at that spot,
a hole is punched into the HD surface.

Correct: the retrieval may only take effect at the OUTER edge of an HD surface. Before
punching, check whether the pixel is surrounded by closed HD surface ("is it a
border pixel?"), and only then let it through. That separates "rescue figure under the costume" from
"punch holes into the sail".

## What is missing at the test bench

The tools for image sequences, flicker measurement and layer comparison are ready since merge
`b520f8a2` (commit `23f8747e`): `harness/bildfolge.py:1-33` computes flicker and
strip offset on h/r image sequences (`:296-305`), `harness/seq_metrics.py:1-27` is the
thin wrapper that writes `<run-ordner>/seq_metrics.csv` and `<run-ordner>/seq_metrics.json`;
documented in `reports/konform/BEFUND_BILDFOLGE_ZUSAMMEN.md:1-56`.
`harness/room_by_room.py` additionally still compares one image pair per room.

The measurement itself is open: both tools compute on existing image sequences. Whether the
rooms to be measured are available with at least 30 images is a separate measurement.
