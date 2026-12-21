# Rule 1 in the Costume Flash: Numbers for the Decision

Task t_783d896a, status 25.10.2026. No code and no image was changed.
All numbers below come from existing measurement runs, not from a new build.

## What is up for decision

The costume flash evaluates the alpha byte. 8 bits still remain visible at transparent
spots, due to two rules that use the 8-bit layer as fill:

- Rule 1, `gfx.cpp:3049`: alpha 0 and below plus 8-bit foreground
  (`foregroundBelow`) means the 8-bit point stays. Built in for room 89
  (figure under the transparent area of the HD hand).
- Rule 2, stage 2.6b from `gfx.cpp:3157`: places 8 bit in palette colors anew, everywhere
  where the HD mask is empty and the point lies outside the boxes of already drawn
  actors (16,852 points per frame in room 44).

Proposal from the predecessor task: apply rule 1 only when the 8-bit point
belongs to a **different** actor than the one whose costume is currently drawn.

## New measurement: in room 44 there is no other actor in the box

Basis: `projects/comi-hd/work/raum44_alpha/hd_state_alpha_spy.log`, 80 frames,
5 costume entries per frame (400 lines, `HD_ALPHA_SPY=1`). Evaluation:
`/opt/data/tmp/keep8_geometrie.py`.

```
Entry                       Box (composite)      Box (8-bit)         keep8 total    per frame  % frame
ai=17 akos 253             712x1388 @ 0,532     x   0..178 y 133..480    930.147      2.907    0,24
ai=1  akos 2  cel 22       260x671  @1156,576   x 289..354 y 144..312    748.240      2.338    0,19
ai=4  akos 251 cel 11      616x432  @1568,896   x 392..546 y 224..332    108.000        338    0,03
ai=4  akos 251 cel 8       204x220  @1944,724   x 486..537 y 181..236    166.240        520    0,04
Total                                                                  1.952.627      6.102    0,50
```

The boxes do not intersect, not even with the 40 points margin that stage 2.6b
takes as safety distance: between the right edge of ai=17 (x 178) and the
left edge of ai=1 (x 289) lie 111 eight-bit points.

Thus **100 percent** of the 1,952,627 keep8 points lie in a box in which no
other actor stands. For room 44 the proposed restriction is therefore not
a weakening of rule 1, but **rule 1 off**. The actor check costs
machinery there and changes nothing in the result.

## What is switched off, and what hurts about it

6,102 capture points per frame, 0.50 percent of the image. This includes the visible
8-bit remainder at the foot: in the shadow window (capture y 584 to 622, x 676 to 794),
after removing the HD shadow area, 36.9 percent of the points are 8 bit again
(`docs/HD-LUECKEN.md`, section "What open remains: The 8-bit-layer paints the shadow
further"; per frame 9,444 of the 15,296 shadow points).

Three risks, all three only to be clarified with one run:

1. **Room 89.** If the figure under the hand is another actor, it remains with the
   restriction. If it is an object of the 8-bit layer and not an actor, it drops
   out. That is exactly why rule 1 was built in.
2. **The left image half in room 44.** 48 percent of the keep8 points (930,147) lie
   in the box of ai=17 (akos 253, 712x1388, left edge). What stands there in 8 bit
   is not measured; probably the ship. If rule 1 is switched off, the
   branch brings back the HD background there. Whether that looks right is decided by
   sight, not the number.
3. **Holes in contiguous HD areas.** `docs/OFFENE-FEHLER.md` point 4
   describes that the recovery of the HD background in the `alpha == 0` branch stamps holes
   into a closed HD area (sails). Every weakening of rule 1 sends more points into exactly this branch,
   thus makes this risk larger and not smaller.

## Two paths, one comparison

**A, switch rule 1 off or restrict it.** One switch, one patch, one measurement.
The patch is ready (below), default off, so without effect as long as
the variable is not set. For room 44 "switched off" is the same as "only for
foreign actor", see above. The actor check only belongs in when room 89
demands it.

**B, mark in the asset.** Alpha 0 plus RGB 255,0,255 means "deliberately removed, always
show HD background". Controls per pixel in the asset instead of via boxes and is
therefore more precise, but costs asset maintenance. The sister task built this and
took it back, with the reason that the Linux build cannot link
(`libXcursor`, `libXss` missing). That is not reproducible in this environment:

```
Test 1, with the directories in LIBRARY_PATH:
  LIBRARY_PATH=/opt/data/local/staging/usr/lib/x86_64-linux-gnu:/opt/data/local/comi-hd-repo/build/x11link
  gcc -Wl,-t ... -lXcursor -lXss   -> rc=0, ld takes
  staging/libXcursor.a and staging/libXss.a

Test 2, without LIBRARY_PATH:
  gcc ... -lXcursor -lXss
  /usr/bin/ld: cannot find -lXcursor: No such file or directory
  /usr/bin/ld: cannot find -lXss: No such file or directory
```

The libraries thus exist as static archives in `staging`; the `.so` pointers in
`build/x11link` are dead, therefore the linker needs the `LIBRARY_PATH`. The proven
build path `/opt/data/tmp/build_fork_seq.sh` sets exactly this variable; a `make scummvm`
without it fails with the error image from test 2. That is an environment question, not a
missing library. Path B is therefore testable.

**C, leave it.** Continues to cost the 8-bit remainder at the foot and the brown spots
that rule 1 and stage 2.6b write in real palette colors.

## Recommendation

First measure A as a pure switch, do not build the actor check right away. Two runs:

```
cd /opt/data/local/comi-hd-repo
git apply /opt/data/projects/comi-hd/patches/regel1_abschaltbar.patch
bash /opt/data/tmp/build_fork_seq.sh && bash scripts/install_build.sh
cd release/linux
HD_KEEP8=0 HD_JUMP_ROOM=44 HD_FIXED_DELTA=20 HD_EXIT_AFTER=240 HD_DUMP_SEQ=1 HD_ALPHA_SPY=1 \
  timeout -k 5 120 ./scummvm --config=scummvm_video.ini --path=game comi
HD_KEEP8=0 HD_JUMP_ROOM=89 ... (same pattern, check the figure under the hand)
```

Evaluation: `harness/alpha_gegenprobe.py` (keep8 must go to 0, `a0bg` rise accordingly),
`harness/magenta_check.py` and an image pair with and without `HD_KEEP8=0`.

- Room 89 holds and room 44 gets better: install A, without actor check.
  Less code than the proposal from the predecessor task, same effect.
- Room 89 breaks: A is dead, then pursue path B with the mark in the asset.

Without these two images none of the three variants can be justified; all three
shift visible pixels.

## What was not done here

No build, no run. Two other tasks run in the same worktree, one of them
in room 44 (`t_93c795bd`, magenta edge strips), and according to `AGENTS.md` only one
scummvm process may run at a time. An own build would have destroyed their measurement
and vice versa. The numbers above therefore come from the existing
`HD_ALPHA_SPY` run, the geometry is computed from it, not newly measured.

## Files

```
Patch (not applied)   projects/comi-hd/patches/regel1_abschaltbar.patch
Geometry evaluation       /opt/data/tmp/keep8_geometrie.py
Measurement basis              projects/comi-hd/work/raum44_alpha/hd_state_alpha_spy.log
Predecessor finding           docs/HD-LUECKEN.md, "Alpha channel in the costume-flash: Checked, no blind rgb-write operation"
Hole risk             docs/OFFENE-FEHLER.md, Punkt 4
Shadow window            docs/HD-LUECKEN.md, "What open remains: The 8-bit-layer ..."
```
