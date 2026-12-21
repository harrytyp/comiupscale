# Offset between 8-bit and HD figure in room 44

Status 25.10.2026, measured on the fork binary with md5 `7dda6a1f26fc0bafca458ead80ac370a`
(build from 10:07, i.e. the state **before** the hotspot fix). No build, no source change.

## Result

The HD drawing of the player figure in room 44 stands **46 game pixels left** of the 8-bit drawing
of the same figure. Vertically no offset is measurable (0 to 1 pixel). The second figure in the image
(costume 0251) shows the same offset. Both silhouettes are the same size, so it is a
pure shift and not a scaling.

| Quantity | 8-bit figure | HD figure | Difference |
|---|---|---|---|
| Bounding box, game pixels | x 335 to 400, y 100 to 311 | x 289 to 353, y 99 to 311 | **-46.0 / -1.0** |
| Extent, game pixels | 65 x 211 | 64 x 212 | 1 x 1 |
| Area, step dump 1280x960 | 26908 px | 29093 px | 2185 px |
| best overlay | - | shift HD mask by **+46.5 / 0.0** game pixels | 25962 of 31452 px congruent (82.5 %) |

Converted: **92 dump pixels** (step dumps, 2x game pixels) or **184 pixels** in the
HD composition (2560x1920, 4x game pixels), each to the left.

Second figure in the image, same measurement: overlay **+46.0 / +0.5 game pixels**, 13551 of
17313 px congruent (78.3 %). The bounding box of this figure is not usable as a measure because its
8-bit area is cut off at the edge of the 594 pixel wide capture and its HD area
combines two limbs in one bounding box.

The offset becomes visible as a double figure: the union of both drawings
(step 4 minus step 1) is **111 game pixels wide**, the figure itself 65. Plate:
`/opt/data/projects/comi-hd/work/raum44_versatz2/bilder/raum44_doppelte_figur.png`
(left only HD figure, right both drawings).

## Procedure (specification from `HANDOFF-doppelasset.md`, steps 1 to 5)

### Step 1: Frame numbering in `work/dumps/hd_seq`

One run writes two images per capture in the same code block (`gfx.cpp`, `HD_DUMP_SEQ`):
`h000NN.ppm` (HD composition, 1280x960) and `r000NN.ppm` (8-bit screen). The indices
therefore belong together in pairs. Measured over three runs (normal, `HD_NO_ACTORS=1`, with
`HD_TINT_8BIT=1`), 80 pairs each:

| Indices | Room | r image | Meaning |
|---|---|---|---|
| 0 to 14 | 87 (start room) | 640x480, 921615 bytes | before the jump, screen width |
| 15 to 79 | 44 | 594x480, 855375 bytes | `594 = 640 - xstart(46)` |

Thus the earlier assumption that `h00040.ppm` is the 40th image of the run is wrong: the
indices only count the captures (every third frame), and in an uncleared folder there are
remnants of earlier runs with different image widths. The r images in room 44 are **not
full screen**: room 44 is 952x480 large according to the log
(`HD: loaded bg for room 44 (3808x1920) scale=4 (room 952x480)`), the window is 640 wide,
and `xstart` is **46** in the log 202 times. The r capture therefore contains only the
left 594 of the 640 visible columns. For positions it is only usable in this room
as long as the figure stands to the left of column 594.

**Pitfall that made the first attempt unusable:** the engine writes to fixed paths in
`work/dumps`. Parallel tasks (regression run over 25 rooms) overwrote the same
files; in the first attempt there were 42 and 64 images with mixed widths in the
folders. For the measurement, binary copies with patched capture paths were therefore used
(`harness/versatz_binary_patch.py`, same text length, otherwise the string table shifts).

### Step 2 and 3: two runs, difference

```
HD_JUMP_ROOM=44 HD_FIXED_DELTA=20 HD_DUMP_SEQ=1 HD_DUMP_STEPS=1 HD_EXIT_AFTER=240 HD_TRACE_DRAW=1
HD_JUMP_ROOM=44 ... additionally HD_NO_ACTORS=1
```

Both runs end at frame 240, the step dumps come from frame 239 (log: F from 0 to
239, 920 or 392 `DRAW kostuem` lines). Check that both runs show the same state:
step 1 (background) differs in **0 pixels** in both, steps 2 and 3 differ
in exactly 46861 pixels (the 8-bit figure), step 4 in 166598 pixels.

The difference was computed on the **step images**, not on the r images: 8-bit figure
is `hd_step_2_vordergrund` (with figures) minus `hd_step_2_vordergrund` (without figures),
i.e. 46861 px = 3.81 percent of the image. Thus 8-bit and HD drawing are in the same
coordinate system from the start.

### Step 4: HD area

- `hd_step_4_kostueme` minus `hd_step_1_hintergrund` (task statement): **189640 px**. This
  contains background objects, 8-bit foreground and costumes; the player figure forms with the
  8-bit figure a common block of 54207 px, 111 game pixels wide.
- `hd_step_4_kostueme` minus `hd_step_3_objekte` (only the costume step): **66420 px**, therein
  the player figure with 29093 px and the second figure with 23819 px.

### Step 5: both areas into the same coordinate system

No longer needed: both masks come from the same composition, the factor is 2 (dump pixels
per game pixel) or 4 relative to the composition. The offset was determined twice, via
the box and via the shift that best lays the HD mask onto the 8-bit mask
(search over plus/minus 120 dump pixels, score: number of congruent pixels).

Cross-check with an independent method (run with `HD_TINT_8BIT=1`, which colors the
8-bit foreground magenta): 8-bit figure magenta at game pixel 335 to 400,
HD costume 289 to 354. So **also 46 pixels**, same direction.

## Direction: which drawing is wrong

Only the relative position is proven. What follows from the data:

- The engine draws the HD costume exactly where its formula computes it. The
  `DRAW kostuem` trace names two limbs for the player figure, `hd=(1224,396)` (upper,
  divided by 4 thus game pixel 306,99) and `hd=(1156,576)` (lower, game pixel 289,144).
  The measured HD box starts exactly at 289. The HD drawing follows its code.
- The amount **46 is exactly the camera window start `xstart` of this image** (log:
  `xstart=46`, room width 952, window 640). That is the most conspicuous numeric connection:
  the HD drawing position computes in `renderHDComposite` with `drawX = actorPos.x - sdLeft`,
  `sdLeft` comes from `hdWindowLeft()` and is 46 here. Either the window is subtracted once too
  often on the HD side, or the 8-bit layer is read with the window start when composing.
  The measurement alone does not decide this.
- The background is also not congruent: edge correlation between the
  8-bit screen and `hd_step_1_hintergrund` yields the maximum at **+40 game pixels**
  (correlation 0.38; at 0 only 0.10; grid 4 pixels). That is close to 46, but not exactly
  enough to equate them. Whether the HD background image of room 44 is itself offset
  or the layer is read offset is a separate measurement.

To confirm the direction, a test with a moving window is missing: if the figure runs
(room change or camera pan), the offset must either move with `xstart` (then it is
the window) or stay constant (then it is the cel hotspot from `_hdLimbDrawX`).

## Open points

1. **Test with moving window** (see above), so the cause is settled.
2. **Second figure**: its 8-bit box is cut off at the edge of the 594-column capture.
   Only the overlay value is reliable for it, not the box.
3. **Background of room 44**: measure offset of the HD background image against the room image
   (separate measurement, not part of this task).

## Tools and files

| File | Purpose |
|---|---|
| `harness/versatz_binary_patch.py` | Binary copies with own capture paths (no fight over `work/dumps`) |
| `harness/versatz_laeufe2.sh` | the two measurement runs, fixed time base, same frame count |
| `harness/versatz_lauf_tint.sh` | run with `HD_TINT_8BIT=1` for the cross-check |
| `harness/versatz_schritte.py` | 8-bit figure from the run difference, HD area from the steps |
| `harness/versatz_fein.py` | fine measurement per figure (overlay, boxes) |
| `harness/versatz_tint.py` | cross-check with `HD_TINT_8BIT=1` |
| `harness/versatz_hintergrund.py` | edge correlation 8-bit screen against HD background |

Data: `work/raum44_versatz2/{mit,ohne,tint}` (images, steps, logs, `versatz_*.json`).
Plates: `work/raum44_versatz2/bilder/raum44_doppelte_figur.png`,
`work/raum44_versatz2/markiert_schritte.png` (red 8-bit figure, blue HD costume, green
overlap).

## Reproduce

```bash
cd /opt/data/projects/comi-hd
/opt/data/local/comi-hd-repo/.venv-upscale/bin/python harness/versatz_binary_patch.py
bash harness/versatz_laeufe2.sh                      # with and without HD_NO_ACTORS
/opt/data/local/comi-hd-repo/venv/bin/python3 harness/versatz_schritte.py \
    work/raum44_versatz2/mit work/raum44_versatz2/ohne work/raum44_versatz2/markiert_schritte.png
/opt/data/local/comi-hd-repo/venv/bin/python3 harness/versatz_fein.py \
    work/raum44_versatz2/mit work/raum44_versatz2/ohne
```
