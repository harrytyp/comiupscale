# Debug Features of the HD Engine

Stand: `origin/main` `08867b8d`, M1 to M4 merged. The HD boolean switches have run
via the bitmask `HD_DEBUG` since M1 (`scummvm/fork/engines/scumm/gfx.cpp:103-109`, `:242-266`);
they only change behavior for captures and diagnosis, never the game itself. In `gfx.cpp`
15 environment names at 16 `getenv` calls remain (21 `getenv` occurrences in the source,
5 of them comment lines); they are listed completely below with read location. Bit names and
bit numbers come unchanged from `gfx.cpp:176-226`, the bits from `gfx.cpp:110-169` and
`gfx.h:45-56`.

## `HD_DEBUG`: the bitmask, read once

- `HD_DEBUG` is read numerically (`strtoul(v, nullptr, 0)`, decimal or hex with `0x`),
  and the read number is ORed into the mask (`gfx.cpp:242-245`). Bit `n` has the
  value `1ull << n`; the mask is `uint64`.
- In addition, `hdDebugMaskBuild()` runs over `hdDebugFlags[]` and sets `f.bit` when the
  table name exists as a set environment word (`gfx.cpp:246-249`). Both paths
  land in the same mask; there is no second cache in `gfx.cpp`.
- `hdDbg(bit)` builds the mask once in `static const` (`gfx.cpp:263-266`), `hdDbgBit(bit)`
  exposes the same value (`gfx.cpp:270-272`). Value and path switches are stored
  once in the `HdEnvValues` cache (`gfx.cpp:307-350`).
- Removed bits are not reassigned: 1, 2, 5, 7, 19, 21, 27, 28 and 37
  (`gfx.cpp:112`, `:116`, `:118`, `:130`, `:132`, `:138`, `:139`, `:152`).
- Bits 22, 33, 38, 40, 41 and 53..57 are in `HdDbgBitExt` (`gfx.h:45-56`), all
  others in `HdDebugBit`/`HdDebugBit2` in `gfx.cpp:110-169`.

### Bit names from `hdDebugFlags[]` (`gfx.cpp:176-226`)

All 49 entries, number and spelling as in the source:

| Bit | Name | Constant | Line |
|---:|---|---|---|
| 0 | `HD_TRACE_SKIP` | `kHdDbgTraceSkip` | `gfx.cpp:177` |
| 3 | `HD_LOG_FLUSH` | `kHdDbgLogFlush` | `gfx.cpp:178` |
| 4 | `HD_FG_DIRTY` | `kHdDbgFgDirty` | `gfx.cpp:179` |
| 6 | `HD_TRACE_CURSOR` | `kHdDbgTraceCursor` | `gfx.cpp:180` |
| 8 | `HD_DUMP_STEPS` | `kHdDbgDumpSteps` | `gfx.cpp:181` |
| 9 | `HD_DUMP_FULL` | `kHdDbgDumpFull` | `gfx.cpp:182` |
| 10 | `HD_TRACE_ANIM` | `kHdDbgTraceAnim` | `gfx.cpp:183` |
| 11 | `HD_TRACE_MISSING` | `kHdDbgTraceMissing` | `gfx.cpp:184` |
| 12 | `HD_STATE_LOG_OFF` | `kHdDbgStateLogOff` | `gfx.cpp:185` |
| 13 | `HD_SCROLL_TEST` | `kHdDbgScrollTest` | `gfx.cpp:186` |
| 14 | `HD_DUMP_REF` | `kHdDbgDumpRef` | `gfx.cpp:187` |
| 15 | `HD_NO_ACTORMAP` | `kHdDbgNoActorMap` | `gfx.cpp:188` |
| 16 | `HD_MASK_ALLE` | `kHdDbgMaskAlle` | `gfx.cpp:189` |
| 17 | `HD_TRACE_66` | `kHdDbgTrace66` | `gfx.cpp:190` |
| 18 | `HD_TRACE_INVBOARD` | `kHdDbgTraceInvBoard` | `gfx.cpp:191` |
| 20 | `HD_REFRESH_ALWAYS` | `kHdDbgRefreshAlways` | `gfx.cpp:192` |
| 22 | `HD_TRACE_ACTORS` | `kHdDbgTraceActors` | `gfx.cpp:193` |
| 23 | `HD_TRACE_OBJ` | `kHdDbgTraceObj` | `gfx.cpp:194` |
| 24 | `HD_DUMP_MASK` | `kHdDbgDumpMask` | `gfx.cpp:195` |
| 25 | `HD_ACTOR_ROOM_GATE` | `kHdDbgActorRoomGate` | `gfx.cpp:196` |
| 26 | `HD_TRACE_LIMBS` | `kHdDbgTraceLimbs` | `gfx.cpp:197` |
| 29 | `HD_TRACE_CURSOR_RGB` | `kHdDbgTraceCursorRgb` | `gfx.cpp:198` |
| 30 | `HD_AUTO_SHOTS` | `kHdDbgAutoShots` | `gfx.cpp:199` |
| 31 | `HD_DUMP_BG` | `kHdDbgDumpBg` | `gfx.cpp:200` |
| 32 | `HD_DUMP_CLEAN` | `kHdDbgDumpClean` | `gfx.cpp:201` |
| 33 | `HD_TRACE_ARM` | `kHdDbgTraceArm` | `gfx.cpp:202` |
| 34 | `HD_DUMP_SEQ` | `kHdDbgDumpSeq` | `gfx.cpp:203` |
| 35 | `HD_CAPTURE_INV` | `kHdDbgCaptureInv` | `gfx.cpp:204` |
| 36 | `HD_DUMP_CURSOR` | `kHdDbgDumpCursor` | `gfx.cpp:205` |
| 38 | `HD_TRACE_EFFEKT` | `kHdDbgTraceEffekt` | `gfx.cpp:206` |
| 39 | `HD_TINT_8BIT` | `kHdDbgTint8Bit` | `gfx.cpp:207` |
| 40 | `HD_SPY` | `kHdDbgSpy` | `gfx.cpp:208` |
| 41 | `HD_TRACE_DRAW` | `kHdDbgTraceDraw` | `gfx.cpp:209` |
| 42 | `HD_NO_ROWSPAN` | `kHdDbgNoRowspan` | `gfx.cpp:210` |
| 43 | `HD_NO_CLIPMASK` | `kHdDbgNoClipmask` | `gfx.cpp:211` |
| 44 | `HD_MASK_SPY` | `kHdDbgMaskSpy` | `gfx.cpp:212` |
| 45 | `HD_CLIP_8BIT` | `kHdDbgClip8Bit` | `gfx.cpp:213` |
| 46 | `HD_NO_A0RESTORE` | `kHdDbgNoA0Restore` | `gfx.cpp:214` |
| 47 | `HD_NO_MASKW` | `kHdDbgNoMaskw` | `gfx.cpp:215` |
| 48 | `HD_NO_RING` | `kHdDbgNoRing` | `gfx.cpp:216` |
| 49 | `HD_NO_SHADOWBLEND` | `kHdDbgNoShadowBlend` | `gfx.cpp:217` |
| 50 | `HD_ALPHA_SPY` | `kHdDbgAlphaSpy` | `gfx.cpp:218` |
| 51 | `HD_NO_REST8` | `kHdDbgNoRest8` | `gfx.cpp:219` |
| 52 | `HD_LAYER_MODEL` | `kHdDbgLayerModel` | `gfx.cpp:220` |
| 53 | `HD_NO_OBJECTS` | `kHdDbgNoObjects` | `gfx.cpp:221` |
| 54 | `HD_NO_ACTORS` | `kHdDbgNoActors` | `gfx.cpp:222` |
| 55 | `HD_TRACE_INVKEY` | `kHdDbgTraceInvKey` | `gfx.cpp:223` |
| 56 | `HD_TRACE_INVOPEN` | `kHdDbgTraceInvOpen` | `gfx.cpp:224` |
| 57 | `HD_TRACE_INVVERBS` | `kHdDbgTraceInvVerbs` | `gfx.cpp:225` |

## `HD_LAYER_MODEL`: bit 52, default off

- `HD_LAYER_MODEL` is bit 52 (`gfx.cpp:166`, table entry `:220`) and the one
  migration switch (`docs/MASKEN-MODELL.md:116`). It is read via `hdLayerModelOn()` from
  the same mask (`gfx.cpp:277-279`).
- **Default off:** the mask starts at 0 (`gfx.cpp:243`); without bit 52 the old
  visible behavior remains unchanged (`gfx.cpp:274-276`). To set it, either
  `HD_DEBUG=0x10000000000000` (bit 52) or `HD_LAYER_MODEL=1` via the table name is enough.
- **On:** `hdDebugMaskBuild()` clears the seven alpha special-case bits 16 `HD_MASK_ALLE`,
  47 `HD_NO_MASKW`, 51 `HD_NO_REST8`, 46 `HD_NO_A0RESTORE`, 48 `HD_NO_RING`,
  49 `HD_NO_SHADOWBLEND` and 45 `HD_CLIP_8BIT` (`gfx.cpp:256-259`); the rule `hdLayerAlpha`
  is in `gfx.cpp:231-240`, the UI-over-HD order in `hdLayerUiOverHd`
  (`gfx.cpp:303-305`). Removing the switch is Kolja's decision; this file
  only documents the current state.

## Remaining `getenv` Calls in `gfx.cpp` (15 names)

21 `getenv` hit lines in `gfx.cpp`: 16 real calls (15 literal names plus the
table loop `getenv(f.name)` in `gfx.cpp:247`) and 5 comment lines (`:269`, `:3218`,
`:4212`, `:5040`, `:5070`). The 15 names and their read locations:

| Variable | Read location in `gfx.cpp` | Effect |
|---|---|---|
| `HD_DEBUG` | `:244` | Numeric bitmask, see above; `strtoul` base 0. |
| `HD_TRACE_FG` | `:327` | Value `x,y,w,h` (`:2218-2229`); writes foreground share and deviation in the 8-bit window to `hd_fg_region.log` per frame (`:3324-3332`). |
| `HD_STATE_OFFSET` | `:328` | Value `0` disables the state offset `objState-1` in V8; otherwise the offset applies (`:2264-2275`). |
| `HD_DUMP_AT` | `:329` | Capture threshold in game time (`VAR_TIMER_TOTAL >= value`, otherwise frame number; `:2844-2856`); ends the run at `value+70` (`scumm.cpp:3342-3348`). |
| `HD_VERIFY_OBJECTS` | `:330` | Non-empty/not `0`: enables object check in debug builds (size, HD color count, position) and writes `VERIFY` (`:4213-4253`). |
| `HD_CAPTURE_FRAME` | `:331` | Non-empty and not `0`: frame clock from `_hdCaptureArmFrame`, step `HD_CAPTURE_STEP` (`:6394-6405`, `:6450-6453`). |
| `HD_CAPTURE_TIME` | `:332` | Non-empty and not `0`: game-time clock with `HD_CAPTURE_MS` and `HD_CAPTURE_SKIP_MS` (`:6394-6405`, `:6427-6449`). |
| `HD_DUMP_DIR` | `:333` | Target folder of the image sequence; without value `/opt/data/projects/comi-hd/work/dumps/hd_seq` (`:6422-6424`). |
| `HD_DUMP_DIV` | `:334` | Divisor of the composite capture, default 2, value > 0 applies (`:6470-6477`); `1` writes full size 2560x1920. |
| `HD_CAPTURE_STEP` | `:335` | Frame spacing in frame clock, default 3, at least 1 (`:335-336`, `:6399-6401`). |
| `HD_CAPTURE_MS` | `:337` | ms spacing in time clock, default 45, at least 1 (`:337-338`, `:6402-6404`). |
| `HD_CAPTURE_SKIP_MS` | `:339` | Skip first ms after the jump, default 0 (`:339-340`, `:6438-6441`). |
| `HD_DUMP_MAX` | `:341` | Upper limit of the image sequence, default 200 (`:341-342`, `:6465-6466`). |
| `HD_SPAN_MARGIN` | `:343` | Margin in 8-bit pixels around the visible span width, default 1 (`:343-344`, `:2505`, `:5052`, `:5104-5105`). |
| `HD_CLIP8_TOL` | `:345` | Tolerance radius in 8-bit pixels for `HD_CLIP_8BIT`, default 1 (`:345-346`, `:2506`, `:5053`, `:5142-5154`). |

## Capture and Reproducibility (direct variables outside `gfx.cpp`)

| Variable | Read location | Effect |
|---|---|---|
| `HD_FIXED_DELTA=<ms>` | `scumm.cpp:3236-3240` | Fixed time step per frame (>0). Without it the game state depends on compute load; with `20` two different engine builds deliver the same image. |
| `HD_JUMP_ROOM=<room>` | `scumm.cpp:3374`, `:3395`; `room.cpp:341-343`, `:371-385` | Switches into the room via `startScene` as the game does and arms the capture. |
| `HD_SAVE_SLOT` / `HD_LOAD_SLOT` | `scumm.cpp:3372-3373`, `:3382-3388` | Write / load save game (at frame 15). |
| `HD_EXIT_AFTER=<frames>` | `scumm.cpp:3350-3356` | Ends the run after n frames; checks the capture in the process. |
| `HD_DUMP_AT=<frames>` | `gfx.cpp:329`, `:2844-2856`; `scumm.cpp:3342-3348` | Capture time and end of run; details in the `gfx.cpp` table. |
| `HD_DUMP_SEQ` | bit 34 (`gfx.cpp:203`); `scumm.cpp:3325` | Image sequence from armed capture (`_hdCaptureArmed`; `room.cpp:371-385`, `scumm.cpp:3396`). The health check additionally reads `getenv("HD_DUMP_SEQ")` directly. |
| `HD_DUMP_DIR` | `gfx.cpp:333`, `:6422-6424` | Target folder of the image sequence, see `gfx.cpp` table. |
| `HD_SKIP_SMUSH=1` | `smush/smush_player.cpp:1252-1254` | Skips cutscenes so a capture run reaches gameplay directly. |

Image sequence clock and limits are in the `gfx.cpp` table: `HD_CAPTURE_FRAME`,
`HD_CAPTURE_TIME`, `HD_CAPTURE_STEP`, `HD_CAPTURE_MS`, `HD_CAPTURE_SKIP_MS`, `HD_DUMP_MAX`,
`HD_DUMP_DIV`.

### Capture Health Check

An image sequence that is not created looks like a measurement result, but is none. Two
guards against this:

* **Engine.** It counts every written HD capture (`_hdSeqWritten`; only when the file
  was written and width as well as height are greater than 0, `gfx.cpp:6487-6492`). If the
  run ends via `HD_EXIT_AFTER` or `HD_DUMP_AT` and the counter is 0, it writes
  `HD_DUMP_SEQ ist gesetzt, aber keine einzige Aufnahme geschrieben (Raum .., Aufnahme scharf=..)`
  and exits via `fatalError()` with return value 1 (`scumm.cpp:3324-3335`). The
  abort is therefore in the log and in the exit code, not in a silent empty measurement.
* **Capture folder.** `harness/aufnahme_wache.sh <folder> [minimum count]` checks every file
  after the run: header line complete, width and height greater than 0, image data not
  truncated (`harness/aufnahme_wache.sh:37-55`). Too few usable images yield return
  value 2 with a clear message (`:57-62`). This also catches runs that the engine ends via
  `timeout`. Example for a measurement run:
  `harness/aufnahme_wache.sh work/dumps/hd_seq 60`.

Note for evaluation: `comp=2560x0` in `HD DEBUG` means height 0 and therefore no
pixels (`gfx.cpp:6281`, `:6487-6492`). The step captures carry their size in the
header (`P6\n1280 0\n255\n` is an empty area); `aufnahme_wache.sh` does not count such
files as an image (`harness/aufnahme_wache.sh:44-47`).

## Diagnosis

The old individual variables are bits of the `HD_DEBUG` mask (bit numbers see table):

| Switch | Bit | Effect and read location |
|---|---:|---|
| `HD_TINT_8BIT` | 39 | Colors every pixel drawn from the 8-bit layer magenta (`gfx.cpp:3264-3265`). Also counts the source in `hd_fg.log` (`gfx.cpp:3370-3375`). |
| `HD_SPY` | 40 | Writes every drawn 8-bit texture: `OBJ` (`object.cpp:673`, `:707-712`) and `AKOS` (`actor.cpp:2573`, `:2578-2582`). Missing HD textures with path are written by `hd_object_manager.cpp:284-287` or `:380-384`; that file still reads `HD_SPY` directly via `getenv` (`:274`). |
| `HD_TRACE_DRAW` | 41 | Traces object, costume and verb accesses (`gfx.cpp:2479`, `:4792`, `:4827`; `object.cpp:673-674`, `:756`, `:1896`; `verbs.cpp:1076`, `:1290`). |
| `HD_SKIP_SMUSH` | no bit | Direct variable in `smush/smush_player.cpp:1252-1254`, see capture table. |

`HD_LEGACY_CAMX` no longer exists in the code (no `getenv` and no bit; the switch
from group 3 was removed with M4) and is therefore no longer listed here.

## Log Files

The engine writes the files under `/opt/data/projects/comi-hd/work/dumps/` (in the
project also referred to as `work/dumps/`):

| File | Content |
|---|---|
| `work/dumps/hd_room.txt` | Actually loaded room, rewritten with `"w"` (`room.cpp:405-408`). Delete before every run, otherwise it reports an old value. |
| `work/dumps/hd_fg.log` | Every 30 frames: room, HD room, `fgVon8bit`, `von8bit` (= `visW*visH`), percentage, `xstart`, camera left and source counters actor/object/other (`gfx.cpp:3365-3377`). |
| `work/dumps/hd_fg_region.log` | Only with `HD_TRACE_FG=x,y,w,h`: per frame `fg`, `diff`, `total`, rectangle, `xstart`, `clean` (`gfx.cpp:2208-2229`, `:3324-3332`). |
| `work/dumps/hd_spy.log` | Every drawn 8-bit texture: `OBJ nr= state= x= y= w= h=` (`object.cpp:707-712`) or `AKOS nr= frame= x= y=` (`actor.cpp:2578-2582`). |
| `work/dumps/hd_missing.log` | Missing HD textures: `NOMAP` (not in directory, `hd_object_manager.cpp:284-287`) or `MISSING` (directory yes, file no, with path, `:380-384`). |
| `work/dumps/hd_skip.log` | Reason why a composition was skipped: `draw ...` (`gfx.cpp:820-827`), `smush` (`:2560-2562`), `vis leer ...` (`:2832-2835`), `capture-skip inv=1 ...` (`:6367-6371`). |

## Verification Tools

| Tool | Purpose |
|---|---|
| `harness/aufnahme_wache.sh` | Check capture folder for usable PPM images, return 2 on empty measurement. |
| `harness/room_by_room.py` | Measure room by room, result immediately into a CSV (`gleicher_frame.csv`). |
| `harness/final_sweep.py` | Capture run with save game and `startScene`, same frame per room against 8-bit. |
| `harness/steps_room.py` | Measure deviation from the 8-bit image of the same frame per build step. |
| `harness/steps_diff.py` | Difference of one build step: share, area, average color. |
| `harness/shift_probe.py` | Best offset between HD and 8-bit. |
| `harness/bildfolge.py` | Invocation: `python3 harness/bildfolge.py <folder> [--csv <path>] [--json <path>] [--max-offset N]`. Evaluates h/r image sequences from `<folder>` or `<folder>/seq`: flicker metric per frame (luma change > `SCHWELLE=25`, where 8-bit stays unchanged) and best offset per horizontal strip (`bildfolge.py:1-33`, `:296-305`). |
| `harness/seq_metrics.py` | Invocation: `python3 harness/seq_metrics.py <run-folder>`. Thin wrapper around `bildfolge.werte_aus`; reads h/r images from `<run-folder>` or `<run-folder>/seq` and writes `<run-folder>/seq_metrics.csv` and `<run-folder>/seq_metrics.json` (`seq_metrics.py:1-27`). |
| `harness/crop_pair.py` | Place crops of two captures (8-bit against HD) side by side. |
| `harness/make_steps_image.py` | Place 8-bit capture and two build steps side by side. |
| `harness/dumps.py` | Read PPM, check header/size, compare and scale. |

The image sequence tools share one calculation: `harness/seq_metrics.py` is a
wrapper around `bildfolge.werte_aus` (`harness/seq_metrics.py:14-27`). `harness/bildfolge.py`
writes with `--csv` the columns `idx,frame,flimmer_px,flimmer_share,versatz_dx,
versatz_dy,versatz_uneinheitlich,strip_dx,strip_dx_std,md5_h,md5_r`
(`harness/bildfolge.py:55-59`, `:221-233`) and with `--json` additionally a frame list and
summary (`:235-292`); `seq_metrics.py` stores the same data under
`<run-folder>/seq_metrics.csv` and `<run-folder>/seq_metrics.json`
(`reports/konform/BEFUND_BILDFOLGE_ZUSAMMEN.md:1-56`). Limit: both compute on
existing h/r image sequences; whether the rooms to be measured exist with at least 30 images
is a separate measurement.

## Notes from the Measurements

- **Delete the room trace before every run.** `hd_room.txt` is only written with `"w"` when
  a room loads (`room.cpp:405-408`); otherwise it reports a room that was never loaded.
- **Check the denominator.** A foreground share of "6 percent" was wrong because 8-bit pixels were
  divided by HD pixels. Correct is the share `fgVon8bit / von8bit` with
  `von8bit = visW * visH` (`gfx.cpp:3370-3374`): 302080 / 307200 = 98.3 percent.
- **One image is not a measurement.** Flicker and scroll errors need image sequences
  (`HD_DUMP_SEQ`, bit 34, `gfx.cpp:6362-6461`; `hd_fg.log` every 30 frames, `:3365-3377`).
- **Signal color beats statistics.** `HD_TINT_8BIT` (bit 39, `gfx.cpp:3264-3265`) says exactly
  where 8-bit is; every correlation in this work produced false alarms.
