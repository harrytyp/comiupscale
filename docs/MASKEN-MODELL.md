# Layer and Mask Model for COMI HD

Paper model, 13.12.2026. No code, no lane. Purpose: replace the punch-through logic in
`gfx.cpp` with a rule that follows from data (layer ID, mask, alpha),
instead of from environment variables.

## Starting point, counted

`scummvm/fork/engines/scumm/gfx.cpp`, stand `22262f6d`:

- **79 different switch names**, **124 `getenv` calls** on **115 lines**
  (nine lines query two switches). The number 115 in `ZIEL.md` and in the
  briefings is a line count, not a switch count.
- The calls are spread across the whole file, a considerable part in the pixel
  and object path. The code itself records what this costs: comment at
  `gfx.cpp:2777` names 75,019 `getenv` queries for room 85.
- Binding order since 12.12.: 8-bit scene, then compose HD, then
  UI. Text is always above all assets.

## The model

Seven layers, fixed numbers, ascending drawing order. The number is the
sole truth for order and for comparison with the 8-bit layer.

| ID | Layer | Content | Source |
|----|-------|---------|--------|
| 0 | `CLEAN_BG` | clean 8-bit scene without objects | `_hdCleanBackground` |
| 10 | `SZENE_8BIT` | foreground objects of the 8-bit scene | Z buffer, `getClipZPlane` |
| 20 | `AKTEURE` | actors and their limbs | actor Z level |
| 30 | `HD_OBJEKTE` | HD sprites from `hd/objects` | `config/object_map.json` |
| 40 | `UI` | verbs, inventory, sentence line | Scumm UI |
| 50 | `CURSOR` | mouse pointer | `CursorMan` |
| 60 | `SCHRIFT` | dialog and object text | charset path, `gfx.cpp:5364` |

One alpha rule for all layers, replaces every special case:

    maske8     = 8-Bit-Maske des Pixels (Z-Puffer bzw. Clean-Background-Differenz)
    hd_alpha   = Alpha der HD-Kontur, sonst 1.0
    alpha      = max(maske8, hd_alpha * (1 - maske8))

The 8-bit mask wins where it exists. HD alpha applies only outside it.
The result is order-independent and needs no fallback switch.

Z rule: if the pixel has an 8-bit Z value, that value applies. Otherwise the
layer ID decides. One comparison per pixel, not one per object and switch.

Upper bound remains `SCHRIFT` at 60. There is **no layer above it**, not even
one for debugging or special rooms.

## Relation to `docs/RENDER-RULES.md`

`docs/RENDER-RULES.md` remains valid and takes precedence. Two rules that must also
be in the model:

- Rule 1, objects outside the room are not drawn
  (`gfx.cpp:2214` mask, `:2877` HD texture). In the model this means: the object
  gets no layer release, it does not move into `HD_OBJEKTE`.
- Rule 2, a shadow darkens and does not paint its own area
  (`gfx.cpp:3682` ff., `_shadowMode == 1`). In the model the shadow is an
  alpha operation on `CLEAN_BG`, not a layer.

The model replaces none of these rules, it takes the special queries away from them.


## What the model replaces, group by group

Sum of groups: 79 names, 124 calls.

### Group 1, measurement and logging: 43 names, 79 calls

`HD_TRACE_*` (13 names, e.g. `HD_TRACE_DRAW` with 10 calls), `HD_SPY` (7),
`HD_DUMP_*` (12), `HD_CAPTURE_*` (6), `HD_MASK_SPY`, `HD_ALPHA_SPY`,
`HD_FG_DIRTY`, `HD_LOG_FLUSH`, `HD_AUTO_SHOTS`, `HD_REFRESH_ALWAYS`,
`HD_SCROLL_TEST`, `HD_STATE_LOG_OFF`, `HD_STATE_OFFSET`, `HD_VERIFY_OBJECTS`.

Replacement: one `HD_DEBUG` bitmask value, read once at init, plus the
existing `SICHT_CMD` FIFO channel for captures. No more `getenv` in the
drawing path and pixel path. All 79 calls disappear.

### Group 2, layers, masks, alpha: 16 names, 20 calls

`HD_EBENEN_FIX` (2), `HD_GUI_OVER_HD` (2), `HD_MASK_ALLE`, `HD_NO_MASKW`,
`HD_NO_REST8`, `HD_NO_A0RESTORE`, `HD_NO_RING`, `HD_NO_SHADOWBLEND`,
`HD_NO_CLIPMASK`, `HD_CLIP_8BIT`, `HD_CLIP8_TOL`, `HD_SPAN_MARGIN`,
`HD_NO_ROWSPAN`, `HD_NO_ACTORMAP`, `HD_ACTOR_ROOM_GATE`, `HD_TINT_8BIT`.

Replacement: layer ID plus the one alpha rule. `HD_EBENEN_FIX` and
`HD_GUI_OVER_HD` become moot through the order itself,
`HD_ACTOR_ROOM_GATE` and `HD_NO_ACTORMAP` become an attribute per actor in
`config/object_map.json`. All 20 calls disappear.

### Group 3, object and room special cases: 12 names, 17 calls

`HD_66_FIX` (2), `HD_OBJ_QUEUE`, `HD_OBJ_TREFFER_MIN`, `HD_SUPPRESS_OBJ` (2),
`HD_OFF_UNTIL`, `HD_HEAL_SKIP_INV` (2), `HD_LEGACY_CAMX`, `HD_PF_SET`,
`HD_PF_ENTRY_ASYNC`, `HD_PF_ASYNC`, `HD_PF_FEST`, `HD_PF_ROOM_WINDOW`.

Replacement: attributes per object in `config/object_map.json` (layer, alpha mode,
room gate, suppression) and sorting via layer ID plus Z instead of via
a queue variable. Where a switch only covered an old bug,
it disappears without replacement, with a visual pair as evidence.

### Group 4, cursor: 8 names, 8 calls

`HD_CURSOR_FIX_OFF`, `HD_CURSOR_HOLD`, `HD_CURSOR_NEAREST`, `HD_CURSOR_OBJ`,
`HD_MOUSE_AT`, `HD_MOUSE_AT2`, `HD_SD_CURSOR_ONLY`, `HD_SUPPRESS_CURSOR`.

Replacement: cursor is layer 50 with fixed priority. Filter and visibility
are attributes of the cursor layer. `HD_MOUSE_AT`/`AT2` belong to measurement and
move into the `SICHT_CMD` channel.

## Target state

- **0 `getenv` in the drawing path.** Allowed to remain: one `HD_DEBUG` bitmask value,
  read once, and the capture channel.
- **Exactly one switch for the migration**: `HD_LAYER_MODEL` (default off),
  which pits the new model against the old path. Not one switch per group.
  It will be removed after stage 3.
- No new layer, no new tier, no exception above `SCHRIFT`.

## Stages, each with evidence

Each stage is its own run of at most 45 minutes, with a visual pair and
`harness/regress.py` green. No step without measurement.

1. **Pull measurement out of the drawing path** (group 1). Goal: `HD_DEBUG` bitmask,
   `getenv` calls in `gfx.cpp` from 124 to 45. Success: `regress.py` green,
   visual images identical (`diff_share` 0).
2. **Introduce alpha rule** behind `HD_LAYER_MODEL`, measure both paths
   (group 2a: `HD_MASK_ALLE`, `HD_NO_MASKW`, `HD_NO_REST8`, `HD_NO_A0RESTORE`,
   `HD_NO_RING`, `HD_NO_SHADOWBLEND`, `HD_CLIP_8BIT`). Success: pixel count
   on/off zero in three rooms, one of them with text.
3. **Switch order to layer IDs** (group 2b: `HD_EBENEN_FIX`,
   `HD_GUI_OVER_HD`) and turn `HD_LAYER_MODEL` on. Success: six issues
   from the layer group testable, `diff_share` between old and new
   order proven in the visual pair.
4. **Convert special cases into data** (groups 3 and 4). Success: the
   corresponding switch names no longer occur in `gfx.cpp`.

## Risks, openly named

- **Order model against grown exceptions.** The 20 calls from group 2
  are not cleanly separated; several act at the same time. Stages 2 and 3
  each need a visual pair, otherwise the cause of a change cannot be assigned.
- **Performance in both directions.** `getenv` per pixel is expensive, a
  bitmask value is cheaper. The alpha rule costs a `max` per
  pixel in return. Measure the number before and after stage 2, do not estimate.
- **Text layer.** `SCHRIFT` at 60 is set. Anyone moving it higher later
  breaks the layer decision of 12.12.
- **Effort.** Four stages are four runs. Anyone wanting to lower the number `issues` faster
  does not get it faster here, but cleaner.
