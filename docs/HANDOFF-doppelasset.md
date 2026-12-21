# Handoff: Double Asset Bug (Comi HD)

Stand after the session of 24.10.2026. Goal: one actor is drawn twice - once in
8 bit, once in HD, offset by 3 to 8 pixels.

## Done and checked

Shadow bug (preview, Guybrush only): 686 frames checked, **0** remnants. 343 frames cleaned
from the alpha mask, originals in `hd/costumes_backup/`.
Script: `harness/guybrush_braunsaum_entfernen.py` - origin: project harness `/opt/data/projects/comi-hd/harness/guybrush_braunsaum_entfernen.py` (1963 bytes), not in repo.
Rule: wide, flat brown area at the bottom (width > 55 % of the image, height < 25 %) is set to
alpha 0 - boots and clothing remain because they are narrow and tall.

## Open: Double Asset

Affected: room 44, actors `akos=2` (player figure) and `akos=251`.

Measurements:
- Offset 3 to 8 pixels (peak profiles of the step images: 172 vs 180, 299 vs 302).
- It is not the camera window: `xstart=46`, `camLinks=46`, congruent.
- Both actors have HD entries (`hd_cost_bounds.log`), so nothing is missing.
- Residual measurement room 44: 3.87 % magenta, without figures 0.13 %.

Excluded (each measured):
- `drawX` computed twice -> 4.30 % (worse), discarded.
- `_hdRelX`/`_hdRelY` outdated -> 3.87 % unchanged, discarded.
- Objects in the missing mask without image -> own fix, brought 86 from 1.31 to 0.02 %.
- Shadow actors left out -> own fix, brought 86 from 8.65 to 1.31 %.

Suspect location: `gfx.cpp:2920`
```cpp
int64 hdCX = (int64)(drawX + limbDrawX * sclX / 255) * hdW / MAX(1, visW);
```
`limbDrawX` comes from `_hdLimbDrawX[]`, set in `akos.cpp:393` (`xMoveCur`).

## Next Step (without build)

1. **Check frame numbering** - the assumption `h00040.ppm` was wrong, therefore the
   last comparison ran empty. First look at `ls hd_seq/`.
2. Two runs in room 44: one normal, one `HD_NO_ACTORS=1`, each with `HD_DUMP_SEQ=1`.
3. Difference of the two images = area of the 8-bit figure.
4. HD area from `hd_step_4_kostueme.ppm` minus `hd_step_1_hintergrund.ppm`.
5. Bring both areas into the same coordinate system (factor 4), measure distance and direction.
   That is the offset - and the direction says which of the two drawings is wrong.

## Tools

`harness/magenta_check.py` - origin: project harness `/opt/data/projects/comi-hd/harness/magenta_check.py` (2603 bytes), not in repo - (8-bit share per room), `magenta_orte.py` - origin: project harness `/opt/data/projects/comi-hd/harness/magenta_orte.py` (1443 bytes), not in repo - (location in the image),
`HD_NO_ACTORS` / `HD_NO_OBJECTS` (switch off drawing path), `HD_SPY=1` (logs:
`hd_cost_bounds.log`, `hd_actor_probe.log`, `hd_place.log`, `hd_maskobj.log`, `hd_fg.log`),
`scripts/count_obim.py`, `scripts/obim_liste.py`, `scripts/dump_dobj.py` - origin: repo `scripts/` (all three present and versioned).

Build: `bash /opt/data/tmp/build_fork_seq.sh` - origin: throwaway file `/opt/data/tmp/build_fork_seq.sh` (379 bytes, not in repo), then `bash scripts/install_build.sh` - origin: repo `scripts/install_build.sh`.
