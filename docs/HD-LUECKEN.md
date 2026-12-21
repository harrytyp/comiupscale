# Missing HD Textures: Four Cause Classes and the Current Finding

Goal: no more 8-bit graphics in the finished image. For that, every visible 8-bit texture
must be assigned to a cause. These four classes are to be distinguished:

| Class | Identifying feature | Tool |
|---|---|---|
| 1 missing | no file in the asset directory | `hd_missing.log`, `NOMAP`/`MISSING` |
| 2 not loaded | file present, engine never requests it | `hd_spy.log` + directory comparison |
| 3 wrong position | HD drawn, but offset | compare 8-bit and HD box per image |
| 4 scrolls/scales wrong | offset or scale drifts over the image sequence | comparison over the sequence, `shift_probe.py` |

## Finding of 24.10.2026

**Class 1 is across the board.** Comparison of the asset directories:

```
94 Räume mit HD-Hintergrund
65 Räume mit HD-Objekten
29 Räume mit Hintergrund, aber ohne jedes Objekt-Asset:
   2, 4, 5, 6, 7, 8, 11, 17, 25, 27, 29, 38,
   40, 41, 42, 44, 45, 46, 47, 48, 49, 50, 57, 79, 88, 89, 90, 93, 94
```

**Class 2 in the ship scenes.** The texture trace (`HD_SPY=1`) shows for room 47:

```
216 × AKOS nr=254 frame=8      (Figur)
  1 × OBJ  nr=1367 state=1 x=0 y=0 w=640 h=480
```

A single object covers the whole screen and is drawn in 8 bit. The
engine requests **no** HD image for it (`hd_missing.log` stays empty), because full-screen objects
count as "not suitable for runtime compositing" in the object path. In rooms such as 40-50 the
room background itself is such an object: the HD image is loaded but overdrawn in 8 bit
in return.

Proof of visibility: with `HD_TINT_8BIT=1`, 97.4 percent of the image is magenta, and
the foreground counter reports 302080 of 307200 pixels (98.3 percent).

## The Source of the Pipeline Is Itself Incomplete

All object textures are created from `/opt/data/dist/comi-original-assets.zip`
(`reupscale_objects.sh` reads exclusively from it). In this ZIP lie:

```
objects/  ->  1365 Bilder
Raum 0003 ->   366 Bilder
Raum 0047 ->     0 Bilder
Raum 0041 ->     0 Bilder
Raum 0089 ->     0 Bilder
```

The 29 rooms are therefore missing not at upscaling but already in the raw collection.
The error sits in the step that produces this ZIP, not in the upscaler and not in the
engine. As long as the ZIP is incomplete, no fix on the renderer, however good, can repair the
rooms.

Order for fixing:

1. Complete the ZIP for the 29 rooms (extract objects from the game data)
2. `bash scripts/reupscale_objects.sh --objects`
3. `python scripts/build_object_map.py`
4. `python scripts/check_texture_packs.py` and `python scripts/rebuild_texture_packs.py`
5. Repeat measurement (`HD_TINT_8BIT=1`), compare magenta share

## Next Steps

1. **Extract objects for the 29 rooms** and include them in the texture packs
   (pipeline, not individual case). Afterwards rebuild `config/object_map.json`.

   Procedure per room, as the existing objects were created:

   ```
   nutcracker sputm room decode COMI.LA0 <raum>     # legt <raum>/OBJS/*.png an
   # jede Objekt-PNG auf 4x hochskalieren und als hd/objects/<raum>_<name>_<state>.png ablegen
   python scripts/build_object_map.py               # Objektnummer -> Name/Zustand
   python scripts/check_texture_packs.py            # Pack vollstaendig?
   ```

   `scripts/full_pipeline.sh` extracts only the backgrounds in line 95 (`bg_<room>.png`).
   Object extraction is missing there as a step - it must go into the pipeline, not as
   manual work alongside. Exactly this gap explains the 29 rooms without object assets.
2. **Treat full-screen objects as background**: if an object is as large as the
   screen and an HD version exists, the 8-bit version must not be drawn over it.
   That is a rule in the drawing logic.
3. Check classes 3 and 4 afterwards; they need image sequences, not single images.

## Why Earlier Measurements Did Not Find This

Backgrounds were compared, never the individual textures. A full-screen object that
covers the HD background looks "conspicuous" in every metric, because the image matches the
original - just at the wrong resolution.

## Attempt: Do Not Draw Full-Screen Object Over HD

Rule built in (`object.cpp`): if an object covers at least the screen and an
HD background is loaded for the room, it is not drawn; every case lands in
`work/dumps/hd_fullcover.log`.

Result: the rule takes effect in room 87 (`SKIP room=87 obj=1367`), **not in room 47**.
There the foreground remains at 98.3 percent, and no SKIP line appears - the
full screen is thus not drawn via `drawObject` after the room jump, but via
the room image path (`redrawBGStrip`/room drawing).

Next step: apply the same rule in the room image path or rebuild the 8-bit screen after
loading the HD background. Setting `_bgNeedsRedraw` at load did
not suffice.

## Important: The hide is solved - here is it not new reopened

The question „from when blend we a object from" is already answered and in the Code solved:
The drawing stage measures the **actually visible pixel** (`visiblePixels`, sample
Over each fourth line/column). Closed inventory (object 114) has around 640 visible
Pixel, open six-digit; under one third the surface applies it as closed and is
Hidden. This rule remains untouched.

The error lies elsewhere: The **missing-mask** (`hdMissingMask`) is from the *declared*
Object size built, not from the visible pixels. For object 114 means the 640x472 instead of
640 pixel - the mask covers the whole screen, and the foreground check decides
Not more on the image content.

Evidence (`HD_SPY=1`, first run):

```
FG sx=0 sy=0 cur=242 clean=242 maske=1     <- gleicher Wert, trotzdem Vordergrund
MASKE obj=114 w=640 h=472 rx=0 ry=0        <- deklarierte Groesse, nicht sichtbare Pixel
```

The both attempts, the over area coverage to solve, are again withdrawn - they
Had the solved topic a second times reopened. Correct is, the mask with **the same**
Visibility check to build how the drawing stage.

## Who the missing-mask fills

With `HD_SPY=1` logged (`hd_maskobj.log`). In room 47 is it **object 114** - the
Inventory background, closed, but with 640x472 over the whole image:

```
MASKE obj=114 w=640 h=472 rx=0 ry=0 state=0
```

So that is the missing-mask complete set, and the foreground check decides
Not more using the image content: The first logged pixel show
`cur=242 clean=242 maske=1` - Same value, nevertheless foreground.

The exception for area-covering objects (90 percent) stands in the Code, acts but still
Not; the log line gives now also `visW x visH` from, so that the next run shows,
On which number the condition fails.

## Three attempts, all without effect on room 47

| Attempt | result |
|---|---|
| Full-screen object in `drawObject` skip | takes effect in room 87, not in 47 (no skip-line) |
| `_bgNeedsRedraw` After the load the hd-background's | no change |
| Full-screen object from `hdMissingMask` exclude | no change (98,3 % / 97,37 % unchanged) |

**The open contradiction**, the as next clarified are must:

```
Stichprobe der Vorlage gegen den Bildschirm:  0,8 % abweichend  (4800 Pixel, Raster 8)
Schleife im Zeichenlauf:                     98,3 % Vordergrund (302080 von 307200)
```

Both numbers come from from same Build, same frame, the same buffering - and they
Contradict itself. So distinguish they itself in something, the i still not see: Other
Buffer, other point in time in the frame or a other Zeilenbasis.

Next step: In the loop the first 20 deviating pixel with coordinates and
Both color indices log. So that is in one run proven, what there really
Compared is, instead of the third hypothesis to follow.

## Fixed: Mask uses now the same visibility check

The missing-mask checks before the entry, how many pixel the object box itself actually
From the clean background distinguish (sample all 4 pixel). Under one quarter applies
The object as not visible - the same rule, the the drawing stage for the hide
Uses, only a spot further. It is so that **no new rule**, but the existing
Decision on the second spot.

Measurement room 47 (same run, fixed Zeit):

```
vorher:  Vordergrund 98,3 %   Magenta 97,37 %
nachher: Vordergrund  1,0 %   Magenta  0,00 %
```

The image is continuous HD, no Magenta more. In the last image one consequence rises the
Magenta-share again on 97 percent - there changes the scene (inventory/transition), the is
The next own Fall.

## Measurement after the Fix (all scrolling rooms, HD_TINT_8BIT)

Share the image area, the still from the 8-bit-layer comes:

```
0,00 %  22, 40, 45, 46, 47, 48, 49, 50, 51, 53, 55, 60, 75, 79
0,01 %  14        0,02 %  61, 70
0,86 %  15        1,17 %  41
3,37 %  44        4,46 %  33
8,02 %  86
keine Aufnahme: 25, 42, 43
```

Before the Fix: Room 47 at 97,37 percent. The upper decks 44 until 51 lay between 0 and
3,4 percent instead of at 97.

Raw data: `docs/magenta-anteil-scrollende-raeume.csv`.

## Remaining percentages after the Fix: Missing object-assets, not drawing error

Room 86 was the highest remainder (8,5 percent Magenta). Evaluation the missing-mask:

```
29 Objekte in der Maske   (105, 114, 115, 116, 1337, 1339, 1340, 1341, ...)
 6 HD-Assets fuer Raum 86
23 Objekte ohne HD-Bild
```

So that is the remainder class 1: The objects are not present, not wrong drawn. For
Rooms 33, 44 and 41 applies the same pattern in smaller extent (4,5 / 3,4 / 1,2 percent).

## Recording also without jump arm

`_hdCaptureArmed` Hung on the jump (`HD_JUMP_ROOM`). Rooms, the above it not reachable are
(25, 42, 43, 86), Delivered therefore **null** images, although the run clean ran through
(`rc=0`, 240 images). Now switches also the successful load one hd-background's the
Recording sharp, provided that `HD_JUMP_ROOM` set is. Room 86 delivers so that 80 images.

## Class 2 found: Assets present, object table incomplete

Work list creates (`docs/fehlende-objekte.txt`, per room the objects, the without hd-image
Drawn are). First result:

```
Raum 15: 25 Objekte in der Fehlt-Maske, aber 21 HD-Assets vorhanden
config/object_map.json: 560 Einträge, obj 398/399/403 fehlen
hd/objects/0015_bottomless-mug-object_0000.png  u. a. existieren
```

The is **class 2**: The file is there, the Engine finds they not, because the assignment
Object number → name is missing. No missing Asset, no drawing error - a gap in the
Table.

`scripts/build_object_map.py` Runs currently not through:

```
ImportError: cannot import name 'load_resource' from 'nutcracker.sputm.resource'
```

The import-paths in the script fit not to the installed nutcracker-version (the
Extraction itself, `extract_all_raw.py`, uses other paths and runs). The is to
Repair, before the table new built are can.

## Correction: It is yet class 1

The assumption, the object table prevent the load existing Assets, was wrong. For
Room 15 contains `config/object_map.json` 19 entries, and the existing images are
Correct assigned:

```
412 -> bottomless-mug-object -> hd/objects/0015_bottomless-mug-object_0000.png
```

The objects in the missing-mask (398, 399, 403, 405, 406, ...) have on the other hand **no** image -
Neither in the table still in the directory. They are missing in the extraction.

So that applies for all remainders the same: **class 1, missing object images**. The table is in
Order; the table builder was only additional broken (import path) and is repairs.

The difference between „Assets present" and „objects in the mask" comes therefore, that the
Count blanket per room occurred: 21 images for room 15 means not, that the 25 drawn
Objects supplies are - it are different objects.

## Tool: DOBJ complete read out

`scripts/dump_dobj.py` Gives the object directory from (number, name, room, state):

```
1401 DOBJ-Einträge
 398  gold-tooth-object   room=15
 399  town-mudpuddle      room=15
```

So that is provable, which objects it in the game gives. Object 398 exists so - be image
Is missing in the collection, not in the game data.

## Extraction: Rooms with and without objects

`extract_all_raw.py` Reports now per room the number the objects. First measurement:

```
Room 47: mask index None (0/0 objects agree)  ->  0 Objekte
Room 86: mask index None (3/6 objects agree)  ->  6 Objekte
```

Room 47 has in the game data **no** object images; be full screen is a room image.
Room 86 has six, drawn are twenty-one.

The extraction covers only one part the rooms from (40 from 94 had object files). The is
The actual pipeline-gap: `read_objects` Delivers for many rooms nothing, and the
Reason for it is still not certain.

## Why some rooms no object images deliver - examined

Tools: `scripts/count_obim.py` (OBIM per room), `scripts/obim_struktur.py` (setup per OBIM),
`scripts/dump_dobj.py` (Object directory, 1401 entries).

```
Raum 15: 43 OBIM      Raum 86: 29 OBIM
Raum 41:  0 OBIM      Raum 47:  0 OBIM
```

Rooms 41 and 47 have **no** object images in the game data - there is nothing to fetch,
The full screen is a room image.

At 15 and 86 have many OBIM **only one head (IMHD) and no image (IMAG)**:

```
OBIM 0: {'IMHD': 1, 'IMAG': 1}
OBIM 1: {'IMHD': 1}          <- kein Bild
OBIM 2: {'IMHD': 1}          <- kein Bild
```

Such objects draw its image from one other source. Two changes are built in,
Have the measurement but still not moves:

1. `read_objects` In the v8-branch reads additional `IMxx`-blocks, if no `IMAG` there is.
2. `HdObjectManager::loadObject` Searches under the other rooms the same object's further,
   If the path in the current room is missing.

Measurement afterwards: Room 86 8,65 → 8,39 percent, room 15 0,86 → 0,99 percent. So **not**
The solution - the images exist evidently also under other room keys not.

Next approach: For a concrete object (86, number from `hd_maskobj.log`) check, whether it
In the object directory at all one file names has, and whether this name somewhere in
`hd/objects/` Lies. So that is decided, whether it a extraction- or a assignment problem
Is - for exactly this object, not for the whole room.

## The object table was incomplete - 560 from 1401

The reason, why objects how `1339 soggy-paper-cone` (room 86) never a hd-image get
Could: `config/object_map.json` Contained only objects with existing image file - **560 from
1401** Entries the object directory. For the remaining 841 knew the Engine not once
The names, so could they also no shared image find.

The table builder takes now **all** dobj entries on (name, room, state), also without
File, and added references on shared images (the `-icon`-version in one other room).

```
object_map.json: 1401 Einträge   (vorher 560)
841 Objekte ohne Bilddatei aufgenommen
```

Effect on the measurement: **no.** room 86 8,65 → 8,72 percent, room 15 0,86, room 33 4,44,
Room 44 3,29 - all in the area the fluctuation.

So that is proven: The objects, the in 8 Bit drawn are, have in the game data
**No own image**, and the shared icon-version takes effect only in individual cases (a hit).
For the remainder would have to the image from one other source come - candidate are the
Inventory-/icon-objects, the as own objects with own number kept are.

## State's-mirroring: Built in, but not the cause

State 1 is in COMI the mirrored version from state 0. Is missing the image for the
Drawn state, takes `HdObjectManager` now the basis-image and mirrors it -
In `getObjectSurface` (the masks- and Zeichenpfad) **and** in `loadObject`.

Affected are 49 objects in the game, to the example:

```
275 cannon-treasure-door    Raum 9   Dateien [0]  fehlt [1]
434 town-bush-plaque        Raum 15  Dateien [0]  fehlt [1]
1335 pepper-mill            Raum 86  Dateien [0]  fehlt [1]
```

Measurement afterwards: Room 86 8,58 percent, room 15 0,99 percent - unchanged. The mirroring is
Nevertheless correct (they closes a real gap), they explains the remainder but not.

## The remainder in room 86 is a single object without image

The magenta-surfaces in the image were directly located (`harness/magenta_orte.py`, 32he-blocks,
Back-calculation on room pixels). Result: A vertical strip at x 560-600, y 176-352.

At camera 592 falls the exactly on:

```
1360  carnival-snowcone-sign  rx=1152 ry=248  224x120   ->  0 Assets
```

The is the visible remainder. The object has no image in the collection. At the other
Rooms lies the same Fall before (`1350 soda-jerk-object`, room 86, also 0 Assets).

## How ScummVM the object image fetches (code-evidence)

`getObjectImage` In `engines/scumm/object.cpp` (v8): `IMAG` → `WRAP` → `OFFS` + `BOMP/SMAP`.
Is missing the `IMAG`-Block, gives the function `nullptr` back and it is **nothing** drawn.

From it follow two statements:

1. Objects, whose OBIM only `IMHD` contains, are for the image invisible - they can no
   8-Bit-remainder create. The magenta-surfaces come from so from objects **with** `IMAG`.
2. Such objects again are extractable, and for room 86 were six creates.

So that remains a contradiction open: The missing-mask names 21 objects for room 86, the
Extraction creates six - and at least one the named (1360
`carnival-snowcone-sign`) has neither in the collection still under its names a image.

Next step: The six extracted names the 21 masks-objects compare.
So that stands fixed, whether the mask objects names, the at all not drawn are (then is the
Mask to far), or whether images under one other names arise (then is the
Name formation the Problem).

## Course correction: The remainder comes not from objects

Three evidence, independent from each other:

1. `hd_missing.log` Is at one room-86-run **at all not created** - `HdObjectManager` reports
   No single missing object.
2. The extraction wins 6 objects from 29 OBIM; the remaining 23 have only `IMHD` and no
   Image block (`obim_struktur.py`). Without image block draws ScummVM nothing (`getObjectImage`).
3. The hd-background is on each camera position to 99,8 percent covering - it gives no hole,
   The one with one Alpha-Test find could.

The magenta-strip moves besides with the camera (x 560-608 in the first image, x 192-240 in the
Second), not with one object.

So that applies: The visible 8-bit-surfaces arise in the **background-path** from
`renderHDComposite` - The hd-layer covers there not from, although the image covering is. The
Earlier conclusions („missing object-assets") are so that refutes; the object table and the
State's-mirroring remain nevertheless correct corrections, they fix only something other.

Next step: In the composite per image the used offsets log (SD left, HD
Left, scaling) and with the position the strip compare. So that is the spot in the Code
Named instead of in the image searched.

## The remainder is the foreground-layer the room's

The signal color sits on `palFg` - the foreground-pixels the room image's. And exactly this
Layer is missing in the whole chain:

```
hd/              backgrounds, costumes, fonts, objects, objects_layers
Roh-Extraktion   backgrounds, costumes, fonts, objects, objects_layers
```

No `foreground`, no `SMAP`, no `PF`. The hd-backgrounds were from the *background*
Upscaled; the foreground-layer draws ScummVM to the runtime above it, and in the hd-sentence gives
It for it nothing. Where the foreground empty is, falls it not on - therefore see the most
Rooms clean from. In room 86 is he a vertical strip, and the moves with the camera,
Because he part the room image's is.

The explains all observations on once:

- `hd_missing.log` Remains empty - it is no object.
- The OBIM without image block are irrelevant - they are not drawn.
- The hd-background is covering - the foreground lies above it, not in it.
- The strip moves with the camera - he belongs to the room, not to one object.

Next step: The foreground-layer (PF/SMAP) extract, upscale and in the composite
Over the hd-background place. So that disappears the remainder - and admittedly for all rooms, not
Only for room 86.

## Measurement: The 8-bit-pixel come from from objects, and the objects have no image block

The Engine counts now itself, who the 8-bit-pixel paints (`HD_TINT_8BIT`, line `quelle:` in
`hd_fg.log`):

```
fgVon8bit 21,9 %   Figur 5.363 (8,0 %)   Objekt 62.028 (92,0 %)   sonst 0
```

Assignment the magenta-surfaces to the mask rectangles (same run, same image):

```
obj 1341  104x184 bei (  8,224)  magenta 78,2 %   14.973 px
obj 1349   72x112 bei ( 48,216)  magenta 89,6 %    7.222 px
obj 1348   96x168 bei (192,160)  magenta 40,0 %    6.445 px
obj 1339   72x48  bei (280,312)  magenta 50,1 %    1.733 px
```

This objects are **no** fl-objects (`fl=0` on all mask entries), fetch its image so
According to `getOBIMFromObjectData` from the room itself:

```cpp
ptr = getResourceAddress(rtRoom, _roomResource) + od.OBIMoffset;
```

In room 86 have but 24 from 29 OBIM only one head:

```
1  snowcone-object        IMHD
2  dinghy-dogs-hair       IMHD
4  soggy-paper-cone       IMHD
...
25 carnival-snowcone-sign IMHD
```

So that stands the contradiction fixed and is narrow outlined: The objects are drawn, have
In the room but no own `IMAG`-Block. The next step is a individual log-entry on
The Zeichenstelle - the resolved obim-pointer and the there found Tags for `obj=1341`.
So that is proven, whether ScummVM forward in the next OBIM runs or the images from one
Other structure fetches.

## The remainder are figures - proven through disable

Instead of the source from coordinate boxes to close (what in the wrong led: 92 percent
"objects" was pure geometry, because the boxes half screens large are), leave itself
Drawing paths disable and measure:

```
normal                     8,65 % magenta
HD_NO_OBJECTS=1            8,74 %   unverändert
HD_NO_ACTORS=1             0,00 %   alles weg
HD_NO_ACTORS=1 HD_NO_OBJECTS=1  0,00 %
```

So that is proven: **each remaining 8-bit-surface belongs to one figure.** objects,
Background, object table and object states are as cause excluded - each this
Assumptions is so that refutes, not only disputed.

`hasCostume()` Reports in the process no miss (the new `hd_costume_miss.log` remains empty),
So finds the Engine a hd-image and places one entry on. The figure is nevertheless in
8 Bit drawn - the error lies so that **after** the entry formation, at the draw the
Entry's (load the surface or coverage check), not at the search.

Switch: `HD_NO_OBJECTS` (object.cpp, `drawObject`), `HD_NO_ACTORS` (actor.cpp,
`drawActorCostume`, Not in the hit path).

## Figure found, load in order - the error lies in the coverage

Two ways, on those a figure silently in 8 Bit remains, are now logged:

- `hasCostume()` Without hit → `hd_costume_miss.log` - **remains empty**
- `loadCostume()` Fails fehl → `hd_costume_loadfail.log` - **remains empty**

Both files arise at one room-86-run not. The Engine finds the hd-image so and
Loads it. Nevertheless remains the figure in 8 Bit visible (switch-off test: Without figures 0,00 percent).

So that is the cause on the **coverage** narrowed: The 8-Bit-Silhouette the figure is
Larger as the surface, the the hd-texture overlaps - or the order in the composite leaves
magenta stand, where the hd-figure not suffices. The is the last spot before the target.

## Alpha-holes in the costume: Measured, but not the cause

The visible figure in room 86 is `akos=438` (file `LFLF_0086_AKOS_0438_aframe_0.png`,
672x544). They has very many transparent spots **inside** the Silhouette:

```
transparent gesamt   65,0 %
Loecher innen        110.759 Pixel = 30,3 % der Bildflaeche
```

The seemed the explanation: The Engine draws the hd-figure, on the holes remains the
8-Bit-figure stand. `hdFillAlphaHoles` Ran with 3 passes and fills one Ring per
Pass - so on 200 increases and measured:

```
Raum 86: 8,72 % magenta - unveraendert (vorher 8,65-8,74)
Nebenwirkung: Lauf deutlich langsamer (80 -> 44 Bilder je Messung)
```

So that is also the refutes, and the change was withdrawn. The holes are
Present, but not the cause the 8-Bit-Rests.

Open remains so that alone the coverage question in the composite: The rectangle, in the the hd-figure
Written is, against the surface the 8-bit-figure in the same image.

## Decomposition the composites in its stages

The Engine writes with `HD_DUMP_STEPS=1` each intermediate state. Over room 86 measured:

```
1_hintergrund    0,00 % magenta
2_vordergrund   21,94 %
3_objekte       21,94 %     Objekt-Schritt deckt nichts ab
4_kostueme       8,72 %     Kostüm-Schritt deckt 13,22 Punkte ab
fertig           8,72 %
```

So that is the remainder **quantifies**: The costume step covers 60 percent the 8-bit-foreground
From and leaves 8,72 points stand. The object-step carries nothing at - its pixel are
Either already earlier covered or he draws not over they.

Together with the switch-off test (without figures: 0,00 percent) means the: The hd-costumes cover the
8-Bit-Silhouette the figure only partly. The remaining 8,72 percent are the difference
Between 8-bit-figure and hd-figure - alignment, scaling or Form.

## The costume images are there - they are only not used

Room 86 has hd-costumes for **AKOS 0423 until 0438** (16 costumes, 823 files). Nevertheless get
Only **two** actors one hd-entry (`ai=18` → akos 432, `ai=20` → akos 438). The remaining
Are 8 Bit drawn, although its image is present.

The remaining surfaces are compact and high, not flat - so figures/props, no shadow:

```
Flaeche 55808   58x100 Bildschirmpixel   Fuellung 0,60
Flaeche 26276   42x84                    Fuellung 0,47
Flaeche 10964   31x47                    Fuellung 0,47
Flaeche  6640   22x24                    Fuellung 0,79
```

The failure is so that in the collection step the entries to search (`gfx.cpp`, loop over
`_actors` From ~2700). There gives it exactly two silence outputs, the no entry create and
Nothing log:

- `sameCel && firstCel > 0` Is wrong **and** the limb-loop finds nothing, because
  `_hdNumLimbs == 0` Is or all `_hdLimbCel[li] <= 0` are.
- `!a->_visible` Or. `_costume == 0` (Counts `step26_noCostume`, without number).

The first Fall is the probable: A actor without limb-data creates neither entry still
Log line and remains so that complete in 8 Bit. Exactly there is as next a
Log line with `ai`, `_costume`, `_hdNumLimbs` and the limb-cels necessary - and for the Fall
Without limb-data a fallback on the complete costume image.

## Shadow in HD: The remainder falls

Cause was the omission `if (a->_shadowMode != 0) continue;`. The probe shows, that exactly
The missing actors this value tragen:

```
ai=1   akos=399  sichtbar=1  schatten=3  limbs=2  cel0=13
ai=12  akos=429  sichtbar=1  schatten=3  limbs=3  cel0=7
```

New: Shadow are drawn, but not with its texture, but as darkened version
(RGB on 45/40 percent, opacity 150/255) on one own copy - the cache
Remains untouched. So that is the shadow sharp and from the background independent.

Measurement (magenta, center the run's):

```
Raum 86   8,65 -> 1,31 %     (max 1,91)
Raum 15   0,86 -> 0,29 %
Raum 33   4,44 -> 0,17 %     (einzelne Bilder bis 7,06)
Raum 41   1,17 -> 0,00 %
Raum 44   3,29 -> 7,14 %     <- Verschlechterung, offen
```

Room 44 is the single step back: With `HD_NO_ACTORS=1` falls he on 2,78 percent, the
Remaining 4,36 points come from so from actors - there is to check, whether many shadow actors
The entry buffer (256) fill and real figures displace.

## Objects without own image belong to the room image

Many OBIM tragen only one head (IMHD) and no image (IMAG). ScummVM draws they not -
They are part the room image's, and the hd-layer covers they already from. The missing-mask marked
They nevertheless and created so that one remainder, the it at all not gives.

Now is before the entry in the mask checked, whether the object in the game data a image has:

```cpp
if (!getObjectImage(getOBIMFromObjectData(mod), mod.state & 0xF))
    continue;
```

**Effect (magenta, center the run's):**

```
Raum 86   1,31 -> 0,02 %
Raum 44   7,14 -> 3,85 %
```

Room 44 has afterwards still 3,85 percent, of it 3,72 from figures (`HD_NO_ACTORS=1` → 0,13 percent).
The affected actors tragen `schatten=3` (akos=2 and akos=253).

## Shadow: Black and transparent, not darkened figure

The first version multiplied the costume colors (RGB 45/40 percent) and kept so that the
Color tone the figure - the shadow acted brownish and how a part the image's. Correct is a
Pure shadow: Black, opacity from the alpha-mask the costume's.

```cpp
const uint32 a = (c >> 24) * 55 / 100;
row[sx2] = (a << 24);      // schwarz, 55 Prozent der Maskendeckkraft
```

So that darkens the shadow only from and carries no own colors. Measurement: Room 86 remains at
0,02-0,04 percent.

## Only Modus 1 is a shadow

`_shadowMode` Carries not only shadow: Room 44 leads the player figure (`akos=2`) with the
Value 3. Who `!= 0` as shadow treated, paints so real figures black to - exactly the
Effect, the as "brownish shadow" stood out.

With `_shadowMode == 1`:

```
Raum 86   0,03 %
Raum 44   3,87 %
```

Room 86 remains so that clean, without that figures darkened are - the darkening was for
The coverage never necessary. Room 44 unchanged; there lies the remainder elsewhere.

## Room 44: The hd-sentence sat around the camera offset to far left

Measured with the own measurement setup (copy the Release-Binary, whose diagnostic paths on one
Own folder show, so that parallel tasks itself the captures not delete):
`HD_TINT_8BIT=1`, `HD_FIXED_DELTA=20`, `HD_JUMP_ROOM=44`, `HD_DUMP_SEQ=1`, `HD_EXIT_AFTER=240`,
magenta in the center the consequence. Initial value on HEAD approx595c97: **3,87 percent** (80 images,
max 3,89), identical with the value from the regression measurement.

Three versions, same measurement, only the drawing position the hd-costumes changed:

```
unveraendert                                       3,87 %
Cel-Hotspot (relX/relY) ein zweites Mal addiert    3,40 %
Kameraversatz sdLeft nicht mehr abgezogen          0,78 %
```

The last version remains stand. They is in rooms without camera offset ineffective
(Cross-check: Room 47 unchanged 0,00 percent, room 9 0,02 percent how earlier), because there
`sdLeft = 0` Applies and the computed value the same is.

Recheck with the installed Release-Binary (`release/linux/scummvm`, md5 same the
Fork-Binary), second more independent run: Room 44 **0,78 percent** (80 images, max 0,78),
Room 47 **0,00 percent**. Both lines stand in `reports/magenta/ergebnis.csv`.

Why the the correct spot is: The composite takes over the 8-bit-layer column-wise 1:1
(`hdXStart[sx] = sx * hdW / visW`, The camera offset lies in step 1, so in the
Background copy). The 8-bit-figure stands so that in buffer coordinates, and the hd-path was allowed
`sdLeft` Not a second times subtract. In room 44 (camera 46) sat each hd-costume 46
Game pixels to far left, the 8-Bit-Silhouette remained right of it stand.

The cel-hotspot was on the other hand already contained: `entries[ei].drawX` Is `relX` plus the
Accumulated limb-offset from the akos-head, and `drawY` corresponding. A second include
Improved room 44 only on 3,40 percent, so clearly worse as the camera-correction, and
Shifts the figure additional vertical. Therefore discarded.

What afterwards remaining remains: 0,78 percent in room 44, distributed on several small surfaces. The is
The difference between 8-Bit-Silhouette and hd-texture (alpha-edges, scaling), not more the
Position. For the next stage belongs there the coverage check hin, not the position.

Measurement tool: `harness/versatz_stufen.py` (Stages 2 until 4 one run's, boxes and
Cross-correlation) and `harness/versatz_sichtung.py`. A comparison the stages is only in the same
Run permissible, because the stage dumps each image overwritten are.

## Alpha channel in the costume-flash: Checked, no blind rgb-write operation

Suspicion: The Blit the hd-costumes writes RGB without the Alpha-Byte to check, therefore
Stand on transparent spots colors the texture in the image. The Code says something other.
The Zeichenschleife (`gfx.cpp:2987` until `gfx.cpp:3058`) has three branches on `alpha = pix >> 24`:

```
alpha >= 128    Bildpunkt wird geschrieben, Maske wird gesetzt          (2987)
alpha 1..127    mit dem, was darunter liegt, verrechnet                (2991)
alpha == 0      HD-Hintergrund zurueck, Maske wird gesetzt             (3014)
```

The alpha channel is so evaluated. What on transparent spots nevertheless 8 Bit shows,
Are two rules, the the 8-bit-layer as fill use:

1. `alpha == 0`, If below 8-bit-foreground lies (`foregroundBelow`), then remains the
   8-Bit-point stand (`gfx.cpp:3028` until `3053`). Built in for room 89, where the figure under
   The transparent surface one large HD-Hand lies.
2. Stage 2.6b places afterwards 8-bit-points again everywhere there from, where the hd-mask empty is
   (`gfx.cpp:3145` Until `3240`), and admittedly in real palette colors.

Point 2 is the reason, why the magenta-share the visible 8-bit-surface underestimated:
`HD_TINT_8BIT` Tints only the 8-bit-layer the stage 2 and the hanging remnant from point 1.
The stage 2.6b writes real colors and is from the measurement at all not captures.

### Cross-check with counters in the Blit (`HD_ALPHA_SPY`)

New switch, only counter, no change on the image. Room 44, jump per `HD_JUMP_ROOM`,
80 images (F=44 until F=123), call:

```
cd /opt/data/local/comi-hd-repo/release/linux
HD_JUMP_ROOM=44 HD_FIXED_DELTA=20 HD_EXIT_AFTER=240 HD_DUMP_SEQ=1 HD_TINT_8BIT=1 \
  HD_TRACE_DRAW=1 HD_ALPHA_SPY=1 timeout -k 5 120 ./scummvm --config=scummvm_video.ini --path=game comi
python3 harness/alpha_gegenprobe.py <hd_state.log> <hd_seq>
```

Per image are five costume-entries drawn (akos 253 on ai 17, 251 on ai 4 twice,
2 on ai 1 twice). Total over the run, in composite-pixels (2560x1920):

```
durchsichtige Kostuem-Punkte          86.463.507
  HD-Hintergrund zurueck              83.858.560   97,0 %
  8 Bit bleibt sichtbar                1.952.627    2,26 %
  HD-Kostuem liegt schon darunter         652.320
```

The are per image 24.408 composite-points, in the capture (1280x960) 6.102 points, so
**0,50 percent the image's**. Measured Magenta in the same run: Center 3,87 percent, max 3,92.
So that come from **12,8 percent** the visible Magentas from the transparency-rule; the remaining
87 percent are 8-bit-points, on the no drawn hd-costume at all reaches.

Addition from the log: Stage 2.6b places per image **16.852** 8-bit-points in palette colors
New from (`step2.6b ui-overlay: pixels=16852`). This points appear in the magenta-image not,
Are but visible. Exactly the are the brown spots: Palette brown the 8-bit-layer in
Surfaces, the the hd-texture transparent leaves.

### Measurement after the diagnosis-build

```
Raum 44, magenta_check.py   Bilder 80   Mitte 3,87 %   max 3,89 %
```

Same how earlier (3,87 / 3,89). The counter change the image not, the finding is so not
Through the instrumentation emerged.

### What from it follows

- A missing Alpha-Test is **refutes**: 97 percent the transparent texture points
  Get the hd-background, only 2,26 percent keep 8 Bit.
- Open remains a decision, no repair: The both rules, the 8 Bit as fill
  Take, remove or restrict. Rule 1 is for room 89 necessary, rule 2 fills
  UI and objects without hd-image. Both write real palette colors, therefore falls it as
  Brown on and not as Magenta.
- Possible, measurable restriction from rule 1: The 8-bit-point only stand leave, if he
  To one **other** actor belongs as the, whose costume straight drawn is (data
  For it lie before: Position, width, `_top`, `_bottom` per actor). Effect at most
  0,50 points in room 44, risk: Holes in figures, whose body parts itself in several
  Entries overlap. Without visual check not built in.

### Files

```
Screenshot ohne Marker   projects/comi-hd/reports/vergleich/raum44_hd_aktuell.png
Screenshot markiert      projects/comi-hd/reports/vergleich/raum44_hd_8bit_markiert.png
Protokoll des Laufs      projects/comi-hd/work/raum44_alpha/hd_state_alpha_spy.log
Bildfolge markiert       projects/comi-hd/work/raum44_alpha/tint/ (160 Dateien)
Auswertung               projects/comi-hd/harness/alpha_gegenprobe.py
                         projects/comi-hd/harness/alpha_orte.py
                         projects/comi-hd/harness/alpha_rechteck.py
```

`alpha_rechteck.py` Works only as rough sample: The rectangles the entries are so large, that
They a third the image's cover (43,7 percent the Magentas lies in it, 33,8 percent the
Surface are rectangle). A assignment "inside/outside" is so that not reliable, therefore stands
The statement above on the counters in the Blit, not on the rectangles.

## Re-measurement room 44: Both drawings parts the same reference

Status after c45f93df, measured on the 25.10. Around 12:35 with the shipped
`release/linux/scummvm` (Binary from the 11:49, `gfx.cpp` since 133450b2 unchanged,
HEAD c45f93df brings only docs). The task went from 46 game pixels offset and
3,87 percent Magenta from; the is the status before 133450b2. Here stands, what afterwards applies.

Magenta-share from `harness/magenta_check.py 44`, center the consequence:

```
vor der Kamerakorrektur   3,87 %
Lauf 11:55                0,78 %
dieser Lauf 12:35         0,95 %   (80 Bilder, max 0,95)
```

The difference 0,78 against 0,95 is image grid, not drawing: The image sequence depends on
The number the compositions, the evaluated images lie so not on the same
Spot. Both values lie far under 3,87.

Spatial resolution the Rests (tinted stage run, `harness/magenta_rest_orte.py`):

```
Status before the correction (Binary 11:19)                    3,88 %
  Figur, breiter Saum     (344,100)-(400,311)   24.046 px
  zweite Figur            (534,181)-(591,269)   12.270 px
  Randstreifen rechts     (594,141)-(603,371)    9.132 px
  Fuesse                  (542,312)-(587,331)    1.116 px

Status now (Binary 11:49)                                0,96 %
  Randstreifen rechts     (594,140)-(603,371)    9.172 px
  Fuesse                  (338,292)-(377,311)    2.026 px
```

The figure seam is way. Earlier was he 56 game pixels wide (344 until 400), the
8-Bit-figure stand so visible next to the hd-costume. Now remains on the body nothing
And on the feet 0,16 percentage points (shadow edge, see section to the shadow).

Geometric, in the same run measured (`harness/versatz_stufen.py`, stage images 2x):
8-Bit-figure `(335,100)-(400,311)`, hd-figure `(335,99)-(399,311)`. Box edges so
0 until 0,5 game pixels apart, focus x 367,0 against 367,3 (2x) = 0,15
Game pixels. The focus y deviates 2,9 game pixels from, because the hd-texture a other
Mass distribution has as the 8-Bit-Silhouette; the edges match.

What remaining remains, is not the figure: A 9 game pixels wider, 231 pixel high
Strip on the right image edge (594 until 603). He is before and after the correction same
Large (9.132 against 9.172 px), was so earlier already there and belongs to the edge the
8-Bit-reference in the scrolling room. Open, own task.

Cross-check `HD_NO_ACTORS=1`: So that is missing the 8-bit-figure, and the difference the both
8-Bit-images is the figure mask (17 common images, `harness/versatz_raum44.py`).
Visual image earlier/afterwards: `projects/comi-hd/reports/vergleich/dopplung_raum44.png`
(Above Binary 11:19, below Binary 11:49, same crop, below the whole image).
Measurement runs in `projects/comi-hd/work/raum44_nachmessung/{mit,ohne,tint}`, tools
`harness/versatz_raum44_lauf.py`, `harness/dopplung_raum44_bild.py`,
`harness/magenta_rest_orte.py`.


## Shadow under Guybrush: HD-surface way, 8-bit-remainder remains

Task: The brown, structureless shadow surface under Guybrush should disappear, feet
And figure remain. The surface lies in the hd-costume texture itself (from the 8-bit-reference
With upscaled), not in the background.

### Where the surface comes from

In the 8-bit-reference has the shadow a own, dark, not black color:

```
LFLF_0001_AKOS_0002_aframe_*.png   (Roh-Extraktion work/extract-fix4/costumes)
Schattenfarbe  (83,43,43)          Figur (255,199,175)   Hintergrund (0,0,0)
356 von 688 Frames haben die Farbe, 332 sind kleine Cels ohne Schatten
```

The shadow is a width, flat surface directly under the feet: Width at least
50 percent the figure width, height at most 30 percent the image's, at least 30 points.
Exactly this points, 4x on the hd-size brought, are in the hd-image on Alpha 0 set.
Everything other remains unchanged (pixel equality outside the mask checked, RGB
Untouched). In the HD-Original covers itself the mask 1:1 with covering pixels, whose color there
(153,51,4) is, scatter 7: A flat surface, how described.

Tool: `harness/schatten_entfernen.py` (Only Guybrush, LFLF_0001_AKOS_0002), backup
`hd/costumes_backup`, Intermediate state the failed Alpha-Experiments from the 25.10. 11:24
In `hd/costumes_defekt_20261025` (there was the figure deleted too, 19.072 instead of 158.266
Covering points).

### Measurement room 44 (80 images per run, fixed camera)

```
HD_JUMP_ROOM=44 HD_FIXED_DELTA=20 HD_EXIT_AFTER=240 HD_DUMP_SEQ=1 ./scummvm \
  --config=scummvm_video.ini --path=game comi
```

Window on the foot area (combined image 1280x960: y 584 until 622, x 676 until 794):

```
                                   vorher              nachher
Bilder mit flacher Flaeche >=500 px   65 von 80           0 von 80
Schattenfarbe je Bild (Mittel)        2218 px             7 px
8-Bit-Anteil im Fenster               0,1 %               36,9 %
```

The flat brown surface is so that in all images way, the feet are unchanged
(Visual check and pixel comparison). Image:
`projects/comi-hd/reports/vergleich/schatten_guybrush.png`.

### What open remains: The 8-bit-layer paints the shadow further

After the remove fills the 8-bit-layer the spot: 36,9 percent the window's are again
8-Bit, visible as rough, checked patching (earlier 0,1 percent). Cause measured with
`HD_ALPHA_SPY=1`:

```
ALPHASPY ai=1 akos=2 cel=22 schatten=3 a0=80286 a0bg=69781 a0keep8=9444 a0hd=1061
```

From 15.296 shadow points the texture remain 9.444 stand (`a0keep8`), because in the branch
`alpha == 0` The check `foregroundBelow` the 8-bit-version **the same** figure as
Protection values foreground evaluates (gfx.cpp, alpha==0-branch, rule for room 89). This rule
Is for a other hd-costume intended, not for the own figure.

Two ways, both still not built in:

1. **Rule restrict:** the 8-bit-point only stand leave, if he to one other
   Actor belongs. Risk: Holes in figures, whose hd-texture inside transparent is
   (At akos 438 are the 30 percent the Silhouette).
2. **Mark in the Asset:** Alpha 0 plus RGB 255,0,255 means "deliberate removes, always
   HD-background show", and the alpha==0-branch skips for this points the
   ForegroundBelow-check. Built and again withdrawn: The Linux-Build this
   Surroundings can not left, because libXcursor and libXss are missing (`-lXcursor`, `-lXss`;
   The replacement references lie in `build/x11link`, for the both is missing the library
   On the System). The code-change is missing so that the proof on the running image.

Until there applies: The hd-shadow surface is way, the remainder on this spot is the
8-Bit-share, the also the duplicates cause (own task).

Files:

```
Aufnahmen vorher/nachher     projects/comi-hd/work/raum44_schatten/{vorher,nachher}
8-Bit-Anteil vorher/nachher  projects/comi-hd/work/raum44_schatten/{vorher_tint,nachher_tint}
Zaehler im Blit              projects/comi-hd/work/raum44_schatten/nachher_spy/hd_state.log
Messung                      /opt/data/kanban/workspaces/t_778e21be/endmessung.json
```

Note to the copies: The measurement run reads `release/linux/hd`, the canonical storage is
`hd/costumes` (Symlink on `scummvm/fork/hd`). Both are updated. The copy
`game/hd` And the windows-sentence contained still the old images.

## White seam on the textures: In the PNG present, in the game only over the preheat-path

Task: Check, whether the hd-textures one white rgb-seam on the alpha boundaries tragen, and
It remove. Result in advance: The textures tragen it (7.507 from 25.302 costume frames),
The Engine removes it at the single loads also already, but the path, the the textures at the
Room change preheats, has the cleanup skipped. This gap is closed.

### Finding in the test frame

```
hd/costumes/LFLF_0001_AKOS_0002_aframe_10.png   (316x848, Guybrush)
Alpha-Verteilung   a=0 123.698 | 1-31 5.060 | 32-80 1.415 | 81-254 11.676 | 255 126.119
a=0        RGB-Mittel  10/ 5/ 5   fast weiss (min>=190)  0,0 %
0<a<=80    RGB-Mittel   2/ 1/ 0   fast weiss             0,0 %
Rand (a>0 mit Nachbar a<32) 9.443 px                     0,0 %
haeufigste Farbe der durchsichtigen Punkte  (0,0,0), danach die Schattenfarbe (83,43,43)
```

On exactly this frame gives it so no white seam: The extraction has the background
There on black set (and the shadow fix from the 25.10. Has the shadow color on Alpha 0
Placed). A white seam can from this texture not come.

### Finding over all costume frames

```
harness/saum_scan_schnell.py, 25.302 Dateien in hd/costumes
Frames mit mehr als 50 weissen Saumpixeln     7.507  (29,7 %)
weisse Saumpixel roh                          39.725.828
Spitzenreiter  LFLF_0013_AKOS_0063_aframe_57    171.468
```

Where the seam sits, is the background the file white (254,254,254) and the Ring around the
Figure also white: The Upscaler has against white cut out and the edge mixed in.
Example LFLF_0011_AKOS_0051_aframe_0: 36.998 edge pixels, of it 97,8 % almost white, the
Transparent points are to 100 % white.

### What the Engine already does

`removeWhiteFringe()` (`hd_fringe.h`) deletes almost white points on the edge (all channels >=190,
Neighbor with Alpha <32, ten passes) and runs on two spots: `hd_object_manager.cpp:119`
And `hd_costume_manager.cpp:181`, respectively in `loadPNG()`. Additional closes
`hdFillAlphaHoles()` Holes in the opacity (objects in `loadPNG`, costumes in
`loadCostume`).

### The gap: The parallel Decoder

`hd_batch_decode.h` (Issue #14, preheat at the room change) decoded only PNG after RGBA.
`preloadCostumeRange()` (`hd_costume_manager.cpp:306`) and `preloadRoom()`
(`hd_object_manager.cpp:442`) wrote this raw surfaces directly in the texture cache, and
The drawing path takes cache-hit unchecked (`gfx.cpp:2839`, `loadCostume` delivers at
Hit the pointer on the cache-entry). So that were the preheated frames with white
Seam and with open alpha-holes drawn, while the same frame after one
Single loads clean was.

Fix (both spots, same order how in `loadPNG`):

```cpp
removeWhiteFringe(jobs[i].surface);
hdFillAlphaHoles(jobs[i].surface, 3);
```

### Measurement in the game: Old against new Binary

Per room a combined image on the same spot, `HD_JUMP_ROOM=<raum> HD_DUMP_STEPS=1
HD_DUMP_AT=60`, counted are changed pixel and of it the earlier almost white
(`harness/saum_schritte_vergleich.py`):

```
Raum   Stufe                 geaendert   davon vorher fast weiss
44     Hintergrund                  0              0
44     Objekte                    108              0
44     Kostueme                   552             10
13     alle Stufen                  0              0
30     Vordergrund/Objekte/Kostueme 524           336
```

In room 30 disappears so that a brighter edge on one figure, the from the object layer
Comes; in room 44 are it 552 points, of it only 10 almost white (there before all closed
Alpha-holes). Room 13 shows no difference, because the there drawn frames already
Earlier clean loaded were. The costume frames itself were in all three rooms already
Through `loadPNG` cleaned; the visible difference comes from the preheat-path.

Images:

```
Vorher/Nachher Kopf (Raum 44)  projects/comi-hd/reports/vergleich/weisser_saum_vorher_nachher.png
Vorher/Nachher Figur (Raum 30) projects/comi-hd/reports/vergleich/weisser_saum_raum30_vorher_nachher.png
Screenshot Raum 44             projects/comi-hd/reports/vergleich/raum44_nachher.png
Rohdaten je Frame              projects/comi-hd/reports/weisser-saum/scan_kostueme.csv
Aufnahmen                      projects/comi-hd/work/saum/raum{44,13,30}_{vorher,nachher}
```

### What open remains

1. Room 44 shows on its test frame no white seam. If there one to see was,
   Came he not from this texture. Safe proven is the seam for the 7.507 affected
   Frames and its distance on the figure in room 30.
2. After the Filter remains in one sample from 150 affected frames computationally
   13,3 percent the white edge pixels stand (raw 691.229, afterwards 92.237). The measurement quantity
   Overestimates the remainder, because the delete the edge pixels new neighborhood to white
   Manages (shirt, skin, sails are counted too); in individual cases rises the number thereby
   Over the raw value. Not touched: A color matching on covering neighbors would
   Real white motif parts wrong tint.
3. The load-time effect the additional run at the preheat is not measured.
4. `HD_JUMP_ROOM` Delivers only for the rooms 44, 13 and 30 images; 11, 21, 16, 82, 9 and 51
   Remained empty, there is no measurement possible.

### Build-note

The Linux-Build in this surroundings links only with the SDL2-variant without X11 and with the
SONAME the alsa-library, because the development references for Xcursor, Xss and asound
Are missing. In `scummvm/fork/config.mk` stands therefore in `LIBS`:

```
-L.../build/install/sdl2-native.nox11/lib -Wl,-Bstatic -lSDL2 -Wl,-Bdynamic -l:libasound.so.2 ...
```

## Duplicate at other figures: Four rooms measured, a drawing path

Task was the observation, the fixed camera (133450b2) act only at Guybrush, other
Costumes are still doubled or wrong placed. Measured was therefore per room
And per actor the offset between the 8-Bit-Silhouette and the hd-surface, additional
Which drawing path the actor takes.

### Measurement setup

A run per room with the own binary-copy (`work/engine/scummvm-d67`, capture paths
On `d67*` rewritten, so that parallel running tasks in the same directory the
Images not overwrite, tool `harness/dopplung_binary.py`):

```
HD_JUMP_ROOM=<raum> HD_FIXED_DELTA=20 HD_EXIT_AFTER=120 HD_DUMP_STEPS=1
HD_TRACE_DRAW=1 HD_TINT_8BIT=1
```

The fixed time step makes the image reproducible, the stage dumps deliver in one
Run background (stage 1), colored 8-bit-foreground (stage 2), objects
(Stage 3) and costumes (stage 4). Evaluated with `harness/dopplung_auswertung.py`
(Boxes and coverage per actor), `harness/dopplung_versatz_je_akteur.py` (best offset
per cross-correlation) and `harness/dopplung_spiegel.py` (which anchor to the hd-box
Fits). Visual sheets: `projects/comi-hd/reports/vergleich/dopplung_akteure_raum{9,15,44,86}.png`
(Three fields: 8-Bit tinted, hd-costumes with boxes the entries, overlay).

### Result per entry

Offset in game pixels, best value the cross-correlation the hd-surface against the
8-Bit-Silhouette; in brackets the coverage on this spot (share the
8-Bit-Silhouette, the the hd-surface covers).

```
Raum 9   (F=239, Kamera 0)
  ai= 1  akos 0002  gliedmassen  cel34   dx  0     dy +1     (0,98)
  ai= 1  akos 0002  gliedmassen  cel22   dx +0,5   dy +0,5   (0,99)
  ai= 2  akos 0025  gliedmassen  cel3    dx  0     dy  0     (0,98)
  ai= 2  akos 0025  gliedmassen  cel5    dx  0     dy  0     (0,98)
  ai=12  akos 0026  komplett     cel0    dx  0     dy  0     (0,96)

Raum 44  (F=119, Kamera 0)
  ai= 1  akos 0002  gliedmassen  cel34   dx +0,5   dy +1     (0,96)
  ai= 1  akos 0002  gliedmassen  cel22   dx +0,5   dy  0     (0,93)
  ai= 4  akos 0251  gliedmassen  cel8    dx  0     dy +2     (0,98)
  ai= 4  akos 0251  gliedmassen  cel11   dx +44    dy  0     (0,45) nicht belastbar
  ai=17  akos 0253  komplett     cel15   dx  0     dy  0     (1,00)

Raum 15  (F=119, Kamera 0)
  ai= 1  akos 0002  gliedmassen  cel22   dx +1     dy  0     (1,00) stark verkleinert
  ai= 1  akos 0002  gliedmassen  cel34   dx +1     dy  0     (1,00) stark verkleinert
  ai= 4  akos 0075  komplett     cel10   dx  0     dy  0     (1,00)
  ai=17  akos 0083  komplett     cel15   dx  0     dy  0     (0,99)

Raum 86  (F=119, Kamera 0)
  ai= 1  akos 0399  gliedmassen  cel13   dx +1     dy  0     (0,38) nicht belastbar
  ai= 1  akos 0399  gliedmassen  cel31   dx +0,5   dy  0     (0,98)
  ai= 3  akos 0424  komplett     cel18   dx  0     dy  0     (0,95)
  ai= 4  akos 0426  komplett     cel0    dx  0     dy  0     (1,00)
  ai= 5  akos 0012  komplett     cel2    dx  0     dy  0     (0,87)
  ai=19  akos 0437  Rueckfall cel0       kein Gegenstueck im 8-Bit-Bild, siehe Befund a
  ai=20  akos 0438  komplett     cel0    dx  0     dy  0     (0,90)
```

20 valid entries: 18 lie at 0 until 1 game pixels in x and y, one at 2 pixels,
One is not reliable (be window contains the Silhouette the neighbors, therefore the
Outlier dx +44 at only 0,45 coverage). The same span applies for the both not
Reliable entries in x. A room- or figure-dependent difference is not
Present: Guybrush (0002) ratio itself how 0025, 0026, 0251, 0075, 0399, 0424, 0426,
0437, 0438 and 0012, and the strong downscaling in room 15 (Blit 13x33 hd-points from
232x376, around 5 percent) changes only 1 game pixels.

A mirrored entry came in this images not before: At all entries lies the
Left edge the hd-surface exact on the anchor for unmirrored (deviation 0,
`harness/dopplung_spiegel.py`). The mirror branch is with this measurement so neither proven
Still refutes.

### Which drawing path take the other figures

All actors run through the same loop in `renderHDComposite` (step 2.6,
`gfx.cpp:2660` Until `gfx.cpp:3095`). It gives no second drawing path for individual
Costumes or rooms, but two underlying cases, the per actor and image from the
AKOS-data decided are:

- **Complete:** all limbs show on the same cel (`sameCel`, `gfx.cpp:2733`).
  Then exactly a entry on the position `pos.x + relX` (`gfx.cpp:2744` until `2755`).
- **Limbs:** different cels, per limb a entry on the accumulated
  Position from the akos-head (`gfx.cpp:2756` until `2776`).
- **Fallback on cel 0** (`gfx.cpp:2778` until `2794`): No limb found, the
  Costume exists but. Then is cel 0 on `_hdRelX` drawn.

The drawing position is in both underlying cases the same calculation (`gfx.cpp:2932`):
`hdCX = (pos.x + drawX * sclX / 255) * hdW / visW`, Mirrored figures additional around
The blit width after left offset (`gfx.cpp:2947`). HD-objects (step 2.5) are on
This spots not in the game: In all four rooms is the difference stage 3 against
Stage 2 null. Figures, the as room object drawn are, gives it there so not.

### Two findings, the how a duplicate look, but no position are

**a) the fallback on cel 0 draws a costume, the the 8-bit-layer not draws.**
Room 86, `ai=19`, `akos 0437`: The hd-image is with 72x60 hd-points (18x15 game pixels)
At game pixels (552,240) drawn; the 8-Bit-Silhouette has there 48 points, the
HD-surface 614. A fragment without counterpart in the 8-bit-image. Cause is the
Fallback above, if a visible actor with costume in this image from AKOS at all not
Drawn was.

**b) transparent overlay costumes enlarge the measured hd-surface.**
`akos 0253` (Room 44) and `akos 0083` (room 15) are per 896x1388 hd-points large, so
224x347 game pixels, and in the process to 1 percent covering and to 7 until 10 percent
Semi-transparent (`harness/kostuem_png_info.py`). In the image change they over the whole
Surface pixel, therefore counts the difference stage 4 against stage 3 there 17.000 points,
While the 8-Bit-Silhouette only 3.000 until 7.800 has. The is no second figure,
But a hardly visible surface, the the diff-threshold value takes along.

### A code-finding, the outside this rooms acts

The 8-bit-layer draws a costume after buffer coordinates:
`bcr->_actorX = _pos.x - _vm->_virtscr[kMainVirtScreen].xstart` (`actor.cpp:2664`,
Second spot `actor.cpp:2671`). The composite reads the buffer column 1:1
(`hdXStart[sx] = sx * hdW / visW`; The camera offset lies in step 1, so in the
Background copy). So that the hd-surface congruent lies, must they the same
Window start subtract. The hd-path does the since 133450b2 not more (`gfx.cpp:2932`,
Comment `gfx.cpp:2922` until `2931`).

Both is only same, as long as `vs->xstart == 0` is. Exactly this Fall lag in room 44
Before: There stand `hdWindowLeft()` (from the camera) on 46, while the buffer with
`xstart = 0` Ran; the subtract this value set the figure 46 game pixels after left,
The omit is there correct. In images with running window (`xstart != 0`) is missing
The subtraction on the other hand, and the figure sits around `xstart` game pixels to far right. The
Correct size is therefore not `hdWindowLeft()`, but `vs->xstart`, so exactly
The, what the 8-bit-layer itself uses.

Proven is this Fall here not. A jump run lands with `xstart = 0`; the
Forced camera pan (`HD_SCROLL_TEST`) yields one state, in the the window start
The composition and the the 8-bit-buffer's diverge (room 15, F=159:
`xstart = 368`, Afterwards apply 43 percent the image's as 8-bit-foreground, the
Foreground check recognizes so the half image wrong) - this state is artificial
And works not as evidence. The fifo-way (`walk`, `JEV_CMD_FIFO`) has the Ego not in
Movement set (0 from 4 commands executed, `r15w`). A measurement with real
Scrollen remains open and belongs to the task "positioning room- and
Figure-independent".

### Limits this measurement

- **Room 3 is so not measurable.** the jump lands again in room 87 (Intro), in the
  Log stands `room=0x480` and `xstart=65276`, and the 8-bit-layer has null
  Foreground points. Room 3 is the start screen, no normal room.
- **Mirrored figures** come in the four captures not before (see above).
- **Moving figures** are not measured; the stage dumps write only the last image
  One run's.
- The coverage number is at entries, whose window the neighbors includes, to low
  (0,38 and 0,45 above) and works there not as error size; the offset is in this
  Cases also not reliable and as such marked.

### What from it follows

No Fix on the drawing position for this four rooms: It gives there nothing to
Improve, the offset lies already at 0 until 2 game pixels, and the map requires one
Commit only at proven improvement. The open camera term is above named and belongs
In the positioning task, not in this. The fallback on cel 0 (finding a) is a
Candidate for a own change: The fallback only draw, if the actor in
This image really from AKOS drawn was. Without visual check not built in, because
The fallback for other cases intended is.

### Files

```
Messlaeufe            projects/comi-hd/work/dopplung/r{9,15,44,86}/
                      projects/comi-hd/work/dopplung/r15s (Kamerafahrt), r15w (FIFO-Walk)
Binary-Kopie          projects/comi-hd/work/engine/scummvm-d67
Sichtblaetter         projects/comi-hd/reports/vergleich/dopplung_akteure_raum{9,15,44,86}.png
Werkzeuge             projects/comi-hd/harness/dopplung_lauf.sh
                      projects/comi-hd/harness/dopplung_lauf_walk.sh
                      projects/comi-hd/harness/dopplung_auswertung.py
                      projects/comi-hd/harness/dopplung_versatz_je_akteur.py
                      projects/comi-hd/harness/dopplung_spiegel.py
                      projects/comi-hd/harness/dopplung_karte.py
                      projects/comi-hd/harness/dopplung_sichtblatt.py
                      projects/comi-hd/harness/dopplung_binary.py
                      projects/comi-hd/harness/kostuem_png_info.py
```

### Addendum: The fallback on cel 0 is on the actor proven, and `cel <= 0` filters one valid cel

A second run in room 86 with `HD_SPY=1` (folder `work/dopplung/r86spy`, log
`work/dumps/d67_actor_prob.log`, Evaluation `harness/dopplung_akteurprobe.py`) writes per
Image a line per actor. For `ai=19` stands in all 120 images:

```
AKTEUR ai=19 akos=437 sichtbar=1 schatten=3 limbs=0 cel0=0 cel1=0
```

The actor is so visible and has a costume, AKOS draws it but never (no
Limb), and the hd-path falls therefore on cel 0 back. The 8-bit-layer draws on
This spot nothing (finding a above), the hd-image already. So that is the cause proven and
Not only from the Code derived.

At the inspect falls a second spot on: The limbs-branch skips cels with
`if (cel <= 0) continue;` (`gfx.cpp:2760`). The cel-index 0 is but valid, the fallback
Draws it itself. Actors, whose limbs all on cel 0 show, run therefore
Not through the limbs-branch, but through the fallback, and are with exactly
One image drawn. In room 86 concerns the `ai=4` (`limbs=1 cel0=0`) and `ai=20`
(`limbs=1 cel0=0`), In room 9 `ai=12`. At all three lies the hd-box nevertheless
Congruent (dx 0, dy 0), the fallback draws so on the correct spot; the
Difference lies only in the number the entries, not in the position.

What from it follows, unchanged: The fallback only draw, if the actor in this image
Really from AKOS drawn was (then remains the fragment from room 86 way), and the
Cel-index 0 in the limbs-branch allow (`cel < 0` instead of `cel <= 0`). Both is a
Code-change without measurement on the image and therefore here not built in; they belongs in a
Own task with visual check.

## Cross-check (comi-check, 25.10.): Criterion 2 not proven

Check the evidence above against the three criteria the map `t_ff786911`. Result
In advance: The code-change is plausible and on the object path proven, the visual check on
Figures is missing. The map goes back on comi-build.

### Criterion 1, white edge pixels per checked frame

Raw data recounted (`reports/weisser-saum/scan_kostueme.csv`): 25.302 frames, of it
7.507 with more as 50 white seam pixels, total raw 39.725.828. Covers itself with the report.

Sample the 150 affected frames (seed 7) independent recomputed, result per frame
In `reports/weisser-saum/pruef_frames_150.csv`:

```
Saumpixel roh 691.229  -> nach Filter 92.237     13,3 %
Frames ohne Rest                                  3 von 150
Frames mit Rest > 500                            29
Frames, in denen die Zahl nicht sinkt            77
```

The metric the report counts each almost white point in the radius from three pixels around
Transparency. Therefore sinks they in 77 from 150 frames at all not: The delete places the
Next series free. A second, narrower metric was measured too, namely almost white
Point with direct neighbors alpha == 0, so the in the image actually on the edge
Visible series:

```
Saumkante roh 297.180  -> nach Filter 12.244     4,1 %
Frames mit Saumkante 0 nachher                   67 von 150
Frames mit Rest > 20                             35
```

So that is the effect the Filters on the edge proven: 95,9 percent the visible white
Edge pixels disappear. The map requires the number per frame, and in this Form lies they
In the report not before. Re-measured applies "clearly reduces or null" not for each
Frame: 83 from 150 frames keep a seam edge, 35 of it more as 20 points.

### Criterion 2, visual check on three figures in two rooms

Not fulfilled. Evaluation the stage dumps the three rooms with captures
(`harness/saum_schritte_vergleich.py`, Here repeated):

```
Raum   Stufe      geaendert   davon vorher fast weiss
44     Kostueme        552              10
30     Vordergrund     524             336
13     alle Stufen       0               0
```

The 336 almost white points in room 30 lie in three spots in the upper image area
(x 330 until 353, y 0 until 39; x 690 until 713, y 0 until 19; x 440 until 455, y 2 until 17). In the image
Are the the candles on the hanging wooden chandelier, so a room object. The both
Figures the room's, Guybrush above left and the green figure in the center, change itself
Not. The sentence in the report, there disappear a brighter edge "on one figure, the from the
Object layer comes", is so that wrong: It is a object, no figure.

In room 44 change itself 552 points, of it 10 almost white. The report says itself, that the
Test frame there no white seam carries. Room 13 shows over all stages null
Difference.

Result: No single figure with proven white edge earlier and cleaner edge afterwards.
Requires are three figures in two rooms on hairs, hands and clothing edges.

### Criterion 3, earlier-afterwards-crop as PNG

The files are present:

```
reports/vergleich/weisser_saum_vorher_nachher.png       Raum 44, Kopf
reports/vergleich/weisser_saum_raum30_vorher_nachher.png Raum 30, Objekt
reports/vergleich/weisser_saum_raum13_vorher_nachher.png Raum 13
```

Only the image from room 30 shows one difference, and there on one object. The both
Other sheets show the same image content without visible change, work so not
As proof. None the three sheets names frame or camera position, the shown
Difference leaves itself so that no measurement run assign. For room 44 lies only a
Measured frame before, and the distinguishes itself in 10 almost white points.

### What for the release is missing

1. Number the white edge pixels per frame earlier and afterwards as table, not only as total
   Over 150 frames. The file `reports/weisser-saum/pruef_frames_150.csv` is a start,
   They covers but only the texture, not the drawn image.
2. Three figures in two rooms, per a crop on hairs, hands and clothing edges,
   Earlier with visible white edge and afterwards without. The figures in room 30 and 44
   Extend for it, it is missing the capture on one spot, on the the hd-texture the figure
   At all over one preheat hit draws.
3. The rooms with the largest seam are missing in the measurement: `LFLF_0013_AKOS_0063` (158.972
   Raw seam points), `LFLF_0011_AKOS_0051` (36.998), `LFLF_0035_AKOS_0192`. For room 11
   Gives it at all no capture, in room 13 landed a other costume in the image.
4. The sentence to the figure from the object layer in room 30 is to correct, the changed
   Points sit on the candle chandelier.

Own captures the cross-check:

```
reports/vergleich/saum30_vollbild_markiert.png   Raum 30, Saumstellen rot markiert
reports/vergleich/saum30_oben.png                Raum 30, Ausschnitt 4x vorher/nachher
reports/vergleich/saum44_vollbild_markiert.png   Raum 44, Saumstellen rot markiert
reports/vergleich/saum44_alle_figuren.png        Raum 44, Figur 4x vorher/nachher
```

## Object-path room 44: No hd-object present, camera offset at the draw correct

Task was to check, whether the object path the same error carries how the costumes, so the
Camera offset subtracts, although the composite column-exact copies. Result in advance: In room 44
Draws the object step at all nothing, because it for the three room objects no hd-texture gives.
The deduction in the object path is measured correct. Found was a other error the same
Class: The visibility check for objects reads room columns, where buffer columns necessary
Are, and discards thereby in scrolling rooms hd-objects.

### What room 44 on objects has

```
ROOM OBJ, Raum 44 (hd_state.log)
obj 848  pos=(0,0)      sz=248x503
obj 849  pos=(600,168)  sz=352x304
obj 850  pos=(512,168)  sz=88x144
```

No hd-texture for this three: `hd/object_map.json` Has 560 entries, no names room 44,
And `hd/objects` contains no file with prefix `0044`. Consequence in the object step:

```
step2.5 objects: loaded=0 skipped=0 culled=1     (das eine ist das Inventarobjekt)
Stufe 3 gegen Stufe 2: 0 von 307.200 Punkten verschieden, maximale Differenz 0
```

The object step writes in room 44 no single pixel, a wrong position from this path
Can there so not arise. Magenta-share room 44 (HD_TINT_8BIT, fixed camera, three
Measurement points in the run): 0,95 / 0,95 / 0,95 percent.

### Camera window measured: Composite begins at room column 46, the 8-bit-buffer at 0

Probe `HD_OFFSET_PROBE` in `renderHDComposite` (environment variable, after the measurement again
Removes): For each fifth point is the palette color the 8-bit-buffer's with the
HD-background on the same column and on column plus camera offset compared. Room 44,
sdLeft=46, xstart=46, _screenStartStrip=5, 11.844 samples per image:

```
F=59   ohne Kameraversatz 10.061 Treffer   mit Kameraversatz 3.795
F=99   ohne 10.062                         mit 3.797
F=139  ohne 10.074                         mit 3.798
F=199  ohne 10.060                         mit 3.796
```

85 against 32 percent: The 8-bit-column sx shows the same room content how the hd-column sx,
Not how sx+46.

Template comparison (six crops from `hd/backgrounds/0044_armsdlr.png`, grayscale-ncc):
Each reference lies in the 8-bit-image on its own room column (40->40, 150->150, 300->300,
420->420, 520->520, 600->600, NCC 0,81 until 0,99), in the composite on the other hand 46 columns deeper
(150->104, 300->254, 420->374, 520->474, 600->554, NCC 0,99 until 1,00). So that is both
Measured: Composite column c shows room column c+46, buffer column c shows room column c. The
Window in the hd-background is correct, and the 8-bit-layer is in step 2 around a
Camera width to far right pasted in: Horizontal is `vs->getBasePtr(0, ...)` read,
Vertical on the other hand correct `sy + sdTop`.

### The deduction in the object path is correct

Objects are with `xPos = od.x_pos - sdLeft` drawn (gfx.cpp, object step), figures
Since 133450b2 with `actorPos.x` without deduction. With the measured window (composite begins at
Room column 46) sits a hd-object on composite column x-46 on room column x, so there, where the
HD-background the same content shows. Cross-check in room 61 (hotel bar, camera per
HD_SCROLL_TEST on 56): The both drawn hd-objects `hotelbar-hand` (obj 1005,
pos 424,240) and `hotelbar-glass` (obj 1006, pos 380,248) result opposite the
HD-background null changed points (stage 2 against stage 3: 0 from 307.200, maximum
Difference 0). They lie pixel-exact on its own representation in the background.
Deduction removes (`xPos = od.x_pos`, test build): The same scene draws 0 objects
(`loaded=0 culled=14`). The is no evidence for a better position, but a failure.

### Found error: Visibility check reads room columns instead of buffer columns

Addendum 25.10.2026: This section is refutes, see "object path room 61: The columns
Are correct, the CULL discards the object" on the end this file. Buffer column is
Room column, both checks read already the correct column; the proposed two
Lines would they a camera width next to it spots.

The both checks before the draw (box comparison and texture comparison in the object step)
Calculated `od.x_pos + xx` and read so that 8-bit-points a camera width next to the object.
The draw itself and the missing-mask (line 1734) compute correct in buffer columns.
Measured in room 61, same objects, only the camera differently:

```
Kamera 0  (sdLeft=0)   step2.5 objects: loaded=2 skipped=1 culled=11
Kamera 56 (sdLeft=56)  step2.5 objects: loaded=0 skipped=1 culled=8
Kamera 56, Spalte auf od.x_pos - sdLeft korrigiert: loaded=2 skipped=1 culled=8
```

The failure depends alone on the camera position. Visible changes the correction in room 61
Nothing (the both objects are in the hd-background contained, 0 changed points), in room 44
Also nothing (no hd-objects). Therefore not committed; the source tree contained while
The measurement besides unfinished foreign changes. The intervention, two lines:

```cpp
const int sx  = od.x_pos - sdLeft + xx;    // Kastenabgleich, vorher od.x_pos + xx
const int sx8 = od.x_pos - sdLeft + xx;    // Texturabgleich, vorher od.x_pos + xx
```

### What open remains, with measurement path

1. Step 2 should the 8-bit-layer horizontal from buffer column `sdLeft` read, analog to
   `sy + sdTop` Vertical. The is after the above numbers the cause for contents, the around
   A camera width next to the hd-background stand: Figures without hd-costume, shadow,
   8-Bit-remainders from objects, in room 44 straight also the cannons and boat parts on the
   Edges. Own task, because the change all layers simultaneous shifts and a
   Own measurement series needs (window 46 in room 44, 56 in room 61 with camera).
2. The three room objects in room 44 have no hd-texture; as long as the so is, come they
   Alone from the hd-background. Who they as own layer will, must they extract.
3. The sentence in 133450b2, the camera offset be in the composite already done and may not
   Subtracted are, applies for the background, not for the 8-bit-layer; the measurement above
   Separates the both layers.

### Files

```
Aufnahmen Raum 44 (vor jeder Aenderung)  /opt/data/kanban/workspaces/t_24d94474/raum44_vorher
Aufnahmen Raum 61 mit Kamera 56          /opt/data/kanban/workspaces/t_24d94474/A_61_alt
dito mit korrigierter Spalte             /opt/data/kanban/workspaces/t_24d94474/B_61_neu
dito ohne Kameraversatz beim Zeichnen    /opt/data/kanban/workspaces/t_24d94474/C_61_ohne_abzug
Bild Objektpositionen                    projects/comi-hd/reports/vergleich/raum44_objektpositionen.png
Ausschnitt 1:1 um Objekt 849             projects/comi-hd/reports/vergleich/raum44_objektpositionen_ausschnitt.png
Messskripte                              projects/comi-hd/harness/objektpfad/
```

Note to the Stand: The measurements ran with `release/linux/scummvm` (13:20, Status HEAD) and
With test builds around 14:07 and 14:18. The source tree was from 14:23 from one other task
Changed, the binary state in `scummvm/fork` is therefore not more HEAD.

Image caption to `raum44_objektpositionen.png` (capture 1280x960, so 2x game pixels):
Green is the box, on the the hd-object step draw would (room column minus
Camera offset), red the same box around the camera offset offset, so the position, the the
8-Bit-layer in the composite takes. In room 44 remains the green box empty, because it no
HD-texture gives; the red position shows the measured offset from 46 game pixels.

Probe to the re-measure (in `renderHDComposite` behind the calculation from `sdLeft`/`sdTop`,
After the measurement again remove):

```cpp
if (getenv("HD_OFFSET_PROBE") && _hdBackgroundSurface.getPixels()) {
    static int probeN = 0;
    if (++probeN % 20 == 0) {
        int tr[2] = {0, 0}, proben = 0;
        for (int sy = 4; sy < visH - 8; sy += 5) {
            const byte *prow = (const byte *)vs->getBasePtr(0, sy + sdTop);
            for (int sx = 4; sx < visW - 8; sx += 5) {
                const uint8 idx = prow[sx];
                const int pr = _currentPalette[idx * 3];
                const int pg = _currentPalette[idx * 3 + 1];
                const int pb = _currentPalette[idx * 3 + 2];
                for (int hyp = 0; hyp < 2; hyp++) {
                    const int roomX = sx + (hyp ? sdLeft : 0);
                    const int hx = roomX * scale + scale / 2;
                    const int hy = (sy + sdTop) * scale + scale / 2;
                    if (hx < 0 || hy < 0 || hx + 1 >= (int)_hdBackgroundSurface.w ||
                        hy + 1 >= (int)_hdBackgroundSurface.h)
                        continue;
                    const byte *p = (const byte *)_hdBackgroundSurface.getBasePtr(hx, hy);
                    if (MAX(ABS((int)p[0] - pr), MAX(ABS((int)p[1] - pg), ABS((int)p[2] - pb))) <= 48)
                        tr[hyp]++;
                }
                proben++;
            }
        }
        hdPrintf("OFFSETPROBE frame=%d sdLeft=%d xstart=%d proben=%d ohne=%d mit=%d",
                 _hdFrameCount, sdLeft, (int)vs->xstart, proben, tr[0], tr[1]);
    }
}
```

## Shadow surface on all costumes: 814 frames in 64 set

Task: The rule from the Guybrush-Fall (shadow surface in the alpha mask on 0) on all
Costume PNGs under `hd/costumes/` apply, not only on `LFLF_0001_AKOS_0002`.

### Procedure and backup

```
hd/costumes/                 25.302 PNG in 445 Saetzen  (Status before the run)
hd/costumes_backup2/         Sicherung, 25.302 Dateien, Groesse und mtime je Datei
                             geprueft, Stichprobe md5-gleich
Werkzeug                     projects/comi-hd/harness/schatten_alle_kostueme.py
Aufnahme/Stichprobe          projects/comi-hd/harness/schatten_stichprobe.py
Nachpruefung                 projects/comi-hd/harness/schatten_nachpruefung.py
Trefferliste                 kanban t_9f018d32 / treffer_scan_alle.csv
```

The Engine loads from `release/linux/hd/costumes` (own copy, 4,4 GB, not linked).
There was the same rule getrennt applied, so that the rgb-states the copy untouched
Remain; the alpha values match afterwards in both directories match (checked).

### Which rule, and why not the 8-bit-rule

The rule from the Guybrush-Fall leads the shadow color per frame from the 8-bit-reference from
(Most frequent dark color in the lower volume). Over all frames with reference measured (13.831
Frames, of it 9.302 with candidate color) is the not load-bearing:

```
Frames, die dadurch ueber 20 % ihrer Figur verlieren   1.064  (11,4 %)
Verteilung: 0-1 % 984, 1-5 % 3.693, 5-20 % 3.561, 20-50 % 975, ueber 50 % 89
Beispiel LFLF_0051_AKOS_0258_aframe_50: die abgeleitete Farbe (155,50,2) sitzt in
  28.986 Pixeln ueber das ganze Cel verteilt (y 3 bis 919) - das Kostuem ist braun,
  kein Schatten.
```

Therefore works the Rollout HD-only, without reference, and with color plus Form:

```
1. unteres Band y >= 0,80 h, nur deckende Pixel (Alpha > 200)
2. haeufigste quantisierte Farbe dort (4-Bit-Stufen), Mittelwert ihrer Pixel
3. Kandidatenflaeche: deckende Pixel mit Farbabstand <= 40 (Summe RGB), begrenzt auf y >= 0,65 h
4. uebernommen nur wenn die Flaeche den letzten Bildrand beruehrt, Hoehe <= 0,30 h,
   Breite >= 0,40 w, Fuellung der Bounding-Box >= 0,50
5. Farbfamilie der Schattenflaeche: R 140..205, G 38..62, B 0..12
   (gemessen: alle 814 uebernommenen Flaechen liegen in R 151..198, G 41..58, B 0..8)
```

Point 4 separates flat floor surfaces from figure parts, point 5 separates they from costume colors.
Without point 5 remain 63 hit stand, the no shadow are, below
`LFLF_0025_AKOS_0150_aframe_8` With (69,126,40) and 60 percent the figure (green),
`LFLF_0053_AKOS_0269_aframe_36` With (215,92,0) (orange) and
`LFLF_0055_AKOS_0284_aframe_211` With (255,227,99) (light yellow). With point 5 loses no
Single frame more as 28,6 percent its figure.

### Numbers

```
Frames geprueft                       25.302
Treffer der Formregel                     877
davon in der Schattenfarbe und geaendert  814  in 64 Saetzen, 34 Raeumen
davon ausserhalb der Farbfamilie           63  nicht angetastet
entfernte Pixel                    11.980.977  (Median 15.233 je Frame, max 134.663)
Anteil der Figur, der entfernt wurde  Median 0,101, p90 0,136, max 0,286
Raeume mit den meisten Treffern      13 (96), 28 (76), 64 (67), 26 (56), 57 (54)
```

Recheck over all 814 changed files (pixel comparison against `hd/costumes_backup2/`):

```
RGB veraendert                             0 Dateien
Alpha ungleich 0 an geaenderten Punkten     0 Dateien
Alphawerte weichen von release/linux ab     0 Dateien
zweiter Lauf der Regel auf der Datei        0 neue Treffer (idempotent)
unterste deckende Zeile ueber der Fusszeile 0 Frames (Fuesse in allen 814 erhalten)
```

Side finding: `LFLF_0001_AKOS_0002_aframe_348` (Guybrush, room 1) carried the shadow surface
Still (color 165/53/2), the earlier run had it not captures; he is now with
Treated.

### Sample: 20 frames from 16 set

`projects/comi-hd/reports/stichprobe_schatten/stichprobe.txt` (Numbers per frame) and
`stichprobe20.png` (Collection image earlier|afterwards, removed surface green bordered), individual images
`*_vorher_nachher.png`. Opacity earlier/afterwards to the example:

```
LFLF_0013_AKOS_0064_aframe_71   174.977 -> 165.496   entfernt   9.481   5,4 %  Fuesse ja
LFLF_0026_AKOS_0155_aframe_24   179.380 -> 161.423   entfernt  17.957  10,0 %  Fuesse ja
LFLF_0035_AKOS_0192_aframe_17   170.580 -> 166.211   entfernt   4.369   2,6 %  Fuesse ja
LFLF_0016_AKOS_0087_aframe_187   83.688 ->  73.009   entfernt  10.679  12,8 %  Fuesse ja
```

### Captures from three rooms

```
projects/comi-hd/reports/vergleich/schatten_raum13_nachher.png   (96 Treffer im Raum)
projects/comi-hd/reports/vergleich/schatten_raum30_nachher.png   (4 Treffer)
projects/comi-hd/reports/vergleich/schatten_raum44_nachher.png   (1 Treffer)
Rohbilder      projects/comi-hd/work/schatten_aufnahme/raum{13,30,44}/h*.ppm
Befehl         harness/schatten_aufnahme.sh 13 30 44
```

### What open remains

1. A A/B in the running game (untreated against treated textures, pixel comparison the
   Image sequences) is not succeeded: Two runs the same room's show 13 against 13 images with
   Distinguished over the whole image, so not the same animation state. The change
   Is therefore per file measured (Alpha, feet, idempotency), the captures above show the
   Run with treated textures, not the comparison.
2. The rule finds only shadow in the measured color family. A differently colored
   Shadow (darker in dark rooms) is not touched; the is the safe direction
   (Rather stand leave as figure remove), but it is a gap.
3. 45,3 percent the frames (11.471) have no 8-bit-reference in
   `projects/comi-hd/work/extract-fix4/costumes`. They are only over the hd-rule covered;
   A cross-check against the reference is there not possible.
4. The 8-bit-remainder under Guybrush (section "what open remains: The 8-bit-layer paints the
   Shadow further") remains exist. The hd-texture is now in all 64 set free from
   The surface, drawn is on this spots still the 8-bit-version, as long as the
   Rule in the `alpha == 0`-branch not limited is.


## Cross-check cannons room 44: 46 points horizontal, 0 vertical (comi-check, 25.10.)

Task was, after the Fix in the object-path to check, whether the 8-bit-cannon on the hd-cannon
Sits (target 0 until 1 game point, so 0 until 0,5 composite points) and whether no new duplicate
Emerged is. Result in advance: The object-path is in room 44 not the spot, on the
Something to fetch or to spoil is, because he there nothing draws. The cannon sits
46 game points next to it, and admittedly horizontal the camera width, vertical exactly. The cause
Is step 2 (open task `t_f072e2ac`), not the object-path.

### Measurement setup

A run, a image state, so that itself stages and 8-bit-buffer not pull apart:

```
Binary     projects/comi-hd/work/engine/scummvm-d67 (13:45, Objekt-Pfad unveraendert)
Raum 44, Kamera 46:  hdgeom scale=4 camX=184 camY=0 room=952x480 comp=2560x1920 xstart=46
Schalter   HD_JUMP_ROOM=44 HD_DUMP_STEPS=1 HD_DUMP_SEQ=1 HD_TRACE_DRAW=1 HD_EXIT_AFTER=160
Aufnahme   kanban/workspaces/t_cf9ce439/vorher_ohne_tint (Stufen 1 bis 4, 54 r/h-Paare)
           kanban/workspaces/t_cf9ce439/vorher (dito mit HD_TINT_8BIT=1, fuer die Ortskarte)
```

Without `HD_TINT_8BIT`, because the tinting the palette color in the composite changed and
So that each exact color comparison unusable makes. The first run with tinting yielded
Therefore 0 percent color equality on all spots; the second shows 100 percent.

### Numbers

```
Objektschritt (Stufe 2 gegen 3)              0 Punkte von 307.200
HD-Texturen fuer die drei Raumobjekte        hd/objects: 982 Dateien, keine mit 0044
                                             object_map.json: kein Eintrag 0044
8-Bit-Ebene eingeklebt (Stufe 2 gegen 1)     31.655 Punkte = 10,3 %
eingeklebte Punkte mit Farbe des Puffers
  an derselben Spalte gelesen                100,0 %  (11.181 geprueft)
  46 Spalten weiter links gelesen            12,3 %
Puffer gegen Raumbild, Vorlagensuche
  Krug/Theke (Raumspalte 452)                +0 Spalten, NCC 0,982   (bei -46: 0,092)
  Boot hinten (96)                           +0 Spalten, NCC 0,985   (bei -46: 0,300)
  Theke mitte (250)                          +0 Spalten, NCC 0,988   (bei -46: 0,005)
Ueberklebt je Kasten, richtige Stelle / eine Kamerabreite rechts
  Kanonen-/Krugkasten (Raum 512..600)         9,6 % / 33,7 %
  Person rechts (Raum 600..640)              20,5 % / 91,4 %
  Figur (Raum 340..400)                       9,4 % / 42,2 %
  Kanonenrad rechter Rand (Raum 592..640,
    Zeilen 352..448)                          0,0 % / 87,9 %
Kostuemschritt (Stufe 4 gegen 3)             16.715 Punkte, dichteste Spalten 340..399
```

The three lines with 100 percent and with 0 columns are the core: The composite point gets
The color the buffer point the same column (so is read, where written is), and
The buffer leads room columns. So that lands the 8-bit-content on composite column same
Room column, while the hd-background on this spot room column plus camera shows.
The offset is the camera width: 46 points horizontal, 0 vertical, because vertical
`sy + sdTop` Read is and `sdTop` in room 44 null is.

### Visual check

`reports/vergleich/raum44_kanone_vorher.png`: Above the composite with green box on the
HD-cannon (466..554) and red box a camera width right (512..600), right next to it
The same crop without 8-bit-layer. In the composite lie two versions the same spot
On top of each other, in the pure hd-image is each once there. `reports/comparison/
Room44_cannon_edge_earlier.png` shows the same comparison on the cannon wheel on the right edge:
Left the wheel once, right the wheel plus a offset, clipped copy, in addition the
Stone block and the plant double. The is the duplicate, the the map means, and they
Comes from step 2. `reports/vergleich/raum44_figur_vorher.png` Shows the figure area
(Columns 300..440): The 8-bit-figure appears only in the image with 8-bit-layer, and admittedly once
And not as doppelganger, because the hd-costume on the same spot drawn is (see
Point 3 below).

### Correction one earlier measurement

The earlier finding in this matter (dx = -1 composite point, "in itself consistent") was wrong.
Then was the r-frame against the composite with one search radius from plus/minus 10 points
Compared; the actual offset is 92 composite points, so far outside. What as
Offset from 1 point measured was, was the noise the color differences. With further search
And exact color comparison is the image eindeutig.

### What from it for the next step follows

1. The object-path needs in room 44 no change; he draws there null points, and
   Where he draws (room 61), sits he after the measurement from `t_24d94474` pixel-exact.
2. Step 2 is the spot (`t_f072e2ac`). After the rebuild must this measurement the offset 0
   Show, and admittedly on both axes.
3. Addition, the at the rebuild checked too are must: Figure (8-bit-layer) and hd-costume
   Lie today both on the same composite columns 340..399, so both 46 points right
   The background content. They fall only therefore together, because both the camera offset
   Not subtract. Is the 8-bit-layer future 46 points further left pasted in, stands
   The hd-costume 46 points right of it, as long as the costume path the deduction not again
   zieht. This interaction is the reason, why the costume path in the same measurement series
   Run along must.

### Files

```
Sichtbilder   projects/comi-hd/reports/vergleich/raum44_kanone_vorher.png
              projects/comi-hd/reports/vergleich/raum44_kanone_rand_vorher.png
              projects/comi-hd/reports/vergleich/raum44_figur_vorher.png
Messskripte   projects/comi-hd/harness/objektpfad/gegenprobe44.py      (Zahlen + Sichtbild)
              projects/comi-hd/harness/objektpfad/kanone_zahlen.py     (Kanonenkasten)
              projects/comi-hd/harness/objektpfad/paste_herkunft.py    (Farbgleichheit)
              projects/comi-hd/harness/objektpfad/puffer_raumspalte_weit.py
              projects/comi-hd/harness/objektpfad/figur_lage.py        (Kostuem gegen Figur)
              projects/comi-hd/harness/objektpfad/kanone_sichtbild.py
              projects/comi-hd/harness/objektpfad/rand_sichtbild.py
              kanban/workspaces/t_cf9ce439/lauf44.sh                   (Messlauf)
Rohdaten      kanban/workspaces/t_cf9ce439/vorher_ohne_tint
```

Afterwards-measurement open: They needs the step-2-rebuild from `t_f072e2ac`. The measurement path above
Is for it unchanged applicable, a second run with the new Binary suffices.

## Step 2 reads the 8-bit-layer now from the window column (room 44, 46 px)

The in "object-path room 44" open left point 1 is built: The 8-bit-layer is in
`renderHDComposite` Horizontal from `sdLeft` read, exactly how vertical from `sdTop`. Earlier read
Each spot from buffer column 0, the visible window begins but at `sdLeft` (room 44: 46).

### Evidence, that buffer column 0 the room column 0 is

Three crops from the 8-bit-buffer (columns 0..119, 250..389, 500..639) were in the
HD-room image searched, with local mean-freedom against the brightness gradient:

```
Ausschnitt   0..119   bester Treffer Raumspalte   0  NCC 0,6591  (Nachbar +1: 0,4564)
Ausschnitt 250..389   bester Treffer Raumspalte 250  NCC 0,6380  (Nachbar -1: 0,3897)
Ausschnitt 500..639   bester Treffer Raumspalte 500  NCC 0,8486  (Nachbar -1: 0,6023)
```

Additional in-engine (probe with four hypotheses, room 44, image 80, sdLeft=46, 11.625 samples):
Buffer column = room column 9.876 hit (85 percent), column+46 3.720 (32 percent),
Column+40 4.005 (34 percent), column+6 7.111 (61 percent). The 8-bit-layer stands so in
Room columns, the window is around the camera offset on the other hand offset.

### What converted is

`sdX = sdLeft` And `visX = MIN(visW, vs->w - sdX)`. From `sdX` read is on all spots, the
The window concern: Template capture (`hdRefreshCleanBackground`), self-healing check the
Reference, foreground loop (visRow/cleanRow), object-visibility and missing-mask, the both
Object comparisons, inventory area, figures-fallback, font check. The reference lies so that
In window columns, `_hdCleanXStart` remains the window start in the room (the strip path in
`drawRoomBackground` Calculates already always so). `hd_ref.ppm` Is now the window image, so the,
What the screen shows. The right `sdLeft` columns have no buffer content (the buffer
Holds room columns 0..639, the window needs 46..685); there remains the hd-background stand.

### Measurement values after the rebuild

Pasted-in pixel are the pixel, the itself between stage 1 and stage 2 distinguish. Checked
Is, whether its color on the same image spot the 8-bit-reference corresponds (tolerance 24).

```
Raum 44, Bild 80:   11.755 eingeklebt (3,8 Prozent), gleiche Bildstelle 11.755 von 11.755 (100,0 Prozent)
                    Gegenprobe Vorlage +40 Spalten 739 (6,3), -40 Spalten 748 (6,4)
Raum 44 vorher:      5,5 Prozent gleiche Bildstelle, beste Gegenprobe +40 Spalten 32,9 Prozent
Raum 61, Kamera 56:     17 eingeklebt, 17 von 17 deckungsgleich
Raum 13/47:          Stufen 2, 3, 4 pixelgleich zu vorher (0 abweichende Punkte)
Raum 30:             208 abweichende Punkte (0,017 Prozent, Animationsphase; xstart 0, gleicher Codepfad)
8-Bit-Anteil Raum 44 (HD_TINT_8BIT): 10,9 Prozent vorher, 3,8 Prozent nachher
```

The decline the 8-bit-share is the consequence the alignment: Earlier applied almost the whole image
As foreground, because the foreground check the buffer against a around 46 columns offset
Reference placed. What now still pasted in is, sits congruent (100 percent), and the
HD-layer remains stand, where they belongs.

Captures and measurement scripts: `projects/comi-hd/work/messung_schritt2/`,
`projects/comi-hd/harness/objektpfad/` (Crop_position.py, coverage_ref.py, from_comparison.py,
Column position_room.py).

## Proof video room 44: 6,6 percent the image's are 8 Bit, distributed over the whole image

Task was, instead of individual images one longer run record and per image the visible
8-Bit-share to measure, because the delivered still images the error not showed, the the
Player sees (duplicates left on the boat, wrong standing person right, cannons).

### Measurement setup

```
Binary      release/linux/scummvm, 25.10. 13:20, sha256 25b2c5b5...
            Kopie mit eigenen Aufnahmepfaden: work/engine/scummvm-bw4, sha256 43c887cd...
            (harness/beweis_binary.py, sonst loeschen parallele Aufgaben die Bildfolge)
Lauf        HD_JUMP_ROOM=44 HD_FIXED_DELTA=100 HD_EXIT_AFTER=700
            HD_DUMP_SEQ=1 HD_TINT_8BIT=1 HD_TRACE_DRAW=1, Raum 44 bestaetigt (bw4room.txt)
Umfang      200 Bilder, das ist die Obergrenze der Engine (hdSeqNo < 200), also 600
            Kompositionen; bei 100 ms Zeitschritt sind das 60 s Spielzeit, Laufzeit 143 s
Werkzeug    harness/beweis_lauf.sh, harness/beweis_auswertung.py, harness/beweis_zahlen.py
```

Per image lie two captures from same run before: `h*.ppm` (HD-composite, 2 dump pixels per
Game pixels) and `r*.ppm` (the 8-bit-layer the same image's in palette colors). So that is the
Visible 8-bit-share on two because of measured:

1. Signal color: `HD_TINT_8BIT` Tints each pixel the 8-bit-foreground layer magenta. Exact.
2. Palette color: The stage 2.6b writes afterwards 8-bit-points in real palette color over
   The hd-background. This points are not magenta. Recognized is the surface, while the
   2x2-Block the composites with the pixel the 8-bit-capture compared is; the stage
   Writes exactly the palette value this Pixels.

Cross-check the second size against the engine-counter in the log (`step2.6b ui-overlay:
pixels=`, 22 lines in the run):

```
Engine-Zaehler            19.336 / 19.346 / 19.645 Punkte je Bild
auf das 8-Bit-Fenster
  (594 von 640 Spalten)    17.956 erwartet
aus den Bildern gezaehlt   17.424 im Mittel = 97,0 %
```

### Numbers (185 images with loaded hd-layer)

```
8-Bit sichtbar gesamt   min 6,37   median 6,58   max 6,73   Mittel 6,60  Prozent der Flaeche
  Signalfarbe (Tint)    min 0,81   median 0,92   max 0,97   Mittel 0,93
  Palettenfarbe (2.6b)  min 5,53   median 5,67   max 5,78   Mittel 5,67
Palettenpunkte je Bild  16.993 / 17.422 / 17.754
Flaechen ueber 60 Spielpixel je Bild   41 bis 46
groesste Einzelflaeche  9.132 Dumppunkte = 2.283 Spielpixel, Streifen x 594..603, y 141..371
```

The 15 images before the jump (image numbers 0 until 14) show the dark Moment after
`startScene(44)`, In the the hd-layer still not loaded is; there is the image the
8-Bit-version itself (around 70 percent palette color) and the number says nothing from. They are in
The CSV as `hd_geladen=nein` marked and in the statistics not contained.

### Why the still images the error not showed

The visible 8-bit-share is not a large duplicate on one spot, but a
Patch pattern over the whole image: 5,67 points palette color plus 0,92 points signal color.
The largest contiguous surface is the known edge strip (x 594..603), the remainder
Are 41 until 46 small surfaces on texture edges: Rigging, waves, figure, counter, banner,
Signs. In one still image sees the how texture from, marked is it eindeutig. The
Core finding for the measurement method: Who only the signal color measures, sees 0,92 percent and
Underestimated the visible 8-bit-share around the factor 7.

### Reference to the offset from 46 columns

The finding above (section "cross-check cannons room 44") explains the position: Step 2 sticks
The 8-bit-layer column-exact in the composite, while the hd-background there room column
plus camera shows. In room 44 are the 46 game pixels horizontal, 0 vertical. Therefore stands
Each 8-bit-surface a camera width next to its hd-counterpart, and therefore are it many
Small surfaces and not a: Only where the 8-bit-reference structure has (edges, thin
Details), falls the offset copy on. The number here is the is-stand before the rebuild from
Step 2 (`t_f072e2ac`) and so that the earlier-number for whose re-measurement.

### What the numbers not show

1. The jump run holds the camera at 46 (in 22 the 24 `hdgeom`-lines camX 184, xstart 46;
   The two lines before belong to the state before the jump), the foreground remains at
   32.534 until 33.467 points (10,6 until 10,9 percent, of it 23.976 until 25.414 object, 8.038
   Otherwise, 9 until 520 figure). Other camera positions from room 44 are with this procedure
   Not captures. `HD_SCROLL_TEST` Creates according to earlier finding one artificial state
   And remains outside before.
2. The scene stands largely: Between two images change itself in the median 1,69 percent the
   Points, the 8-bit-share remains in the process in the narrow volume 6,37 until 6,73 percent. Eight images
   Lie at 6,73 percent, the next four at 6,72, it gives so no "worst"
   Image. The three example images are therefore 20 images (6 s game time) laid apart,
   Instead of three times the same state to show.
3. The palette color is only in the 8-bit-window testable (594 from 640 columns). In the 46 pixel
   Widths strip right of it is only the signal color captures.
4. The switch-off test (`HD_NO_ACTORS=1 HD_NO_OBJECTS=1`) works not as share measure: Two
   Runs with identical setting distinguish itself already in 1,07 percent the
   8-Bit-points, because the movement phase not reproducible is. They is therefore only as
   Blink comparison for eye used, not as number.

### Files

```
Video, alle 200 Bilder, 20 fps       projects/comi-hd/reports/vergleich/raum44_beweis.mp4
                                     (1280x960, 10,0 s, 3,7 MB)
Blinkvergleich normal gegen ohne     projects/comi-hd/reports/vergleich/raum44_beweis_blinken.mp4
  8-Bit-Figuren/-Objekte             (185 Paare, 18,5 s; Schalterprobe, keine Messung)
Drei markierte Standbilder           projects/comi-hd/reports/vergleich/raum44_beweis_{1,2,3}.png
Zahlen je Bild                       projects/comi-hd/work/raum44_beweis_lang/bilder.csv
Zusammenfassung                      projects/comi-hd/work/raum44_beweis_lang/zusammenfassung.json
Rohbilder h/r                        projects/comi-hd/work/raum44_beweis_lang/raw/ (400 Dateien)
Markierte Einzelbilder des Videos    projects/comi-hd/work/raum44_beweis_lang/markiert/
Protokolle des Laufs                 .../hd_state.log, .../hd_fg.log, .../stdout.log
Werkzeuge                            projects/comi-hd/harness/beweis_binary.py
                                     projects/comi-hd/harness/beweis_lauf.sh
                                     projects/comi-hd/harness/beweis_auswertung.py
                                     projects/comi-hd/harness/beweis_zahlen.py
```

The marker in the Video: Semi-transparent yellow on each visible 8-bit-point, yellow
Outline and red boxes with number on the eight largest surfaces, header line with both
Shares, footer line with game pixels-coordinates the both largest surfaces.

## Z-order in the composite: Water has no own layer

Question was, on which spot in the composite a water texture over a object written is.
Result: It gives no water-layer and no drawing step, the water after the objects
Paints. Water comes exclusively with the 8-bit-layer into the image, and the is on exactly two
Spots in the composite written: Step 2 (before the objects) and step 2.6b (after
Objects and costumes). What actually over hd-content lies, is the 8-bit-layer from
Step 2, and in rooms, the wider are as the screen, lies they additional around a
Camera width wrong.

### Order, in the renderHDComposite writes (gfx.cpp)

```
1  HD-Hintergrund, Fenster um camX/camY        1650 bis 1689   Stufendump 1_hintergrund
2  8-Bit-Ebene als Vordergrund (hier das Wasser) 1784 bis 1933   Stufendump 2_vordergrund
2.5 HD-Objekte, Reihenfolge wie die Engine      2007 bis 2659   Stufendump 3_objekte
    (object.cpp:644 laeuft rueckwaerts ueber die Objekttabelle,
     gfx.cpp:2156 laeuft dieselbe Richtung, das ist deckungsgleich)
2.5b Inventarobjekte aus der Blast-Queue        2582 bis 2658
2.6 HD-Kostueme, nach sortKey                   2660 bis 3149
2.6b 8-Bit-Ebene erneut, nach Objekten und Kostuemen  3150 bis 3254
2.7 HD-Schrift                                  3257 bis 3308   Stufendump 4_kostueme
2.8/2.8b/2.9 Verben-Flaeche, Inventaricon, Cursor  3310 bis 3432
3  Uebergabe an die Grafik                      3432
```

Between step 2 and 2.5 gives it no further writer, and after 2.5 only 2.6b as
Path, the 8-bit-content paints. So that can water from step 2 no objects cover,
But only the background. A water-point, the after the object step into the image comes,
Can exclusively from 2.6b come from.

Addendum 25.10.2026: Step 2.6 cuts since `t_90713baf` per pixel on the mask layer
The actor's from (the same mask, the `bompApplyMask` in the 8-bit-renderer checks). The
Zeilennummern above are thereby shifted, 2.6 begins now at `gfx.cpp:2755`. See
"depth order: HD-costume cuts on the mask layer the actor's from" on the end this
File.

### Measured: No water after the object step

Three runs, per a image, stage dumps (`HD_DUMP_STEPS=1`), comparison the stages:

```
Raum 41 shipcom2  xstart 0    Schritt 1->2 48.008 Punkte (3,91 %), davon wasserfarben 35.936
                              Schritt 2->3           0 Punkte
                              Schritt 3->4           0 Punkte
                              Schritt 2.6b      13.519 Punkte je Bild, davon anders als Stufe 2: 0
Raum 43 shipcom4  xstart 0    Schritt 1->2 61.019 Punkte (4,97 %), davon wasserfarben 50.695
                              Schritt 2->3           0 Punkte
                              Schritt 3->4           0 Punkte
                              Schritt 2.6b      15.206 Punkte je Bild, davon anders als Stufe 2: 0
Raum 44 armsdlr   xstart 46   Schritt 1->2 134.404 Punkte (10,94 %)
                              Schritt 2->3           0 Punkte (keine HD-Objekte, siehe oben)
                              Schritt 3->4 120.051 Punkte (Kostueme)
                              Schritt 2.6b      19.346 Punkte je Bild
```

2.6b writes in the ship maps so 13.519 respectively 15.206 points per image and
Changes opposite stage 3 nothing: The same points, the same colors how in step 2. The
8-Bit-layer comes there complete from step 2, so from before the objects. A
Water texture over one object can in this rooms not arise.

Two differences between step 2 and 2.6b remain in the Code open, both without measurement evidence for
A visible effect:

1. Step 2 skips palette index 255 (`gfx.cpp:1859`), 2.6b has this exception not
   (`gfx.cpp:3200 bis 3250`). A point with index 255, the itself from the reference
   Distinguishes, is so first after the objects painted. Rooms 41 and 43 show for it
   null points, room 42 has 3.679 points difference between stage 3 and stage 4; whether they
   From this exception or from the costumes come from, is not getrennt measured.
2. 2.6b skips the box drawn figures, 2.6 not.

### The proven Fall: The 8-bit-layer covers the hd-background to

`hdRefreshCleanBackground` (gfx.cpp:1399 until 1415) renewed the comparison reference only over
`MIN(visW, vs->w - vs->xstart)` Columns (`gfx.cpp:1406`). Right of it stands old reference,
`_hdCleanValid` Reports nevertheless 1 (the `memset` in `gfx.cpp:1413` sets `visW*visH` Bytes
Contiguous, not per line). Step 2 explains this columns so that to foreground and
Places the 8-bit-layer, water included, over the hd-background.

```
Raum 42 shipcom3, xstart 332, Fenster deckt 308 von 640 Spalten
  links (Vorlage frisch)      591.360 Punkte, uebermalt  1,5 %
  Streifen (Vorlage alt)      637.440 Punkte, uebermalt 69,9 %, davon wasserfarben
                              435.488 Punkte (68,3 % der Streifenflaeche)
Raum 44 armsdlr, xstart 46
  links (Vorlage frisch)    1.140.480 Punkte, uebermalt  4,2 %
  Streifen (Vorlage alt)       88.320 Punkte, uebermalt 97,9 % (86.452), wasserfarben 0
```

Room 42 is the sea battle: 435.488 points blocky 8-bit-water over the hd-image, and the
Edge between fresh and alter reference is in the image as vertical strip to see. Room
44 shows the same type at smaller offset, there lies in the strip stone and wood, no
Water.

### What the numbers not show

1. The water color is over the color tone recognized (blue clearly over red). The catches also
   Blue clothing: The largest contiguous location in room 67 lies on Guybrushs
   Shirt, not on water (visual check the marked crop). The water numbers are
   Therefore a upper limit, and a individual find point proves nothing; reliable is first the
   Assignment to one drawing step, and the comes from the stage dumps, not from the color.
2. The stage dumps are 2x2 averaged (1280x960 from 2560x1920). Fine 8-bit-shares are
   Thereby smaller measured as they are.
3. Which scene the user exactly seen has, stands not in the task. Measured are room
   42, 41, 43, 44 in the Detail and 20 water rooms in the overview (series in
   `work/zorder/reihe.csv`, Per a image). In no this rows wrote a step after the
   Objects notable water on a object (highest value 3.185 points, room 78, there
   Draws a object texture in screen size).

### What a Fix measure would have to

Direction: The reference in `hdRefreshCleanBackground` over all 640 columns fill (the
8-Bit-content is there demonstrably correct) or the columns right from
`vs->w - vs->xstart` As invalid mark, so that step 2 there nothing painted over. In addition the
`memset` The validity mask per line set. Benchmark: Strip share in room 42 from 69,9
On under 5 percent and in room 44 from 97,9 on under 5 percent, magenta-share room 44
(Now 0,95 percent) unchanged, and the earlier clean rooms 41 and 43 again measure. The
First part is as task t_f072e2ac already open.

### Files

```
Vorher/Nachher Raum 42 (Streifen)   projects/comi-hd/reports/vergleich/raum42_schiff_hd.png
                                    .../raum42_schiff_komposit.png
                                    .../raum42_schiff_markiert.png
Vorher/Nachher Raum 44 (Streifen)   .../raum44_streifen_hd.png
                                    .../raum44_streifen_komposit.png
                                    .../raum44_streifen_markiert.png
Stufenlaeufe, je ein Verzeichnis    projects/comi-hd/work/zorder/{j44,j44na,b41,b43,r042}/
Reihe ueber 20 Wasserraeume         projects/comi-hd/work/zorder/reihe.csv
Werkzeuge                           projects/comi-hd/harness/zorder_lauf.py      (isolierter Lauf)
                                    projects/comi-hd/harness/hd_dump_umleiten.c  (LD_PRELOAD, eigene Dumps)
                                    projects/comi-hd/harness/zorder_stufen.py    (Stufenvergleich)
                                    projects/comi-hd/harness/zorder_wasser_ueber.py
                                    projects/comi-hd/harness/zorder_streifen_beleg.py
                                    projects/comi-hd/harness/zorder_reihe.py     (Reihenmessung)
```

The Engine is unchanged; `git status` in the sources shows only the changes the other
Tasks. The captures run over `hd_dump_umleiten.so`, because the Engine its Dumps fixed
After `work/dumps/` writes and parallel runs itself otherwise the same
`hd_step_2_vordergrund.ppm` Overwrite (measured: Two runs, the same file).

## Baseline the hd-positioning: Five rooms before the change

Status 25.10.2026. Measured was the offset between 8-Bit-Silhouette and hd-costume surface
In the rooms 3, 9, 15, 44 and 86, per actor, with both drawing paths, with and without
Scaling, in scrolled and unscrolled state. In addition the magenta_check this rooms.
It was no Code changed; all numbers apply for the Release-Binary from the 25.10. 13:20
(md5 33ad6cdd568f652ea5there6dec3b3a8803). Later Commits lie not in it, neither 627a8d62
(13:47) still 12f1a869 (15:25, "Read the 8-bit layer from the camera column in step 2").
The Baseline lies so that before exactly the change, around the it goes.

### Measurement setup

A run per room with one private copy the Release-Binary, whose capture paths on the prefix
`bl` Rewritten are (`harness/baseline_binary.py`, same length the paths because of
String table). So that write parallel measurements other tasks not in the same files.

```
HD_JUMP_ROOM=<raum> HD_FIXED_DELTA=20 HD_EXIT_AFTER=120 HD_DUMP_STEPS=1
HD_TRACE_DRAW=1 HD_TINT_8BIT=1 HD_SPY=1
Bild 119 ist der Dump; alle Werte gelten fuer dieses Bild.
```

The fixed time step makes the run reproducible: The repetition from room 44 and room 9
Yields in all ten entries the same values until on the last spot
(`harness/baseline_wiederholung_pruefen.py`, `reports/vergleich/baseline/versatz_wiederholung.csv`).

Evaluated with `harness/baseline_auswertung.py`:

- HD-surface = |stage 4 minus stage 3|, so exactly the pixel, the the costume-step sets.
- 8-Bit-Silhouette = Magenta in stage 2 (`HD_TINT_8BIT`).
- Offset per cross-correlation in the window the entry's, search radius 12 game pixels
  (6 at smallest figures), positive = the hd-surface must after right or. Below,
  Stands so left or. Above the 8-Bit-Silhouette.
- Reliable is a entry only, if the hd-surface to at least 70 percent on the
  8-Bit-Silhouette lands and both surfaces at most factor 4 lie apart.
  The second number the coverage column is the opposite direction; they is at figures with
  Very smaller hd-surface low, because the window then only few 8-bit-points has.

### Result per room, figure and drawing path

Offset in game pixels. Scaling is the blit width against the width the costume-png
(100 percent = unscaled). Scrollen names the camera start the buffer's (`xstart`) and the
Room width; `nein (0/640)` means so unscrolled image in one 640 points widths room.

```
Raum  Figur              Zeichenweg      Skalierung  Scrollen          dx     dy     Deckung HD/8Bit  belastbar
---------------------------------------------------------------------------------------------------------------
3     -                  -               -           unbekannt         -      -      -                nein, kein HD-Hintergrund (HD: no bg for room 3)
9     ai=1  akos 0002    gliedmassen     76,2 %      nein (0/640)      +0,5   +0,5   0,99/0,72        ja
9     ai=1  akos 0002    gliedmassen     76,3 %      nein (0/640)      +0,0   +1,0   0,98/0,67        ja
9     ai=2  akos 0025    gliedmassen     100,0 %     nein (0/640)      +0,0   +0,0   0,98/0,73        ja
9     ai=2  akos 0025    gliedmassen     100,0 %     nein (0/640)      +0,0   +0,0   0,98/0,82        ja
9     ai=12 akos 0026    rueckfall-cel0  100,0 %     nein (0/640)      +0,0   +0,0   0,96/0,94        ja
15    ai=1  akos 0002    gliedmassen     3,9 %       nein (0/2096)     +0,5   +0,0   1,00/0,46        ja
15    ai=1  akos 0002    gliedmassen     -           nein (0/2096)     -      -      -                nein, eine Seite fast leer
15    ai=4  akos 0075    gliedmassen     100,0 %     nein (0/2096)     +0,0   +0,0   0,60/0,76        nein, Deckung schwach
15    ai=4  akos 0075    gliedmassen     100,0 %     nein (0/2096)     +0,0   +1,5   0,97/0,76        ja
15    ai=17 akos 0083    komplett        100,0 %     nein (0/2096)     +0,0   +0,0   0,44/0,99        nein, Deckung schwach
44    ai=1  akos 0002    gliedmassen     78,3 %      ja (46/952)       +0,5   +0,0   0,93/0,88        ja
44    ai=1  akos 0002    gliedmassen     78,3 %      ja (46/952)       +0,5   +1,0   0,96/0,69        ja
44    ai=4  akos 0251    gliedmassen     100,0 %     ja (46/952)       +0,0   +2,0   0,98/0,71        ja
44    ai=4  akos 0251    gliedmassen     -           ja (46/952)       -      -      -                nein, Flaechen passen nicht zusammen (0,39)
44    ai=17 akos 0253    komplett        -           ja (46/952)       -      -      -                nein, Flaechen passen nicht zusammen (0,18)
86    ai=1  akos 0399    gliedmassen     -           nein (0/1376)     -      -      -                nein, Flaechen passen nicht zusammen (0,35)
86    ai=1  akos 0399    gliedmassen     67,4 %      nein (0/1376)     +0,5   +0,0   0,98/0,73        ja
86    ai=3  akos 0424    komplett        100,0 %     nein (0/1376)     +0,0   +0,0   0,96/0,96        ja
86    ai=4  akos 0426    rueckfall-cel0  100,0 %     nein (0/1376)     +0,0   +0,0   0,87/1,00        ja
86    ai=5  akos 0012    komplett        50,9 %      nein (0/1376)     +0,0   +0,0   0,87/0,66        ja
86    ai=19 akos 0437    rueckfall-cel0  -           nein (0/1376)     -      -      -                nein, eine Seite fast leer
86    ai=20 akos 0438    rueckfall-cel0  100,0 %     nein (0/1376)     +0,0   +0,0   0,90/0,80        ja
```

15 from 17 entries are reliable. In x lies the offset between +0,0 and +0,5 game pixels,
In y between +0,0 and +2,0. Getrennt after drawing path: Limbs 10, complete 2,
Fallback on cel 0 3. A difference between the drawing paths is not recognizable:
Limbs, complete and the fallback lie all in the same volume. Guybrush (akos 0002)
Has in room 9 and room 44 the same amount (+0,5/+0,5 and +0,5/+1,0), in room 15 as
Strong reduced figure also (+0,5/0).

### Scaling

The measured scalings extend from 3,9 until 100,0 percent. The smallest value is Guybrush in
Room 15: 13x33 hd-points from one 332x856 large costume, so 3,9 percent, and the offset
Remains there at dx +0,5 and dy 0. Unscaled (100 percent) lie the remaining entries
Also at 0 until +2 points. A own scaling error is so that in this measurement
Not visible.

### Scrollen

Only room 44 delivers a scrolled image: `xstart = 46` At 952 points room width. Room 9 is
640 points wide and can not scrollen. The rooms 15 (2096) and 86 (1376) are wide enough,
But the jump sets the Ego so, that the window at 0 stands; a scrolled image this
Both rooms is with the jump not to create. The is the open spot this Baseline,
Not a measurement error: In room 44 changes the scrolled state the offset not
(dx 0 until +0,5, how in the unscrolled rooms), the camera term acts there so today not
On the costume path.

### Special cases, the no position are

- **Room 3 is not measurable.** it gives no hd-background (`hd/backgrounds` leads
  0001_Logo, 0002_thx, 0004_chapter1, but no 0003); the run reports `HD: no bg for room 3!`,
  The room size stands as `0x480`, `xstart` as 65276, and the Ego stands with y = -792
  Outside the image's. 8-bit-foreground 0,00 percent, hd-surface 0,45 percent, no
  Entry with both surfaces.
- **Transparent overlay costumes** (`akos 0083` in room 15, `akos 0253` in room 44)
  Are 896x1388 hd-points large and cover almost nothing. The ratio 8-bit-surface to
  HD-surface is there 0,39 and 0,18; such entries are not as offset evaluated.
- **The fallback on cel 0** in room 86 (`ai=19`, `akos 0437`) draws 72x60 hd-points without
  Counterpart in the 8-bit-image; the 8-bit-surface is there null.
- **Mirrored figures** come in this five captures not before; all entries lie
  On the anchor for unmirrored.

### magenta_check before the change

`harness/baseline_magenta.py`, Same binary-copy, own capture folder, 240 images per
Room, center the image sequence:

```
Raum  jetzt      Referenz (Build 10:07)  Unterschied
----------------------------------------------------
3     0,0 %     nicht enthalten         kein Vergleichswert
9     0,02 %    nicht enthalten         kein Vergleichswert
15    0,01 %    0,86 %                  -0,85 Punkte
44    0,95 %    3,37 %                  -2,42 Punkte
86    0,03 %    8,02 %                  -7,99 Punkte
```

Room 86 is the largest jump. He comes not from this measurement, but from the
Release-Binary itself: The reference values come from from the Build 10:07 (HEAD approx595c97), the here
Measured Binary is from the 13:20 and contains under other 133450b2 (costumes in
Buffer coordinates). For room 3 says the Null nothing from, because there nothing drawn is
(See above).

### Files

```
Messlaeufe     projects/comi-hd/work/baseline/runs/raum{3,9,15,44,86}/
               projects/comi-hd/work/baseline/wiederholung/raum{9,44}/
Binary-Kopie   projects/comi-hd/work/baseline/binary/scummvm-bl
Werkzeuge      projects/comi-hd/harness/baseline_binary.py
               projects/comi-hd/harness/baseline_lauf.sh
               projects/comi-hd/harness/baseline_alle.sh
               projects/comi-hd/harness/baseline_auswertung.py
               projects/comi-hd/harness/baseline_magenta.py
               projects/comi-hd/harness/baseline_bilder.py
               projects/comi-hd/harness/baseline_wiederholung_pruefen.py
               projects/comi-hd/harness/baseline_abschnitt.py
Zahlen         projects/comi-hd/reports/vergleich/baseline/versatz.csv
               projects/comi-hd/reports/vergleich/baseline/versatz_wiederholung.csv
               projects/comi-hd/reports/vergleich/baseline/magenta.csv
Bilder         projects/comi-hd/reports/vergleich/baseline/raum{3,9,15,44,86}_sichtblatt.png
               projects/comi-hd/reports/vergleich/baseline/raum{3,9,15,44,86}_komposit.png
```

## Re-measurement step 2: 0 points against the background, 46 points on the costume path (comi-check, 25.10.)

Task was, after the rebuild from `t_f072e2ac` the same measurement run to repeat: Sits the
8-Bit-layer now on the hd-background, on both axes, and is no new duplicate
Emerged. Result in advance: The offset against the hd-background is way (98,9 percent the
Pasted-in points read the buffer column 46 instead of 0), and the hd-costume path is now the
Spot, the 46 points next to it lies. In addition comes a 8-bit-object on the right edge (person,
Object 849), the at all not more pasted in is.

### Measurement setup

Two runs, per a image state, without `HD_TINT_8BIT` (the tinting makes each exact
Color comparison unusable):

```
Binary nachher  scummvm/fork/scummvm, 25.10. 15:25, sha256 769b848c... (Commit 12f1a869)
Binary vorher   release/linux/scummvm, 25.10. 13:20, sha256 25b2c5b5... (ein Commit davor;
                laut git log hat seit 12:00 nur 12f1a869 scummvm/fork angefasst)
Aufruf          HD_JUMP_ROOM=<raum> HD_FIXED_DELTA=20 HD_EXIT_AFTER=120
                HD_DUMP_STEPS=1 HD_DUMP_SEQ=1 HD_DUMP_REF=1, timeout -k 5 240
Aufnahme         work/nachmesse_schritt2/nachher_raum44, .../vorher_raum44
                 (je vier Stufen, hd_ref, 40 h/r-Paare, Protokoll)
Raum 44          hdgeom: scale=4 camX=184 camY=0 room=952x480 comp=2560x1920 xstart=46
```

Both runs use a copy the Binary with own capture paths
(`harness/objektpfad/na_nachmesse_binary.py`, Prefixes `k44` and `k4a`), because the paths in the
Binary fixed wired are and in the same directory parallel running tasks itself otherwise
The images delete. Two fall in the process: The Engine places the seq-directory not on and
Writes without it silently nothing, and the stage files are called after the patching
`<praefix>stufe1_hintergrund.ppm` (The underscored from `hd_step_` falls way).

### Column origin: 46, not 0

`paste_herkunft.py` Searches s in 0..80 and compares `s2[y,x]` with `r[y,x-s]`. After the rebuild
Lies the source right the composite column, the would be s = -46 and so that outside the
Range. Therefore `harness/objektpfad/na_herkunft_bereich.py`, the directly d searches with
`s2[y,x] == r[y,x+d]` (d = source column minus composite column) and both axes checks:

```
                                   nachher                vorher
eingeklebt (Stufe 1 gegen 2)   11.412 = 3,71 %        32.191 = 10,48 %
d = +46 (Fensterspalte)         98,9 / 97,5 / 95,4 %     3,3 %
d = 0 (gleiche Spalte)           2,7 /  2,8 /  2,8 %    98,7 / 96,9 / 94,5 %
d = +40                          27,5 %                   3,7 %
d = -46                           0,1 %                   3,4 %
senkrecht bestes dy              0 (98,9 %)               0 (98,7 %)
```

Three buffer images per run (`r00039`, `r00038`, `r00036`); the leftover junk under 100 percent
Come therefore, that the image sequence each third composition writes, the stages but each
Image, the both images so two compositions lie apart. Exact without this distance:
Stage 2 against `hd_ref` the same image's 100,0 percent at d = 0, and `hd_ref` against
`r00039` 99,8 percent at 46 columns offset. The chain is so that closed: The composite
Reads the buffer column, the 46 columns right from its own column lies.

### Pasted over per box (cross-check44.py)

`harness/objektpfad/na_gegenprobe.py` With the same boxes and camera 46:

```
                                     richtig        eine Kamerabreite rechts
                                     nachher/vorher     nachher/vorher
Kanone (Objekt 850)                  28,5 / 11,6 %      14,9 / 35,2 %
Bootsteile links (Objekt 848)         0,5 /  0,6 %       0,1 /  0,6 %
Person rechts (Objekt 849)            0,0 / 20,0 %       0,0 / 91,4 %
Figur Guybrush (Raum 366)            42,2 /  9,4 %       5,0 / 42,2 %
Objektschritt (Stufe 2 gegen 3)          0 / 0 Punkte
Kostuemschritt (Stufe 3 gegen 4)    25.184 / 18.439 Punkte
```

Cannon and figure are the two boxes, the the acceptance requires: Correct clearly over the
Previous value, a camera width right clearly below. The box "person right" fulfilled
The acceptance not, and admittedly not because of one offset's: There is at all nothing more
Pasted in (0,00 percent in both lay). The column distribution shows, that the right edge
Complete empty goes out:

```
Band                       nachher      vorher
500..549                    11,92 %      5,53 %
550..599                     0,00 %     22,02 %
600..649                     0,00 %     93,18 %
554..594 (Person richtig)    0,00 %     12,65 %
600..640 (Person +46)        0,00 %     93,18 %
```

The person is a 8-bit-object rendering without hd-texture (object 848/849/850 have according to
`t_cf9ce439` No). They lies in the comparison reference, because the reference after the draw
The room objects recorded is; with now aligned reference applies they as background and
Is not more pasted in, and the missing-mask takes effect not, because its visibility check
Against the same reference runs (null difference, so "not visible"). Earlier was they
Pasted in, because the offset reference almost the whole image as foreground showed
(8-Bit-share 10,48 instead of 3,71 percent).
In the visual image means the: Earlier stands the person there (46 points to far right), afterwards is missing
They. The is no duplicate, but a gap on the same spot.

### Costume path: Now 46 points next to it

`na_gegenprobe.py` Compares in the region columns 250..470, lines 150..400 the columns from
8-Bit-layer (stage 2 against 1) and costume step (stage 4 against 3):

```
                              nachher                     vorher
8-Bit-Spalten q05/med/q95     296 / 321 / 349            342 / 367 / 396
Kostuem-Spalten q05/med/q95   345 / 376 / 463            341 / 387 / 466
bester Versatz 8 Bit/Kostuem  +46 (Korrelation 0,931)     -2 (Korrelation 0,671)
Ueberlappung bei dx=0            386 Punkte               1.696 Punkte (bester Wert)
Ueberlappung bester Versatz    5.145 bei dx=-46           -
```

The 8-bit-figure is with the rebuild 46 points after left moved (median 367 on 321), the
HD-costume step remains on its spot (median 387 on 376, so 11 points through the other
Animation phase, while the 8-bit-figure 46 moves). Both surfaces covered itself earlier
(Overlap 1.696 points at dx=0, the was the best value), now cover they itself first at
46 points offset (5.145 points, at dx=0 only 386). So that stands the in the task named
Opposite direction: The costume path
Must the camera offset again subtract, otherwise lies the hd-costume a camera width next to
The 8-bit-figure. In the visual image `reports/vergleich/raum44_nachmesse_schritt2_figur.png` stand
Two Guybrush side by side, in the previous image one.

### Rooms without camera offset

`na_herkunft_bereich.py`, new Binary, the same switch:

```
Raum 13   eingeklebt  4.131 = 1,34 %   d=0: 86,2 %   d=+46: 0,7 %
Raum 30   eingeklebt  1.820 = 0,59 %   d=0: 97,7 %   d=+46: 0,0 %
Raum 47   eingeklebt  2.870 = 0,93 %   d=0: 100,0 %  d=+46: 0,3 %
```

All three rooms have `xstart=0` and `camX=0` (`hdgeom`), read so from column 0 how earlier.
Room 13 lies with 86,2 percent under 100, because the image sequence there two compositions behind
The stage image lies (animation phase), not because of one offset's.

### Side finding: The composite shows a other window as the 8-bit-layer

At the check, which room column in buffer column 0 stands, came out, that the composite
Total 46 columns further right stands as the 8-bit-screen:

```
Puffer (r00039) gegen HD-Raumbild 0044   Gipfel dx=0,   NCC 0,6076   (dx=46: 0,1732)
Puffer gegen Kompositstufe 1             Gipfel dx=46,  NCC 0,8412   (dx=0:  0,2114)
```

Buffer column 0 is so room column 0, composite column 0 is room column 46
(`srcBgX = camX = 184` At factor 4). The rebuild has the 8-bit-layer on the hd-background
Consulted, not the hd-background on the 8-bit-layer; in the game shows the HD-Modus so that
A around a camera width other window as the 8-Bit-Modus. Whether `hdWindowLeft` in this
State (room jump per `HD_JUMP_ROOM`, `xstart` 46, `camX` 184) the correct value delivers,
Is with this run not decided; the buffer column 0 is anyway room column 0, measured
On three independent hits (NCC 0,61 against 0,17).

### Files

```
Laeufe          projects/comi-hd/work/nachmesse_schritt2/{nachher,vorher}_raum44,
                .../nachher_raum13, .../nachher_raum30, .../nachher_raum47
Zahlen          je Lauf herkunft.json, gegenprobe.json
Sichtbilder     projects/comi-hd/reports/vergleich/raum44_nachmesse_schritt2_{kanone_rand,
                figur,rand}.png
Werkzeuge       harness/objektpfad/na_nachmesse_binary.py, na_nachmesse_lauf.sh,
                na_herkunft_bereich.py, na_gegenprobe.py, na_verteilung.py,
                na_puffer_shift.py, na_rand.py, na_sicht.py
```

### What open remains

1. Costume path (and so that also the object path, in room 44 not measurable because without hd-texture):
   Must the camera offset subtract, otherwise 46 points duplicate in the opposite direction.
2. Objects without hd-texture, the in the comparison reference lie (person right, object 849):
   Are not more drawn. Either hd-texture or the missing-mask must its
   Visibility differently determine as against the reference, the they itself contains.
3. Window position: Whether the hd-background around `camX` offset belongs, is with this run not
   Decided (see side finding).

## Universal costume position: A formula, sdLeft and sdTop (t_29af929e, 25.10.2026)

Status: `12f1a869` plus the change this map. The hd-costume anchor in step 2.6
(`gfx.cpp:2915-2976`) calculates now in room coordinates, with same window start how
Background, objects and 8-bit-layer:

```
vorher   drawY = pos.y - elevation - (_roomHeight > _screenHeight ? camera._cur.y : 0)
         hdCX  = (pos.x + limbDrawX * sclX / 255) * hdW / visW
nachher  drawX = pos.x - sdLeft
         drawY = pos.y - elevation - sdTop
         hdCX  = (drawX + limbDrawX * sclX / 255) * hdW / visW
```

`sdLeft`/`sdTop` Are `gfx.cpp:1588` and `1603`, the same two values, from those the
Background copy (`1673-1686`, `srcBgX = camX`), the objects (`1751-1752`, `2274-2275`) and since
`12f1a869` The 8-bit-layer (`1828`) read. It comes no new size in addition; the special case
`_roomHeight > _screenHeight` Falls way, because `sdTop` in normal rooms 0 is. It gives
Still exactly a positioning point: Both drawing paths (complete-character over
`_hdRelX/_hdRelY`, per-limb over `_hdLimbDrawX/Y`, in addition the fallback on cel 0) fill only
`drawX/drawY` The entries and run afterwards through the same line. No room-, figures- or
Costume number stands in the calculation.

### Measurement earlier against afterwards

Both runs from same object tree, only `gfx.cpp` different (`vorher` md5
b1b2108c3f92344d87d7d6759864b206, `nachher` 8fa4b0d41d9094a283cad90cb58f5258), per room a
Run, image 119, offset per cross-correlation (`harness/baseline_auswertung.py`):

```
Raum  Lage                      vorher                                nachher
3     kein HD-Hintergrund       0 bel.                                0 bel. (Raum 87 geladen)
9     640x480, sdLeft 0         5 bel. dx +0,0..+0,5 dy +0,0..+1,0     5 bel. identisch
15    2096x480, sdLeft 0        2 bel. dx +0,0..+0,5 dy +0,0..+1,5     2 bel. dx +0,0..+0,5 dy +0,0..+2,0
44    952x480, sdLeft 46        0 bel. Deckung 0,10..0,29             3 bel. dx +0,0..+0,5 dy +0,0..+2,0 Deckung 0,92..0,98
86    1376x480, sdLeft 0        5 bel. dx +0,0..+0,5 dy +0,0           5 bel. identisch
77    640x987, sdTop 507        0 bel. Kostuem am oberen Rand          2 bel. dx +0,0..+0,5 dy +0,0..+0,5
40    1200x1200, Kamera laeuft  0 bel.                                1 bel. (nicht verwertbar, s. unten)
```

The anchor itself in the log the Zeichenschritts:

```
Raum 44, actor 1, costume 0002, cel 22:  hd=(1340,576) vorher  ->  hd=(1156,576) nachher
                                          (-184 HD = -46 Spielspalten = sdLeft)
Raum 77, actor 9, costume 0380, cel 3:   hd=(536,4)    vorher  ->  hd=(536,964)  nachher
                                          (+960 HD = +240 Spielpixel = halbe Bildschirmhoehe,
                                           camera._cur.y war die Fenstermitte, sdTop ist der Anfang)
```

Magenta-share (8-bit-layer, the through the hd-layer shines through; smaller is better):

```
Raum  vorher  nachher  Baseline 13:20
9     0,02    0,02     0,02
15    0,01    0,01     0,01
44    2,09    0,12     0,95
86    0,03    0,03     0,03
```

The 2,09 instead of 0,95 in room 44 are the state after `12f1a869`: As long as both layers together
Shifted were, covered the duplicate itself itself.

### What this measurement not proven

- Room 40: The both runs land in different camera positions (`xstart` 0 against 241,
  `camY` 24/92/0), The single reliable entry is the fallback on cel 0 at one actor
  Above the window's (`hd=(1116,-264)`), be `dy` 9,0 is not as calculation error readable.
  For the vertical half carries room 77.
- Room 3 remains not measurable (no hd-background, room 87 loaded), how in the Baseline.
- Mirrored and at the same time scaled is still not measured; the change touches the
  Mirror anchor (`2974`) not.
- Per room a image. Other moments, other camera, intermediate sequences are not covered.
- The buffer convention (buffer column = room column) is further only from `12f1a869` proven.

### Files

```
Werkzeuge   harness/positionierung_binary.py, positionierung_lauf.sh,
            positionierung_alle.sh, positionierung_magenta.py, positionierung_magenta_lauf.sh
Laeufe      projects/comi-hd/work/positionierung/runs/{vor,nach}_raum{3,9,15,40,44,77,86}
Zahlen      work/positionierung/versatz.csv, magenta_vor.csv, magenta_nach.csv
Bericht     projects/comi-hd/reports/positionierung-fix.md
```


## Costume path on the 8-bit-figure: Cross-check and reference question (comi-build, 25.10.)

Task from `t_e8142b29`: After the rebuild from `12f1a869` lag the hd-costume path a
Camera width next to the 8-bit-figure. The code-change is meanwhile as `82ca6baa`
Committed (map `t_29af929e`, section above it); this section is the independent
Cross-check in addition from the sight the both visible layers, plus the decision the in the
Map open question, which layer the reference is.

Result in advance: In room 44 cover itself 8-bit-figure and hd-costume again at dx = 0
(1.685 points overlap, in the visual image a Guybrush), the rooms 13, 30 and 47 remain at
d = 0, the 8-bit-share in room 44 remains at 11.412 points (3,71 percent).

### Which layer the reference is

HD-background and pasted-in 8-bit-layer show on the same composite column the same
Room content. So that was the costume path the single layer with wrong origin, and the deduction
Is the correct direction. The Alternative from the map (window position from background and
Step 2 correct) is so that refutes.

`harness/objektpfad/paste_auf_hintergrund.py` Compares the pasted-in 8-bit-points
(Stage 2 against 1) with the hd-background on the same composite column and searches the
Column offset with the smallest median-color distance. Both layers show the same scene, only
Once in palette colors; stands the 8-bit-layer on the wrong room spot, grows the
Distance.

```
Raum 44, 11.412 eingeklebte Punkte   Median-Farbabstand (kleiner ist besser)
d = +0    91,0  (bester Wert)        d = +40   107,0
d = -6    98,0                       d = +50   112,0
d = +6    95,0                       d = +70   108,0
```

The rebuild from `12f1a869` is so that against a independent size confirms: The 8-bit-layer
Sits on the background content, not a camera width next to it. The buffer column carries in
This state the same room column how the composite column (buffer column 0 = room column 0,
Measured in the section "re-measurement step 2"), therefore reads step 2 from `sdLeft`, and the
Costume anchor must the same value subtract. The 8-bit-renderer calculates just as
(`_actorX = _pos.x - xstart`, `actor.cpp:2572`); In room 44 stands `xstart` = `sdLeft` = 46
(`hdgeom`).

What the measurement not decides: Whether the window position in one real game progress with
Running camera just as looks. The jump run has one buffer, the 1:1 to the room stands,
While object- and figure drawing `xstart` subtract; this state is artificial. A
Real game progress with scrolling camera is missing still.

### Room 44, camera 46, both layers against each other

`harness/objektpfad/na_gegenprobe.py` With camera 46, region columns 250 until 470, lines 150
Until 400, the same switch how in the re-measurement. The comparison is a other as the in
`t_29af929e`: There costume against 8-Bit-Silhouette pixel-wise per figure, here the both
Difference masks (stage 2 against 1 and stage 4 against 3) against each other.

```
                                   mit Fix        ohne Fix (nachher)
8-Bit-Spalten q05/med/q95          296/321/349    296/321/349
Kostuem-Spalten q05/med/q95        295/339/452    345/376/463
bester Versatz 8 Bit/Kostuem       -1 (0,778)     +46 (0,931)
Ueberlappung bei dx=0              1.685          386
bester 2D-Versatz                  dx=0 dy=0      dx=-46 dy=0
                                   (1.685)        (5.145)
Kostuem mit 8-Bit darunter (5x5)   62,3 %         11,3 %
8-Bit unter Kostuem                28,4 %          6,5 %
```

The earlier-stand (run before `12f1a869`) had 1.696 points at dx = 0. The 11 points difference
Are the animation phase, the already in the re-measurement in the costume step stand (column median
387 in the previous run against 376 in the subsequent run); the 8-bit-columns are in all three runs
The same. Over the whole image instead of only the figure region lies the best offset at
dx = +1 (3.948 against 3.832 points at dx = 0), so in the frame the one game pixels, the the
Earlier measurements already as remainder had.

Evidence, that the costume over the 8-Bit-Silhouette lies and not below: In the columns
280 until 360 changes the costume step 2.859 the 6.741 8-bit-points (42 percent). Would be the
Order reverse, would be there 0.

The score the costume step (stage 4 against 3) falls in room 44 from 25.184 on 9.730.
The is a artifact the mask, no loss on surface: Counted is only, what itself changes,
And where the costume now on the 8-Bit-Silhouette lies (costume with 8-Bit below 11,3 on
62,3 percent), is the color difference small. The position describes the overlap, and the
Is at dx = 0 on the largest.

Visual image `reports/vergleich/raum44_kostfix_figur.png` (composite with Fix, only 8-bit-layer,
Composite without Fix, hd-background): A Guybrush in the field with Fix, two in the field without Fix.
`reports/vergleich/raum44_kostfix_kanone_rand.png` Shows the same cannon box how in the
Re-measurement (28,5 percent correct, 14,9 a camera width right), so no new construction site
On the edge.

### Rooms without camera offset

`na_herkunft_bereich.py`, Binary with own copy the change, the same switch:

```
Raum 13   eingeklebt 4.131 = 1,34 %   d=0: 86,2 / 77,3 / 48,9 %   d=+46: 0,7 %
Raum 30   eingeklebt 1.840 = 0,60 %   d=0: 98,3 %                 d=+46: 0,0 %
Raum 47   eingeklebt 2.870 = 0,93 %   d=0: 100,0 %                d=+46: 0,3 %
```

All three rooms have `camX = 0` and `xstart = 0`, the change is there ineffective. The
Three numbers for room 13 are the three evaluated buffer images; the first is with 86,2
Percent exactly the value from the re-measurement, the both other lie two respectively
Three compositions next to it (animation phase).

### Control run with the Binary from the Commit

The numbers above come from from one Binary with own copy the change
(`scummvm-k46`, Work tree 15:58). To the check afterwards the tree on `82ca6baa`, new
Built (`scummvm/fork/scummvm`, 16:22, sha256 `b6ad6b62...`) and room 44 with own
Measurement binary repeated (`kost_raum44_commit`): 8-Bit 5.926 points, costume 3.667 points,
Overlap at dx=0 1.685, best 2d-offset dx=0 dy=0, costume with 8-Bit below 62,3
Percent, cannon box 28,5/14,9, figure 42,2/5,0. Point-identical with the run from the own
Copy, the change in the Commit is so the same calculation.

### Object path (step 2.5)

The object path draws with `xPos = od.x_pos - sdLeft` (unchanged since `t_24d94474`); the
Rebuild from `12f1a869` has in this path only the 8-bit-reading points the both
Visibility checks converted. In room 61 with `HD_SCROLL_TEST` and camera 56
(`sdLeft` = 56, `xstart` = 56) draws the object step nevertheless 0 points, measured over
The stage 3 against 2:

```
8-Bit-Ebene       17 Punkte, Quelle d=+56 (64,7 Prozent), d=0 0,0 Prozent
Objektschritt      0 Punkte
Zeichenprotokoll   0 "DRAW objekt", 108 "SKIP obj=188/189 verdeckt"
```

So that is the object path in this state not measurable, neither as Deckungs- still as
Offset test. In addition fits, that both visibility checks today the same buffer column
Read, a camera width next to the object: Line 2440 calculates `sx = od.x_pos - sdLeft + xx`
And reads at `getBasePtr(sdX + sx, ...)`, so buffer column `sdX + od.x_pos - sdLeft + xx`,
And in the jump run is `sdX == sdLeft`, so that remains `od.x_pos + xx`; line 2469 calculates
`sx8 = od.x_pos + xx` And reads at `getBasePtr(0, ...)`, so the same column. `t_24d94474`
Has in room 61 at camera 56 measured, that with `od.x_pos + xx` no object loads and with
`od.x_pos - sdLeft + xx` Two, and both lie then pixel-exact in the background (0 changed
Points). This two lines are not committed; the contradiction to my background sample
(Buffer column = room column in room 44) is first with the strip-storage to solve (xstart against
`xstart & ~7`), See follow-up map to this finding.

### Vertical axis

In the high rooms, the i for it recorded have, gave it no image with hd-costume and
8-Bit-figure at the same time, therefore carries here the measurement from `t_29af929e` (room 77, `sdTop` 507:
Anchor `hd=(536,4)` earlier, `hd=(536,964)` afterwards, so 240 game pixels after below, coverage
0,89/0,94). My runs, so that the numbers not as gap read are:

```
Raum 79   Raum 640x2044, camY 832 (sdTop 208)   8-Bit 0 Punkte, Kostuem 0 Punkte
Raum 77   Raum 640x987,  camY 896 (sdTop 224)   8-Bit 10 Punkte, Kostuem 44 Punkte
Raum 82   Raum 640x997,  camY 864 (sdTop 216)   8-Bit 11.831 Punkte, Kostuem 0 Punkte
```

In room 77 lie the 9 common points at dx=0 dy=0; at this score is the no
Measurement, but only no contradiction.

### Measurement setup

```
Binary           scummvm/fork/scummvm, 25.10. 15:58, sha256 63502a42... (Arbeitsbaum auf
                 12f1a869 mit eigener Kopie der Aenderung), Kontrolllauf 16:22,
                 sha256 b6ad6b62... (Baum auf 82ca6baa)
Messbinary       projects/comi-hd/work/engine/scummvm-k46 und scummvm-k48 (Praefixe k46,
                 k48, na_nachmesse_binary.py; eigene Aufnahmepfade)
Aufruf           HD_JUMP_ROOM=<raum> HD_FIXED_DELTA=20 HD_EXIT_AFTER=120
                 HD_DUMP_STEPS=1 HD_DUMP_SEQ=1 HD_DUMP_REF=1, timeout -k 5 240,
                 fuer Raum 61 zusaetzlich HD_SCROLL_TEST=1
Raum 44          hdgeom: scale=4 camX=184 camY=0 room=952x480 comp=2560x1920 xstart=46
Raum 61          hdgeom: scale=4 camX=224 camY=0 room=1024x480 comp=2560x1920 xstart=56
```

The runs are with one waiting step started, the on foreign `scummvm`-processes waits
(Project rule: A process); while the measurement series ran zeitweise nevertheless a second
Process one other task. The numbers are therefore against the re-measurement placed and
Match there match, where they must (room 13 86,2 percent, room 47 100,0 percent,
8-Bit-share room 44 11.412 points, cannon box 28,5/14,9).

### Files

```
Laeufe          projects/comi-hd/work/nachmesse_schritt2/kost_raum44, kost_raum44_commit,
                kost_raum13, kost_raum30, kost_raum47, kost_raum61_scroll,
                kost_raum61_trace, kost_raum77_scroll, kost_raum79_scroll,
                kost_raum82_scroll
Zahlen          je Lauf gegenprobe.json, herkunft.json, objektweg.json,
                paste_auf_hintergrund.json, kost_versatz_2d.json
Sichtbilder     projects/comi-hd/reports/vergleich/raum44_kostfix_{figur,kanone_rand}.png
Werkzeuge       harness/objektpfad/{na_gegenprobe,na_herkunft_bereich,na_sicht,
                paste_auf_hintergrund,objekt_weg_gegenprobe,kost_versatz_2d,
                kost_querschnitt}.py, na_nachmesse_binary.py, na_nachmesse_lauf.sh
```

### What open remains

1. Object path: In room 61 is at camera 56 no hd-object drawn, because both
   Visibility checks still in the old column read (`od.x_pos + xx`). With
   `od.x_pos - sdLeft + xx` Draw two objects and lie pixel-exact. Two lines, own
   Evidence necessary (room 61, camera 0 against camera 56).
2. Window position in one real game progress with running camera: Open. The jump run has
   One buffer, the 1:1 to the room stands, and `xstart` = `sdLeft`; whether the at the Scrollen in the
   Game also applies, decides first a capture with running Ego.

## Object path room 61: The columns are correct, the CULL discards the object (t_8040c289)

The follow-up map to point 1 above has the missing measurement caught up. Result: The both
Visibility checks read the correct buffer column, the two lines from t_24d94474
May not applied are. The failure in room 61 has a other cause.

### Buffer column is room column, also at running camera

Raw buffer (`r*.ppm`, buffer column 0 = image column 0) against `0061_hotelbar.png` (on 1x
Reduces), grayscale-ncc, camera 56, two runs (16:14 without probe, 16:47 with probe):

```
Pufferspalte 120..280 -> Raumspalte 120  Versatz +0  NCC 0,989  (Nachbar -1/+1: 0,881/0,871)
Pufferspalte 300..460 -> Raumspalte 300  Versatz +0  NCC 0,775
Pufferspalte 440..580 -> Raumspalte 440  Versatz +0  NCC 0,741
```

The hd-object file `0061_hotelbar-hand_0000.png` in the raw buffer searched, whole image:

```
bester Treffer  Pufferspalte 424  Zeile 240  NCC 0,915   (= od.x_pos, od.y_pos)
Kontrolle       Pufferspalte 368  Zeile 240  NCC 0,191   (= od.x_pos - sdLeft, Spalte der Karte)
```

The 8-bit-object stands so on buffer column 424, its room column. `sx = od.x_pos - sdLeft
+ xx` bei `getBasePtr(sdX + sx)` und `sx8 = od.x_pos + xx` bei `getBasePtr(0) + sx8` land
Both on `od.x_pos + xx`, because `sdX == sdLeft`; the is the measured correct column.

### In-engine re-measured (probe HD_OBJCHK, again removes)

Run 16:47, own Binary from `82ca6baa`, `HD_JUMP_ROOM=61 HD_SCROLL_TEST=1
HD_FIXED_DELTA=20 HD_EXIT_AFTER=140`, camera 0 from image 44, camera 56 from image 90. Per image and
Object the numbers the three instances, in addition the column the map as cross-check:

```
Kamera 0   Objekt 1005 pos (424,240)  cull vis=336 thr=2  kasten diff=21/80  textur 93 %
Kamera 56  dasselbe Objekt            cull vis=336 thr=2  kasten diff=21/80  textur 93 %  karte 55 %
```

Box comparison and texture comparison are fixed camera (identical numbers at sd=0 and sd=56). The
Column the map lowers the texture comparison in the same image from 93 on 55 percent: They reads
Demonstrably the wrong image content. That they in t_24d94474 "loaded=2" yielded, lies alone
On it, that 55 percent over the threshold from 35 lie.

### The failure comes from the cull-step

The CULL (gfx.cpp:2287) counts in the object box the buffer pixel, the itself from
`_hdCleanBackground` Distinguish, and discards under 2 pixels. Per camera position, 140
Images, object 1005:

```
sd=0     13 Bilder   0 culled  13 gezeichnet
sd=4..9   3 Bilder   0 culled   3 gezeichnet
sd=10..52 12 Bilder 10 culled   2 gezeichnet
sd=56    68 Bilder  54 culled  14 gezeichnet
```

On the discarded images is `sampled=80` (all samples had a valid reference)
And `vis=0`: Buffer and reference match in the whole box match, the reference contains the
Object so itself. They arises in `redrawBGAreas` after `drawRoomObjects` over
`hdRefreshCleanBackground()` And should according to comment there the background along with the
Room objects contained. For a room object, whose hd-texture from the background cut
Is, is "no difference to the reference" the normal case and no proof for invisibility.
Drawn is only the image, in the the reference from other reason not more fits (1 from 5).
At stationary camera runs `redrawBGAreas` not, the reference remains the from the
Room entries, therefore there 0 culled.

### Why the acceptance the map so not measurable is

Stage 3 against stage 2 in the last image: 0 from 1.228.800 points different. The textures are
From the background cut, drawn and not drawn see in the composite same from.
"0 changed points" proven therefore nothing. And "0 DRAW object" is the wrong log line:
`DRAW objekt` (gfx.cpp:2636) writes only the inventory path 2.5b, room objects write `VERIFY`
And count in `step2.5 objects: loaded=`.

### Files

```
Messskript offline  projects/comi-hd/harness/objektpfad/objekt_pufferspalte_raum61.py
Laufskript          projects/comi-hd/harness/objektpfad/objpfad_t8040_lauf.sh
Bericht             projects/comi-hd/reports/objektpfad-sichtbarkeit-raum61.md
Laufdaten           projects/comi-hd/work/nachmesse_objpfad_t8040/trace_k50
Vergleichslauf      projects/comi-hd/work/nachmesse_schritt2/kost_raum61_trace
```

Open and as own task led: The CULL may for room objects not from "buffer
Same reference" on invisibility close. No pixel difference, because the textures from
The background come; visible is it first at objects with own hd-drawing.

Addendum 25.10.2026: Done in `t_e6e97530`, see "object-cull takes effect only still at FLOBJs"
On the end this file. The last sentence above is in the process refutes: The textures this objects
Are no crops the background's (NCC 0,14 cushion and 0,22 Hand against the background),
Its are missing in the hd-image was so not invisible.

## Independent verification the costume anchor over five rooms (comi-check, 25.10.2026)

Map `t_0eaca6e2`. Task: The Fix from `82ca6baa` independent check, rooms 3, 9, 15, 44
And 86, both drawing paths, scrolling and standing rooms, with and without scaling, target value
0 until 1 game pixels per actor, in addition `magenta_check` earlier and afterwards.

### Setup

Not the Binaries the implementation taken over, but itself built, in one own
Work tree `/opt/data/local/comi-hd-verify` (`git worktree add --detach ... 82ca6baa`), with
The object tree from the build the implementation as starting point:

```
nachher   Quellstand 82ca6baa (Fix in gfx.cpp:2918-2925)     md5 9ebd7e8a74b56cdf381b274234d8a5cd
vorher    derselbe Baum, gfx.cpp aus 12f1a869 (ohne Fix)      md5 424a741de31348840e5ae7d666be501b
```

Both Binaries distinguish itself only in `gfx.cpp`; each got per
`harness/positionierung_binary.py` A own capture prefix (`vn`, `vv`, for the
Magenta-runs `mn`, `mv`), so that itself parallel runs not in the same files write.

Measurement how in the implementation: A run per room (`HD_JUMP_ROOM`, `HD_FIXED_DELTA=20`,
`HD_DUMP_STEPS=1`, `HD_TINT_8BIT=1`), Evaluation `harness/baseline_auswertung.py`
(Cross-correlation hd-costume surface against 8-Bit-Silhouette). All numbers apply for image 119.
`dx`/`dy` In game pixels, positive means: The hd-surface stands right respectively below
The 8-Bit-Silhouette. "coverage" is the share the hd-surface, the after the offset on the
Silhouette lies; reliable from 0,70.

### Measurement table afterwards (image 119)

```
Raum  Fenster          ai  akos  cel  Zeichenweg        Blit       Skal%   dx   dy   Deckung
9     640x480, x 0      1  0002   34  gliedmassen       116x198     76,3   0,0  1,0  0,98
9     640x480, x 0      1  0002   22  gliedmassen       253x654     76,2   0,5  0,5  0,99
9     640x480, x 0     12  0026    0  Rueckfall cel 0  1168x644    100,0   0,0  0,0  0,96
9     640x480, x 0      2  0025  192  gliedmassen       232x376    100,0   0,0  0,0  0,98
9     640x480, x 0      2  0025    5  gliedmassen       352x644    100,0   0,0  0,0  0,98
15    2096x480, x 0    17  0083   15  komplett          896x1388    100,0   0,0  0,0  0,44 (nb)
15    2096x480, x 0     1  0002   22  gliedmassen        13x33       3,9   0,5  0,0  1,00
15    2096x480, x 0     4  0075   68  gliedmassen       232x232    100,0   0,0  1,5  0,97
15    2096x480, x 0     4  0075   67  gliedmassen       624x396    100,0   0,0  0,0  0,60 (nb)
44    952x480, x 46     4  0251    8  gliedmassen       204x220    100,0   0,0  2,0  0,98
44    952x480, x 46     1  0002   34  gliedmassen       119x203     78,3   0,5  1,0  0,96
44    952x480, x 46     1  0002   22  gliedmassen       260x671     78,3   0,5  0,0  0,92
44    952x480, x 46     4  0251   11  gliedmassen       616x432    100,0   0,0  0,0  0,51 (nb)
44    952x480, x 46    17  0253   15  komplett          712x1388    100,0   -    -    Flaechen 0,28 (nb)
86    1376x480, x 0    20  0438    0  Rueckfall cel 0   672x544    100,0   0,0  0,0  0,90
86    1376x480, x 0     5  0012    2  komplett          348x193     50,9   0,0  0,0  0,87
86    1376x480, x 0     4  0426    0  Rueckfall cel 0   620x1072   100,0   0,0  0,0  0,87
86    1376x480, x 0     3  0424   10  komplett          732x644    100,0   0,0  0,0  0,95
86    1376x480, x 0     1  0399   31  gliedmassen       259x402     67,4   0,5  0,0  0,98
```

All 15 reliable entries lie between 0,0 and 2,0 game pixels, no above it.
Thirteen of it lie at 0 until 1 pixel; two lie above it, and admittedly in `dy`: Room 44,
ai 4, cel 8 with 2,0 and room 15, ai 4, cel 68 with 1,5. Both are the known remainder the
Rasterization: 2 game pixels are 8 hd-points, and the cross-correlation runs on the 2-compartment
Zoomed composite.

Coverage the required cases:

```
beide Zeichenwege   komplett: 15 (ai 17), 86 (ai 5, ai 3); gliedmassen: 9, 15, 44, 86 (ai 1)
Rueckfall cel 0     9 (ai 12), 86 (ai 20, ai 4)
mit Skalierung      9 (ai 1, 76 Prozent), 44 (ai 1, 78 Prozent), 86 (ai 5 51, ai 1 67 Prozent)
ohne Skalierung     9 (ai 12, ai 2), 15 (ai 4, ai 17), 44 (ai 4), 86 (ai 20, ai 4, ai 3)
Figuren             Guybrush (ai 1), ai 2, 3, 4, 5, 12, 17, 20
```

The single `komplett`-Fall in the scrolled room 44 (ai 17, akos 0253) is not reliable: The
HD-surface is with 712x1388 more as three times so large how the 8-Bit-Silhouette (ratio
0,28). He stands in the table, carries but no statement.

### Earlier against afterwards

```
Raum 44, Fenster 46 (gescrollt)      vorher                        nachher
ai 4, akos 0251, cel 8               dx 0,0  dy 12,0  Deck 0,12   dx 0,0  dy 2,0  Deck 0,98
ai 1, akos 0002, cel 22              dx 0,0  dy  3,0  Deck 0,10   dx 0,5  dy 0,0  Deck 0,92
```

In the earlier-run are only two entries measurable, both with coverage 0,10 until 0,12: Costume and
Silhouette lie a window width apart, the cross-correlation finds no common
Surface. In the afterwards-run are it three reliable entries with 0,92 until 0,98. The is the same
Finding how in the implementation, with own run and own Binary.

The rooms 9, 15 and 86 stand at `xstart` 0. There is the Fix computationally ineffective
(`sdLeft` = `sdTop` = 0), And both runs deliver the same numbers until on the last spot;
The is the cross-check, that the change nothing other shifts.

### Scrolling rooms: What measurable is and what not

The window start is in this runs only in room 44 from null different (`xstart` 46). Around
One larger offset to get, two further ways tries, both without usable
Result:

```
Lauf                                   xstart  Ergebnis
Raum 44, Ego laeuft per FIFO zur Kanone   268  8-Bit-Ebene 0,00 Prozent, alle Eintraege leer
Raum 44, derselbe Lauf kuerzer            268  8-Bit 0,61 Prozent, Flaechenverhaeltnis 0,10..0,23
Raum 15, HD_SCROLL_TEST, 260 Bilder       248  8-Bit 0,06 Prozent, keine Silhouette
Raum 44, HD_SCROLL_TEST                   0    3 Eintraege 0..2 px, aber ohne Fensterversatz
```

As soon as the window far shifted is, pastes the composite almost no 8-bit-layer more
(0,06 until 0,61 instead of 1,92 until 3,84 percent), the magenta-method has then no Silhouette
More, against the they correlate could. The is a limit the measurement setup, no finding
Over the Fix: The 8-bit-layer is there complete from HD covers. The scrolled Fall
Supports itself therefore on room 44 at `xstart` 46, the single in this five rooms
Naturally shifted window start.

### magenta_check earlier and afterwards

`harness/positionierung_magenta.py` (The same sequence how `harness/magenta_check.py`, only with
Binary and capture folder as Parameter), 80 images per room, value from the image center:

```
Raum  vorher  nachher
3     0,00    0,00
9     0,02    0,02
15    0,01    0,01
44    2,09    0,12
86    0,03    0,03
```

Room 44 falls from 2,09 on 0,12 percent, the four other rooms stand still. In the first
Afterwards-run from room 9 stand as maximum the three samples 3,91 percent; the
Repeat run over all 80 images yielded median, medium and maximum 0,02 percent. The
Outlier is so that one-time and not reproducible, and room 9 has no
Window offset, from the he come could.

### Room 3

Room 3 is no room with hd-material: `hd/backgrounds` Has `0001_logo`, `0002_thx`,
`0004_chapter1`, But no `0003`, and `hd/costumes` contains no sentence `LFLF_0003`. The
Jump lands consistent not in room 3, but in the starting room 87 (log:
`geladener Raum 87`, `Roomgroesse 0x480`), It gives there no hd-surface and so that no
Offset to measure. To the check the same Binary with the neighboring rooms: Room 2 and room 4
Load normal (per 152 Zeichenzeilen, four stage images), only room 3 not. The finding is
The same how in the Baseline (`docs/HD-LUECKEN.md`, section Baseline the hd-positioning).

### Visual images

```
Basis projects/comi-hd/reports/vergleich/nachher/
raum03_komposit.png        Raum 3, Startraum 87, keine HD-Flaeche
raum09_komposit.png        Raum 9, Komposit nach dem Fix
raum09_deckung.png         5 Akteure, HD gruen, 8 Bit rot, beide weiss
raum15_komposit.png        Raum 15 (2096 breit)
raum15_deckung.png         ai 1 und ai 4, beide gliedmassen
raum44_komposit.png        Raum 44, Fenster 46
raum44_deckung.png         3 belastbare Akteure
raum44_vorher_nachher.png  derselbe Ausschnitt, vorher 46 px daneben
raum86_komposit.png        Raum 86
raum86_deckung.png         5 Akteure, beide Zeichenwege in einem Bild
```

In the coverage images is left the whole scene with drawn in actor boxes to
See, afterwards per actor a field: The hd-surface is green, the 8-Bit-Silhouette red and
The overlap white drawn in, over the on 45 percent darkened scene. The
First version this images was until on the labeling black, cause and recalculation
Stand in the section "coverage images: Wrong coordinate space" on the end this document.
A systematic offset would be a green and a red
Seam on the same edge. Over each field stand room, actor, costume, cel, drawing path and
The measured dx/dy.

### Result

All 15 reliable entries in the rooms 9, 15, 44 and 86 lie at 0 until 2 game pixels;
13 of it at 0 until 1, the two exceptions at 1,5 and 2,0 pixels in `dy`. Both drawing paths,
Scaled and unscaled costumes, standing and the a scrolled room are below. No
Single Fall shows the window offset from 46 pixels, the the earlier-run in room 44 has
(Coverage there 0,10 until 0,12 against 0,92 until 0,98 afterwards). Room 3 is without hd-background
Not measurable, deeper scroll positions are with the magenta-method not measurable (the
8-Bit-layer is there complete covers). The target value 0 until 1 pixel is so that in 13 from 15
Reliable cases reaches and in no Fall around more as 1 pixel misses.

### Decision: Committed

Checked was the map point for point against the raw numbers in `work/verify/`:

```
Kriterium                       Befund
fuenf Raeume                    3, 9, 15, 44, 86 gelaufen. Raum 3 hat kein HD-Material und
                                ist nicht messbar (Sprung landet in Raum 87, Raeume 2 und 4
                                laden als Gegenprobe normal), die vier anderen sind gemessen.
beide Zeichenwege               gliedmassen 10 belastbare Eintraege, komplett 2 (nur Raum 86:
                                ai 5 cel 2 und ai 3 cel 10, je dx 0, dy 0, Deckung 0,87 und
                                0,95), Rueckfall cel 0 3
Zielwert 0 bis 1 px             13 von 15 belastbaren Eintraegen. Die zwei Ausnahmen liegen in
                                dy bei 1,5 und 2,0 px (Raum 15 ai 4 cel 68, Raum 44 ai 4 cel 8),
                                keine Verfehlung ueber 2,0 px.
magenta_check keine Regression  Raum 44 2,09 auf 0,12 Prozent. Raeume 3, 9, 15, 86 unveraendert
                                (0,00 / 0,02 / 0,01 / 0,03). Der Ausreisser in Raum 9 (max 3,91
                                Prozent im Sammellauf) wiederholt sich nicht: eigener Lauf ueber
                                80 Bilder, `work/verify/magenta/raum9_nach.csv` Mitte 0,02 und
                                max 0,02, derselbe Wert wie im Vorher-Lauf.
```

Decision: Committed. Three reasons:

1. Against 12f1a869 (8-bit-layer lies already on the window start, costume still not) is the
   Error proven way: Room 44 coverage 0,10 until 0,12 on 0,92 until 0,98, dy 3 until 12 on 0 until
   2, magenta 2,09 on 0,12 percent.
2. Against the Baseline-Binary from 13:20 (before 12f1a869) is magenta in room 44 also
   Better: 0,95 on 0,12 percent. The baseline-offset values (dx 0 until 0,5, dy 0 until 2) are
   No counter-evidence, because there hd-surface and 8-Bit-Dump together shifted were (the
   8-Bit-Dump was at xstart 46 right cropped); first after 12f1a869 the 8-bit-layer
   On the window start pulled has, is the offset visible.
3. Rooms without camera deliver earlier and afterwards the same numbers until on the last spot,
   The change shifts so nothing other.

What the Commit not claims: 0 until 1 px area-covering. Two entries lie at 1,5 and
2,0 px, room 3 is without hd-material not measurable, and scroll positions deeper as xstart 46
Are with this method not measurable. This limits remain open.

Content the Commits: `docs/HD-LUECKEN.md` With this section and the seven sections the
Preliminary work, the from same reason uncommitted lay. The Fix itself lies already in
`82ca6baa` (main). The three foreign, uncommitted code-changes in the work tree (`gfx.cpp`
CULL for room objects, `hd_costume_manager.cpp`, `hd_object_manager.cpp`) belong to other
Maps and remain untouched.

### Files

```
Arbeitsbaum   /opt/data/local/comi-hd-verify (82ca6baa, detached)
Binaries      projects/comi-hd/work/verify/binary/{scummvm-nach,scummvm-vor,scummvm-vn,scummvm-vv,scummvm-mn,scummvm-mv}
Laeufe        projects/comi-hd/work/verify/runs/{nach,vor}_raum{3,9,15,44,86},
              nach_raum44_walk, nach_raum44_walk150, nach_raum44_scroll, vor_raum44_scroll,
              nach_raum15_scroll, nach_raum15_scroll2, nach_raum86_scroll, kontrolle_raum{2,3,4}
Zahlen        projects/comi-hd/work/verify/versatz.csv, work/verify/scroll15_86.csv,
              work/verify/versatz_walk44.csv, work/verify/magenta/{nach,vor}.csv
Werkzeuge     projects/comi-hd/harness/verify_bilder.py, verify_vergleich.py,
              verify_lauf_walk.sh, verify_magenta_frames.py
Sichtbilder   projects/comi-hd/reports/vergleich/nachher/
```

## Four individual images from room 44: Which stage what shows (task t_3e0c153d)

The four images the user acceptance (`frage_A1..A4.png`) come from from one sheet, the
`harness/objektpfad/na_sicht.py` From two runs built has: Three fields from the run
`work/nachmesse_schritt2/nachher_raum44` (Version 12f1a869), a field from
`work/nachmesse_schritt2/vorher_raum44` (Version before). It are no four
Different images the game, but four setup stages from two versions the same
Scene, recorded in the last image the respective run's (F=119, camera 46). Exactly the
Explains the different findings, without that itself figure, cel, drawing path or
Image state distinguish would have to.

```
Feld  Datei         Lauf              Stufe  Inhalt
A1    n4            nachher_raum44    4     HD-Hintergrund + 8-Bit-Ebene + Kostueme
A2    n2            nachher_raum44    2     HD-Hintergrund + 8-Bit-Ebene
A3    v4            vorher_raum44     4     wie A1, aber Fassung vor 12f1a869
A4    n1            nachher_raum44    1     nur HD-Hintergrund
```

### The a cause: The anchor the costumes

Both drawing paths (complete character and per-limb) run in step 2.6 through the same
Anchor line (`gfx.cpp`, `hdCX = (drawX + limbDrawX * sclX / 255) * hdW / visW` with
`drawX = pos.x - sdLeft`). Before 12f1a869 stuck the 8-bit-layer in step 2 from
Buffer column 0, the hd-background on the other hand from the window start `sdLeft` (in room 44 the
46). Before 82approx6baa was missing `sdLeft` additional in the costume anchor. So that gave it three
States, and the four fields show exactly this three:

```
Fassung                    8-Bit-Figur   HD-Kostuem    Versatz   Bild
vor 12f1a869                x 335         x 335          0        beide 46 Punkte rechts der richtigen Stelle (A3)
12f1a869 bis 82ca6baa       x 289         x 335        +46        Figur doppelt (A1), 8 Bit allein richtig (A2)
ab 82ca6baa (jetzt)         x 289         x 289          0        eine Figur, an der richtigen Stelle
```

The correct spot is x 289 in composite coordinates: Room column 335 minus window start
46. They follows from the same calculation, with the background, objects and 8-bit-layer
Pasted in are.

### Numbers per Fall

Measured on the stage dumps the respective run's, figure window 8-bit-pixel 270..450 x
170..380, Contiguous surfaces from 300 points. "8-bit-figure" is the surface, the
Stage 2 opposite stage 1 adds, "hd-costume" the surface, the stage 4 opposite
Stage 3 adds.

```
Lauf              Figur (8 Bit)                 HD-Kostuem                    Versatz   sichtbar
nachher_raum44    19.967 Punkte x 289,0..354,5   18.319 Punkte x 335,0..399,5   +46,0    zwei Figuren (A1)
   F=119          Fusskante 311,5
vorher_raum44     19.984 Punkte x 335,0..400,5    3.918 Punkte x 335,0..386,0     0,0    eine Figur, 46 zu weit rechts (A3)
   F=119          Fusskante 311,5
jetzt (82ca6baa)  19.967 Punkte x 289,0..354,5    3.881 Punkte x 289,0..340,0     0,0    eine Figur (Sichtpruefung)
   F=139          Fusskante 311,5
```

The overlap follows from the boxes and the rectangle, the the run logged
(`blit=260x671` At `8bit=(289,144)`, so 65 x 168 8-bit points). The column
"hd-costume" in the table above is the amount the points, whose color itself between
Stage 3 and stage 4 changes. Lies the costume congruent on the 8-bit-figure,
Change itself only the points, whose color deviates, therefore falls this surface in the
Cases A3 and now smaller from as the figure. The position comes therefore from the
Logged rectangle, not from the color area.

```
Fall  Kostuemrechteck (8 Bit)   Figur (8 Bit)      Ueberdeckung der Figur
A1    x 335..400, y 144..312     x 289..354,5       19,5 von 65,5 Spalten = 30 Prozent
A3    x 335..400, y 144..312     x 335..400,5       65,0 von 65,5 Spalten = 99 Prozent
A2/A4 keine Stufe 2.6 im Dump   x 289..354,5       nicht anwendbar
```

A2 is so that no error, but the stage before step 2.6: The Dump arises, before
Some hd-costume drawn is, therefore is there only 8 Bit to see, and admittedly on
The correct spot (x 289). A4 arises even before step 2 (8-bit-layer), therefore
Can there no figure stand; the Dump in `gfx.cpp` lies directly behind the
Background copy. Only A1 and A3 show one real error, and both are the same:
A anchor without window offset.

### Per image: Actor, akos, cel, drawing path, positions

Run `jetzt`, image F=139, camera 46, scaling 4, composite 2560x1920. The lines
Come from `HD_TRACE_DRAW=1` (`DRAW kostuem ...`), the corridor stage from the entry itself.
"drawing path" is `complete`, if the actor in this image exactly one entry has,
Otherwise `per-limb` with the number the entries.

```
Aktor  akos  cel  Zeichenweg    HD-Position   8-Bit-Pos   Blit        Flaeche geladen
1      2     22   per-limb(2)   (1156,576)    (289,144)   260x671     ja
1      2     34   per-limb(2)   (1224,396)    (306,99)    119x203     ja
4      251   32   complete      (1568,804)    (392,201)   648x524     ja
17     253   5    complete      (-184,532)    (-46,133)   712x1388    ja
```

Sum row the run's: `step2.6 costumes: loaded=5 skipped=77 (noCostume=77 noCel=0
noHdCostume=0 loadFail=0)` bei F=90 und F=120, `hd_costume_loadfail.log` was not
Created, no `off-screen`-warning in 140 images. Both drawing paths stand in the same
Image in the same list: The player figure (akos 2) over two limbs, the both other
Actors over per one entry. A difference in the Positions- or coverage logic
Between the because of is so that not to see; it gives only the a anchor line.

The same four fields in the version 12f1a869 (run `nachher_raum44`, lines at F=90,
Because this run without `HD_TRACE_DRAW` ran): ai=1 akos 2 cel 22 at `(1340,576)`, so
8-Bit x 335, cel 34 at `(1408,396)`, scaling 200, surface 332x856 and 152x260.
The player figure has there the same cels and the same drawing path how in the run `jetzt`;
Only the anchor lies 46 points differently. The both secondary actors stand in one other
Animation phase (akos 251 with cel 8 and 11 instead of cel 32, akos 253 with cel 16 instead of
Cel 5), for the offset the figure play they no role.

The stage dumps are in each image overwritten, belong so to the last image the
Run's; the image index comes from the `F=`-lines the state log. `HD_DUMP_SEQ`
Remained in both runs empty, because the capture in this state not sharp was
(`_hdCaptureArmed`), For the assignment is it not used.

### What the hypothesis not confirms

The assumption was, per after drawing path (complete against per-limb) and per after state
(Cel, scaling) grab a other Positions- and coverage logic. On the other hand speak:

1. The four fields are stages the same scene, not four images with changing
   States. Figure, akos, cel and scaling are in all fields the same.
2. The offset is in A1 exact 46 points, so exactly the window start `sdLeft` and
   Not a cel- or limb offset from 3 until 8 points.
3. Complete and per-limb run through the same line; in the run `jetzt` lie both ways
   In the same image before, and both sit on the 8-bit-figure.

### What here not measured was

1. Only camera position 46. Other spots in room 44 and the rooms 40 until 43, 77, 79, 82
   With vertical offset are not re-measured; the anchor is the same, the numbers
   Are missing.
2. Mirrored and scaled actors come in room 44 not before (scaling 200 at
   The player figure is unmirrored). The branch `mirror ? hdCX - blitW : hdCX` remains
   Unmeasured.
3. Actor 17 stands with x -46 partly left outside; on it leaves itself no
   More complete offset read off.
4. The 8-bit-remainder, the despite covering costume stand remains (Alpha 0 with 8-bit-content
   Below, stage 2.6b outside the actor boxes), is a own finding and here
   Not measured; numbers in addition in `docs/REGEL1-8BIT-FUELLUNG.md` (6.102 points per image
   From rule 1, 16.852 points from stage 2.6b).

### Files

```
Bilder der Abnahme, markiert      projects/comi-hd/reports/vergleich/fall_A1.png
                                  .../fall_A2.png, .../fall_A3.png, .../fall_A4.png
A1 in der Fassung ab 82ca6baa     projects/comi-hd/reports/vergleich/fall_A1_jetzt.png
Quelle der vier Felder            projects/comi-hd/reports/vergleich/frage_A.png, frage_A1..A4.png
                                  projects/comi-hd/reports/vergleich/raum44_nachmesse_schritt2_figur.png
Lauf jetzt (140 Bilder)           projects/comi-hd/work/fall44/jetzt/ (hd_step_1..4.ppm, hd_state.log,
                                  hd_ref.ppm, hd_actor_probe.log, hd_cost_bounds.log)
Lauf 12f1a869                     projects/comi-hd/work/nachmesse_schritt2/nachher_raum44/
Lauf davor                        projects/comi-hd/work/nachmesse_schritt2/vorher_raum44/
Messung und Bilder                projects/comi-hd/harness/fall_auswertung.py
Tabelle je Bild                   projects/comi-hd/harness/fall_frame.py
Lauf und Warten                   projects/comi-hd/harness/fall_lauf.sh, fall_warten.sh
Binary des Laufs                  projects/comi-hd/work/engine/scummvm-f44 (Fork-Bau 16:45, HEAD 82ca6baa)
```

## Coverage images: Wrong coordinate space, room 44 was black (task t_599ebbfa)

### Finding

`projects/comi-hd/reports/vergleich/nachher/raum44_deckung.png` Is until on the
Label line black. Re-measured on the shipped file: 288 x 446 points,
Average brightness 4,36, not black points 15,74 percent, of it green 0, red 0,
White 0 and yellow 489 points. It are so all three fields empty, drawn was only the
Yellow Text. The same pattern in smaller extent at `raum09_deckung.png` (brightness
16,45), `raum15_deckung.png` (17,49) and `raum86_deckung.png` (22,29); usable was
None the four.

### First cause: hd_box and blit were not through the scale divided

`gfx.cpp` Logged the hd-position and the Blit in composite points. The stage dumps
Are around `skala = Dumpbreite / 640` smaller, in this runs factor 2 (Dump 1280 wide,
Game 640). `harness/baseline_auswertung.py` Calculates the correct (`hx = e["hx"] / skala`),
`harness/verify_bilder.py` Not: It has `e["hd_box"]` and `e["blit"]` raw as
Dump coordinates uses. So that lag each window on the double place and was double so
Large, traf so next to the actor.

Proven on the three reliable actors from `work/verify/runs/nach_raum44` (Dump 1280 x 960,
Scale 2, edge 48 points):

```
Akteur      box (roh)     Fenster wie im Skript    Maskenpunkte      Fenster geteilt   hd     8bit   beide
ai=4  cel=8   1944, 724        0 x 284              hd 0    8bit 0        198 x 206   15366  14452  14451
ai=1  cel=34  1224, 396      104 x 299              hd 0    8bit 0        155 x 197    8152   7798   7656
ai=1  cel=22  1156, 576      172 x 432              hd 0    8bit 0        226 x 431   26027  25412  24052
```

Over all four rooms (15 reliable entries) remained 11 window without one single
Mask point; the remaining four met random one part the actor's, what the remainders in
Room 9 and 86 explains.

### Second cause: The type was anyway no room evidence

The fields were on one black reason drawn, only the both masks and the
Overlap. Also with correct windows shows so a image a Silhouette, not the
Room. For a evidence image is the the wrong type, independent from the calculation error.

### Correction and repetition

`harness/verify_bilder.py` Is changed:

1. `hd_box` And `blit` are through `skala` divided, before tailored is.
2. The sheet begins with the whole scene (composite stage 4, 640 wide), actor boxes
   Yellow drawn in and labeled. So that stands the room with figures and objects
   In the image.
3. Per actor follows a field: The on 45 percent darkened scene, above it the
   HD-surface green, the 8-Bit-Silhouette red, the overlap white. The scene remains
   Under the masks recognizable.
4. Empty window are omitted and reported, instead of as black fields to appear.
5. On the end checks the script the average brightness and ends with return value 1, if
   A image under 20 lies.

New computed from the same runs; the composites are in the file size same the
Shipped (1.827.185 / 1.267.758 / 1.197.503 / 1.580.984 Bytes), the runs are so
The same (Binary `work/verify/binary/scummvm-nach`, md5 9ebd7e8a, work tree 82approx6baa):

```
Bild                     Punkte      Helligkeit   Schwelle 20   Felder
raum44_deckung.png       1237 x 494     93,87       bestanden     Szene + 3 Akteure
raum09_deckung.png       2170 x 494     90,87       bestanden     Szene + 5 Akteure
raum86_deckung.png       2417 x 646     59,45       bestanden     Szene + 5 Akteure
raum15_deckung.png        966 x 494     99,63       bestanden     Szene + 2 Akteure
```

Cross-check, that the masks really on the actors lie (window how in the corrected
Script): For ai=1 cel=22 in room 44 lie 24.052 points simultaneous in both masks,
The are 92,4 percent the hd-surface and 94,7 percent the 8-bit-surface. In room 9 are it
At ai=2 cel=5 50.208 from 51.003 (98,4 percent), in room 86 at ai=5 cel=2 9.213 from
10.522 (87,6 percent). This values fit to the coverages in `versatz.json` (0,87 until
0,98), The from the same measurement come from.

The numbers the verification itself were never wrong: `baseline_auswertung.py` Divides the
Raw coordinates through the scale, therefore are dx/dy and the coverage values in `versatz.json`
From this error not affected. Wrong was alone the image, the from the same Dumps
Drawn was.

### No new game call

While this work ran already a measurement run one other map (`scummvm-v44`,
PID 956530, `timeout 400`). It applies a game process simultaneous, therefore was no
Own round started, but from the documented stage dumps new computed. The
Images are so that a evaluation existing raw data, no new measurement run.

### What here not measured was

1. Rooms with reliable entries are 9, 15, 44 and 86. Room 3 has no hd-material
   (Section above), there gives it no coverage image, only the composite.
2. The left field is the composite the run's, no video capture and no recording
   Several images.
3. Scroll positions deeper as xstart 46 remain with the magenta-method not measurable
   (8-Bit-layer complete covers), the concerns also the coverage images.

### Files

```
Neu gerechnet   projects/comi-hd/reports/vergleich/nachher/raum{03_,09_,15_,44_,86_}*.png
Bild E ersetzt  projects/comi-hd/reports/vergleich/frage_E.png
Alte Fassung    projects/comi-hd/reports/vergleich/nachher/raum{09,15,44,86}_deckung_kaputt.png
                projects/comi-hd/reports/vergleich/frage_E_kaputt.png  (nicht geloescht)
Bildgenerator   projects/comi-hd/harness/verify_bilder.py   (korrigiert)
Helligkeit      projects/comi-hd/harness/bild_helligkeit.py  (Schwelle 20, Exit 1)
Farbflaechen    projects/comi-hd/harness/deckung_farben.py   (gruen/rot/weiss, Ueberdeckung)
Fensterprobe    projects/comi-hd/harness/deckung_diagnose.py (roh gegen geteilt, je Akteur)
Laufuebersicht  projects/comi-hd/harness/lauf_uebersicht.py
Laeufe          projects/comi-hd/work/verify/runs/nach_raum{9,15,44,86}/
```

## Object-CULL takes effect only still at FLOBJs (t_e6e97530, comi-build, 25.10.2026)

Addendum to the section above it: The there open left question is with measurement decided.
The pixel comparison against `_hdCleanBackground` runs only still for FLOBJs
(`od.fl_object_index != 0`), So for objects, whose screen position from the Blast-Queue
Comes. For room objects decides the texture comparison, the without reference gets by.

### Measurement: Which check discards in room 61 what

Probe `HD_OBJCULL2` (temporary, again removes), run 17:00, Binary from HEAD `82ca6baa` plus
Probe, `HD_JUMP_ROOM=61 HD_SCROLL_TEST=1 HD_FIXED_DELTA=20 HD_EXIT_AFTER=140`. Per room object
(fl==0) the three instances, counted over all images:

```
obj   Asset                       CULL  davon mit gueltiger  Kasten   gezeichnet
                                        Vorlage / ohne       (diff<2%)
973   hotel-bar-storeroom-door       96     0 / 96              0        0
974   hotel-bar-cushion              96    96 /  0              0        0
977   hotel-bar-recipe-book          96    64 /  0             32        0
996   hotel-bar-portrait             96    15 /  0             81        0
997   tip-jar-animation-object       96    96 /  0              0        0
1003  hotelbar-neon                  47     0 / 47              0        0
1005  hotelbar-hand                 96    64 /  0              0       32
1006  hotelbar-glass                96    64 /  0              0       32
```

Two statements lie in it:

1. The CULL discards the room objects also then, if the reference in the whole box valid is
   (974, 977, 997, 1005, 1006). The is the error from the map.
2. The box comparison below has the same error and is not smaller: He has the
   Recipe book in 32 images and the portrait in 81 images discarded, both with
   `diff=1` From 96 samples. Therefore is he with the same condition limited been.

Without valid reference (`sampled=0`) discarded the CULL the Tor (973) and the Neon (1003). Both
Stand outside the window's: 736..792 and 792..904 room columns, the window shows at
Camera 56 the columns 56..696. They get no blit area and remain unchanged.

### Change

Two conditions in `renderHDComposite` (gfx.cpp, object step):

```
CULL            if (od.fl_object_index != 0) { ... }
Kastenabgleich  if (od.fl_object_index != 0 && _hdCleanValid && ...) { ... }
```

The texture comparison (threshold 35 percent hit against the palette colors the 8-bit-image's)
Remains for all objects aktiv, likewise the inventory detection.

### Acceptance

```
Raum 61, 140 Bilder, Kamera 0 bis 56, Objekt 1005 hotelbar-hand
                          vorher        nachher
Bewertungen im Objektschritt (F=44..139)   96      96
davon gezeichnet                           32      96
Kamera 56 (F=90..139) gezeichnet         10/50   50/50
step2.5 loaded je Bild (ab F=90)             0       8
```

The map names 14 from 68 images at camera 56. In this run begins camera 56 at image 90
And includes 50 images; 10 of it were earlier drawn, not 14. Counted was over
`VERIFY obj=1005` (Debug-Build) and `step2.5 objects: loaded=`.

What in the rendered image happens, on the example cushion (974), image 00030, camera 56:

```
                              vorher          nachher
NCC Kasten gegen HD-Textur      0,140           0,954
NCC Kasten gegen HD-Hintergrund 0,998           0,169
bester Versatz der Textur          -            0 (NCC 0,954 gegen 0,810 bei 1 px)
```

Earlier stand in the box so the hd-background, the cushion was missing in the hd-image. The assumption the
Map, the object textures are from the background cut, hits for this objects
Not to: Cushion 0,138 and Hand 0,217 NCC against the background on the same spot. For the
Hand changes the draw as expected little (0,818 earlier, 0,825 afterwards), for the
Cushion many. Tip-Jar 0,982 at offset 0.

### Cross-checks (unchanged)

```
Raum 25, FLOBJs 105/114/115/116/188/189   CULL/RENDER/loaded/skipped/culled  vorher = nachher
Raum 13                                  CULL 6, culled 30 (Summe)          vorher = nachher
Raum 44                                  CULL 6, RENDER 5, culled 15        vorher = nachher
Magenta-Anteil (HD_TINT_8BIT, Mitte)     13: 0,02  30: 0,09  44: 0,12  47: 0,00
                                         nachher 13: 0,02  30: 0,09 (max 0,10)  44: 0,12  47: 0,00
188/189 (Dialogpfeile)                   Texturabgleich verwirft 74 Bilder, vorher wie nachher
```

### What this measurement not proven

- The numbers apply for room 61 with its six visible room objects. Other rooms with
  Room objects, the own hd-drawings have and in the 8-bit-image covers are, are not
  Measured. There carries alone the texture comparison.
- Image 00030 is a image from the standing camera-phase. The position is there checked, not
  While one movement.
- The comparison the composites earlier/afterwards is only over object boxes evaluated; the
  Eight bit-layer is between the runs not image-identical (animation phase), around 50 until 65
  Points difference in the raw buffer.

### Files

```
Laufskripte   harness/objektpfad/cull_raum61_lauf.sh, cull_raum_lauf.sh
Auswertung    harness/objektpfad/cull_gates_zaehlen.py, cull_objekte_uebersicht.py,
              cull_vergleich.py, objekt_im_komposit.py, objekt_lage_suche.py,
              objekt_textur_gegen_bg.py, objekt_diff_je_kasten.py
Laufdaten     work/cull_t_e6e97530/{probe2,nachher_probe,nachher,raum25_vor,raum25_nach,
              r13_vor,r13_nac,r44_vor,r44_nac}
Binaries      work/engine/scummvm-vor (HEAD 82ca6baa), scummvm-nac (mit Aenderung),
              scummvm-magvor / scummvm-magnac (dieselben fuer die Magenta-Messung)
Bericht       projects/comi-hd/reports/cull-nur-flobj-raum61.md
```

The change is in the tree, not committed (rule: Commit first after kolja's visual check).
`release/linux/scummvm` Is untouched.

## Depth order: HD-costume cuts on the mask layer the actor's from (t_90713baf, comi-build, 25.10.2026)

Finding on the image D the acceptance (Fall A1): The position the figure matches, double drawn is
Nothing more, but the foot stands before the stone wall. In the Original is the spot covers: The
Wall lies there before. The question was not the Zeichenreihenfolge the actors (the matches,
Step 2.6 draws after `sortKey`, see above), but the pixel cut, the the
8-Bit-renderer on the figure applies and the in step 2.6 was missing.

### Cause

`akos.cpp` Cuts each figure pixel for pixel on one mask layer the room's from
(`bompApplyMask`). Which layer the is, stands in the actor: `_forceClip`, And at 100 the
Layer from `getMaskFromBox(_walkbox)`. The 8-bit-renderer paints so only, what not on this
Layer lies; the points behind it remain stand, in the room 44 the stone wall.

Step 2.6 (hd-costumes, `gfx.cpp`, from line 2755) knew this mask not. He painted the
HD-rectangle the costume's complete and last, after the objects. So that covered the hd-foot
The 8-bit-foreground to, the after the Original before belongs.

### Change

The layer selection is from `prepareDrawActorCostume` in a own method moved, so that both
Renderer the same number use:

```
Actor::getClipZPlane()      actor.cpp:2570   (Deklaration actor.h:143)
                            _forceClip, bei 100 getMaskFromBox(_walkbox), begrenzt auf
                            _numZBuffer-1; Rueckgabe 0 heisst "kein Schnitt"
prepareDrawActorCostume     actor.cpp:2605   bcr->_zbuf = getClipZPlane()
```

In step 2.6 is now per pixel the same mask checked (`gfx.cpp:3092` until `3140`):

```
clipZ    = HD_NO_CLIPMASK ? 0 : a->getClipZPlane()
maskOfs  = Spaltenversatz in die Maske, maskBit = Bit im Maskenbyte
je Punkt getMaskBuffer(blitX/scale, (blitY+oy)/scale, clipZ)
Bit gesetzt  ->  Punkt weglassen, Untergrund bleibt stehen
```

Counted is with: Per costume a line `CLIP costume ai=.. akos=.. Cel=.. z=.. Clipped=..
From ..` (nur mit `HD_SPY`), und die Summe des Bildes in der Zeile `step2.6 costumes: ... Masked=`
(`gfx.cpp:3244` Until `3252`). Switch `HD_NO_CLIPMASK=1` places the old state again her;
The same Binary travels so both sides the comparison.

### Measurement

Binary `work/engine/scummvm-z2p` (HEAD `cbb44bee` plus the open changes from
`t_e6e97530` And this task), `HD_JUMP_ROOM=44 HD_FIXED_DELTA=20 HD_EXIT_AFTER=140`,
Room 44, last image F=139. Two runs, the itself only in the switch distinguish:

```
work/fall44/vorher   17:33   HD_NO_CLIPMASK=1   (alter Zustand)
work/fall44/nachher  17:35   ohne               (mit Schnitt)
```

That the both runs the same scene show, is not assumed, but checked. The
Stage dumps and the masks are bytewise same:

```
hd_ref.ppm (8-Bit-Bildschirm)     gleich
hd_step_1_hintergrund.ppm         gleich
hd_step_2_vordergrund.ppm         gleich
hd_step_3_objekte.ppm             gleich
hd_mask_0..3.pgm                  gleich
hd_step_4_kostueme.ppm            UNTERSCHIED   <- nur der Kostuemschritt
```

So that measures the pixel comparison exactly a matter: What step 2.6 differently draws.

Counted in the window around the figure (8 Bit x 285 until 392, y 95 until 484; covers head, body and
Feet, right ends it on the edge the next actor's at x=392):

```
                                vorher      nachher
Figurpunkte im Fenster (Stufe 4 gegen Stufe 3, Schwelle 32)
                                  8381         7974
davon auf Maskenebene 1
(das ist "hinter der Mauer")       407            0
Punkte, die sich zwischen den Laeufen aendern (jede Differenz)
                                     -          500     davon 500 auf Ebene 1, 0 daneben
davon mit hartem Sprung (>=32)       -          408
Kasten der Aenderung                     x8 297..349, y8 291..311
Fusskante der Figur                                  y8 311,5
Mittelfarbe in den 500 Punkten  R 95 G101 B 92   R169 G143 B 89
                                (dunkler Schuh)  (Mauerbraun)
```

The box the change ends at y8 311, so exactly on the foot edge: The difference sits
On the shoe and nowhere otherwise on the figure. That the points earlier really before the wall stood
And not random differently colored were, shows the mid color: Earlier shoe dark, afterwards
The brown the wall next to it.

That the figure in the Original there at all not stands, says the 8-bit-layer itself: From 26.065
8-Bit-points in the window lie only 175 (0,7 percent) on layer 1. The 8-bit-renderer paints the
Figure there so not.

The layers 1 and 2 are in the figure window congruent (0 points difference, in the whole image
478). The assignment "figure to layer 1" carries therefore also then, if a other layer
Pulled is.

The counter the Engine over all 96 images with costume (F=44 until 139):

```
ai= 1 akos=0002 Ebene 1   je Bild 1680 von 174460 Punkten (1,0 %)   cels 22
ai= 4 akos=0251 Ebene 2   je Bild 40273 bis 40409 von 379392 (10,6 %)  cels 10, 11, 91
ai=17 akos=0253 Ebene 3   je Bild 26447 bis 40711 von 988256 (4,1 %)  cels 0 bis 29
```

The value for the player figure (ai=1) is in all 96 images the same: 1680 points the
Costume rectangle lie on its layer. The counter names points with opacity larger null;
In the image F=139 change of it 500 the image at all, 408 with hard color jump, and this 500
Lie all in the box y8 291..311, so on the foot. The remaining 1180 are not
Broken down (points, whose Zeichenergebnis the base equals; the mask hits also
Semi-transparent seam spots).

In the whole image change itself 21.397 points (each difference, the same threshold how the 500). 500
Of it lie in the figure window, further 8.180 on layer 1 outside the window's and 12.717
Outside from layer 1. The both last groups belong to the other actors, the now
On their own layers 2 and 3 cut are; the layers lie almost congruent (in the
Whole image 478 points difference). Whether there correct cut is, is not individually
Checked.

### Acceptance

```
Bild   projects/comi-hd/reports/vergleich/z_raum44.png
       oben ganze Figur vorher/nachher, unten der Fuss 8-fach vergroessert,
       Fusskante rot, Maske magenta; Zahlen unter der oberen Reihe
```

Visual check the image's: Earlier stands the black shoe over the rounds brick, afterwards
Is he on it cut off and the stone is whole to see. The other foot and the remainder the
Figure are unchanged, the figure points sink around exactly the 407 points.

### What this measurement not proven

1. Measured is a image (F=139) in one room (44). The 140 images the run's are run,
   On stages dumped is only the last.
2. The cut acts now in all rooms on all actors. Other rooms are not measured.
   A spot, on the a figure before one foreground object stands and there points loses,
   The they after the Original show would have to, is so that not excluded; the mask is
   The same how in the 8-bit-renderer, but the hd-costume is larger as the 8-Bit-Silhouette
   And protrudes on spots in the mask, on those the 8-bit-renderer nothing to cut had.
3. The 1180 masked points without visible change are not broken down.
4. The both runs are not in all images in the same animation phase: In 14 images
   (F=50, 51, 64, 65, 78 until 81, 102 until 117) stands a other cel-index for the head (34
   Against 415), and the line `step2.6b ui-overlay` reports 398 against 350 points. At F=139 are
   The cel-indizes same, and the stages 1 until 3 are bytewise same; the pixel comparison is
   Therefore clean, the remaining images the run's work but not as pair comparison.
5. Not checked is, whether the cut the figure on spots thins out, on those they stand
   Remains, because the hd-drawing there over the 8-bit-figure goes beyond (wider shoulders,
   Longer coat). In the room 44 lies the change complete in the mask area.

### Files

```
Aenderung      scummvm/fork/engines/scumm/actor.h:143, actor.cpp:2570 und 2605,
               gfx.cpp:3092 bis 3140 (Schnitt), 3244 bis 3252 (Zaehler)
               (Zeilennummern nach Status 25.10.2026 17:56; an derselben Datei arbeitet eine
               weitere Aufgabe, die Nummern verschieben sich dadurch)
Messlaeufe     projects/comi-hd/work/fall44/{vorher,nachher}/
Binary         projects/comi-hd/work/engine/scummvm-z2p
Vergleichsbild projects/comi-hd/reports/vergleich/z_raum44.png
Auswertung     projects/comi-hd/harness/z_auswertung.py   (messen, bild: Zahlen und Bild)
               projects/comi-hd/harness/z_details.py      (Ebenen, Kasten, Restprobe)
               projects/comi-hd/harness/z_schwelle.py     (Aenderung je Schwelle)
               projects/comi-hd/harness/z_clip_log.py     (CLIP-Zeilen je Akteur)
               projects/comi-hd/harness/z_gesamt.py      (ganzes Bild, gleiche Schwelle)
               projects/comi-hd/harness/z_untergrund.py   (Stufe 4 gegen 1/2/3)
               projects/comi-hd/harness/z_ganze_figur.py  (Zaehlung im Kostuemrechteck,
                                                          durch den Nachbarakteur verunreinigt)
               projects/comi-hd/harness/z_bbox.py, z_zeilen.py, z_bild_check.py
                                                          (Hilfsproben: Umriss, Zeilenprofil,
                                                           fertiges Bild)
```

The change is in the tree, not committed (rule: Commit first after kolja's visual check).
`release/linux/scummvm` Is untouched.

## High rooms, scrolled rooms and the two dy-outlier (t_38e44d85, comi-build, 25.10.2026)

Addendum to the independent verification further above. There remained four points open: High
Rooms, the complete figure in the scrolled room, a fifth measurable room (room 3 has no
HD-material) and the two dy-outlier (1,5 and 2,0 game pixels). All four are now
Measured. On the Code changes itself nothing, the anchor from `82ca6baa` remains how he is.

### Measurement setup: 8-bit-mask without Magenta

So far applied: 8-Bit-Silhouette = Magenta in stage 2 (`HD_TINT_8BIT`), hd-surface =
|Stage 4 - stage 3|. The has a hard limit: Overlaps the hd-costume the 8-bit-figure
Complete, is no Magenta more to see, and exactly there stand so far "a side almost
Empty" (the was the reason, why depth scroll positions and room 61 not measurable were).

Now: 8-Bit-Silhouette = |stage 2 - stage 1|, so the 8-bit-layer itself, independent
Of it, what later overlaid is. Everything other remains: Window around the blit-rectangle,
Cross-correlation, conversion composite point to game pixels (factor image width/640).
Additional is per entry counted, how many shifts 98 percent the maximum
Reach (`peak`). The count grid depends on the search radius: `ST38_RADIUS` Is the radius in
Game pixels, the tool calculates it with the image factor (in this runs 2, so two
Pixels per game pixels) around, and counted is a square from
(2 * Radius_in_pixels + 1)^2 spots. Standard radius 12 yields 49x49 = 2401 spots,
Radius 40 yields 161x161 = 25921, radius 350 yields 1401x1401 = 1.962.801. `peak` Is
Therefore only together with the radius readable: A sharp peak (1 from 2401) means, the
Position is eindeutig; a large `peak` means, the maximum is flatter as a pixel.
The 625 in the tables further below comes from `st38_profil.py`, the not scaled and
±12 pixels = 25x25 = 625 spots counts; the is a narrower grid and not with the
`peak`-Column from `st38_auswertung.py` to confuse.

Cross-check the new tool on the old runs: Room 9 all entries 0 until 1 game pixels,
Room 44 ai 4 cel 8 dy 2,0, room 15 ai 4 cel 68 dy 1,5, everything how in the verification above.
The method invents so no new numbers, they makes only the earlier covered cases
Measurable.

Result in the afterwards-stand, 18 reliable entries over six rooms (9, 13, 15, 44, 77, 86):
dx lies everywhere between 0,0 and 1,0, dy in 16 cases between 0,0 and 1,0 and in two
Cases at 1,5 and 2,0 (the both plateau cases further below). In addition comes the entry from
The scrolled room 61.

```
Auswertung      projects/comi-hd/harness/st38_auswertung.py   (Maske, Versatz, peak)
Tabelle         projects/comi-hd/work/verify/st38/tabelle.csv  (18 belastbare Eintraege nachher,
                                                               erzeugt mit ST38_RADIUS=40, peak von 25921)
Hochraum vorher projects/comi-hd/work/verify/st38/hoch77_vorher.csv
                                                               (ST38_BAND=1 ST38_RADIUS=350, peak von 1.962.801)
Einzelprofil    projects/comi-hd/harness/st38_profil.py        (Plateau, Kanten)
Empfindlichkeit projects/comi-hd/harness/st38_empfindlich.py   (Deckung bei erzwungenem Versatz)
Magenta         projects/comi-hd/harness/st38_magenta.py       (Stufe 4, wie magenta_check)
Lauf            projects/comi-hd/harness/st38_lauf.sh <raum> <n|v> <ziel> [VAR=WERT ...]
Walk            projects/comi-hd/harness/st38_walk.sh <raum> <n|v> <ziel> <x> <y>
```

The older `hoch77.csv` (17:36) comes from one tool version, the the 8-bit-mask still
Not on the blit-rectangle limited: There stands `flaeche_8bit` 7644 and `deckung_8` 0,39,
With the current tool are it 3236 and 0,92 (so also in `tabelle.csv`). Its lines are
Through `tabelle.csv` (afterwards) and `hoch77_vorher.csv` (earlier) replaces.

Binaries: `scummvm-38n` (md5 81759d73) and `scummvm-38v` (md5 0260af89), copies from
`scummvm-nach` (9ebd7e8a, Stand `82ca6baa`) and `scummvm-vor` (424a741d, `82ca6baa` with
`gfx.cpp` From `12f1a869`) with own capture paths (prefix 38n/38v). Necessary, because
Several tasks simultaneous in the same tree run and otherwise in the same dump files
Write.

### High rooms: Room 77 (987 lines, window sdTop 507)

The Fix changes in rooms, the higher are as the screen, the vertical semantics:
Earlier `camera._cur.y` (window center), now `sdTop` (window start). Room 77 is a such
Room with hd-material, the in the jump run usable is (640x987, background `0077_skulisle`).

```
Stand    Akteur                     Pfad        Blit     dx    dy    Deckung  peak
vorher   ai 9  akos 0380 cel 3      komplett    216x600   0,0  +240,0   0,89     1
nachher  ai 9  akos 0380 cel 3      komplett    216x600   0,0    0,0    0,89     1
nachher  ai 1  akos 0002 cel 22     gliedmassen  33x87    0,5    0,5    0,87     5
```

Earlier stand the hd-costume 240 game pixels to high, the maximum is in the process eindeutig
(1 from 1.962.801 shifts reaches 98 percent, `ST38_BAND=1 ST38_RADIUS=350`, grid
1401x1401), it is so no plateau-effect. Afterwards 0,0 in both axes, also with
Sharp maximum (1 from 25921 at `ST38_RADIUS=40`, grid 161x161; with the standard radius
12 would be it 1 from 2401). The 240 are the difference between `sdTop` 507 and the value, the
The old version subtracted.

The earlier-run has at all no reliable entries in the normal window, because the 8-bit-figure
240 lines deeper stands as the hd-surface: With the standard radius 12 comes there only "a
Side almost empty" out, it gives so no `peak`-value. Measured was he therefore with
Extended search window over the full image height and radius 350, proven in
`work/verify/st38/hoch77_vorher.csv`. The large radius is in the process no convenience: At
`ST38_RADIUS=175` Covers the window only 1284 the 8624 points the 8-bit-figure from and the
Correlation delivers dy -86 at coverage 0,21, at `ST38_RADIUS=225` are it 2976 points and
dy -136 at 0,71. First 350 contained the whole figure (8624 points, coverage 0,89).

Visual image: `projects/comi-hd/reports/vergleich/raum77_hoch_vorher_nachher.png`
(The same crop, left hd-figure high over the 8-bit-figure, right congruent).

### Complete figure in the scrolled room: Room 61 (xstart 210)

`HD_FIX_CAMERA` Works for this proof not: The camera-tracking the Engine
Overwrites the value in the same image. In room 44 set on 200 came as xstart 8 out.
The Scroll arises only, if the Ego runs, so over the fifo-command `walk`.

Run: Room 61 (1024x480), `walk 600 200`, `HD_EXIT_AFTER=213`, Dump in the image 212 at
xstart 210. Guybrush is there as whole figure drawn (a entry, akos 0002,
Cel 670, Blit 304x957).

```
Akteur                   Pfad      Blit     dx    dy   Deckung HD->8-Bit  8-Bit->HD  peak
ai 1  akos 0002 cel 670  komplett  304x957   0,0   0,0   0,53              0,82       2
```

The coverage "HD on 8-Bit" is here lower as at the small figures, because the
HD-surface larger is as the 8-bit-figure (area ratio 0,65); decisive is,
That 82 percent the 8-bit-figure at shift null covers are and the peak with
2 from 25921 shifts eindeutig is (`ST38_RADIUS=40`, grid 161x161).

Sensitivity the same measurement (column "coverage 8-Bit on HD" from
`st38_empfindlich.py`, In brackets the same offset as "coverage HD on 8-Bit"):
dx 0: 0,82 (0,53); dx -10: 0,62 (0,40); dx +10: 0,52 (0,33); dx -100: 0,59 (0,38);
dx +100: 0,48 (0,31); dx -210: 0,30 (0,19); dx +210: 0,22 (0,14).
Both directions are getrennt specified, because the window around the figure not symmetric
Lies; the earlier here named number 0,22 applies only for +210.
A error in size the camera offset would be on this spot so not to overlooked.

Limit: For this room gives it no clean earlier/afterwards-pair. The Walk depends on the
Wall clock, `HD_FIXED_DELTA` places only the game step fixed, and the earlier-run landed at
xstart 274 with one other Pose (cel 675). The earlier/afterwards-evidence for the scrolled
Fall remains therefore room 44 (46 game pixels, see verification above); room 61 proven the
Position in the scrolled room in the afterwards-stand.

The earlier "scroll"-runs with `HD_SCROLL_TEST` are for this question unusable: In
`work/verify/runs/nach_raum{15,44,86}_scroll` Comes no reliable entry out, mostly
Stands "a side almost empty", the 8-bit-layer lies there not in the same window how the
HD-surface.

Visual image: `projects/comi-hd/reports/vergleich/raum61_scroll_komplett.png`
(Red 8-Bit, green HD, yellow coverage: The figure is largely yellow, on the edges
Remain red/green seams, because HD- and 8-bit-outline not identical are).

### Fifth room: Room 13

Room 3 has no hd-material (`hd/backgrounds` without 0003), therefore room 13 as replacement
(640x480, plan maps-scene, 349 costume files).

```
Stand    Akteur                   Pfad         Blit        dx    dy   Deckung  peak
nachher  ai 17 akos 0063 cel 53   komplett     2508x1100   0,0   0,0   0,85     1
nachher  ai 1  akos 0064 cel 16   gliedmassen    26x67     1,0   0,0   0,98     4
vorher   ai 17 akos 0063 cel 53   komplett     2508x1100   0,0   0,0   0,85     1
vorher   ai 1  akos 0064 cel 16   gliedmassen    26x67     1,0   0,0   0,98     4
```

Earlier and afterwards are point for point identical, how it be must: Room 13 has
xstart 0 and sdTop 0, the Fix may there nothing change. So that are after the Fix six
Rooms with reliable numbers measured (9, 13, 15, 44, 61, 86) plus room 77 as high room.

Visual image: `projects/comi-hd/reports/vergleich/raum13_deckung.png`.

### The two dy-outlier: Plateau, no offset

```
Fall                     Spitze        Verschiebungen mit >=98 %   Oberkante   Profil dy -3 .. +3
Raum 15 ai 4 cel 68      0,971 @ dy +1,5      46 von 625            0,0 Spielpixel  0,875 ... 0,971 ... 0,964
Raum 44 ai 4 cel  8      0,981 @ dy +2,0      74 von 625            0,0 Spielpixel  0,887 ... 0,981 ... 0,978
```

In both cases lies the top edge both surfaces exact on top of each other, and the coverage
Changes itself between dy 0 and dy 3 around fewer as three percentage points. The peak value is
So not resolvable; 1,5 and 2,0 are the center one Plateaus, not a offset.

The 625 in this table comes from `st38_profil.py`, the its search edge not scaled and
±12 pixels = 25x25 = 625 spots counts. In `tabelle.csv` stand for the same two
Entries 137 and 44, because this table with `ST38_RADIUS=40` creates was (grid
161x161 = 25921 spots). The numbers contradict itself not, they count in different
Windows; for the plateau-statement is the narrow grid the meaningful, because a
Plateau there at all first stands out.

To the comparison a real error in the same measurement: Room 77 earlier has the peak at
dy 240 with 1 from 1.962.801 shifts (radius 350, full image height), room 77 afterwards at
0,0 with 1 from 25921 (radius 40, 161x161). A real offset sees in this evaluation
Sharp from, a raster difference flat.

The bottom edge differs in both cases around 6 game pixels, because the 8-bit-figure there
Shadow and cut brings along, the the hd-costume not has. The is Form, not position,
And goes in the cross-correlation as wider foot a.

Visual images: `projects/comi-hd/reports/vergleich/raum15_ausreisser_dy.png`,
`projects/comi-hd/reports/vergleich/raum44_ausreisser_dy.png`.

### magenta_check

Magenta is here from stage 4 the run's counted (after the hd-costumes), the is the same
Mass how the magenta_check the earlier maps: Visible 8-bit-graphic in the finished composite.
Cross-check on room 44 with the same calculation: Earlier 2,09, afterwards 0,12, identical with the
Verification above.

```
Raum  vorher  nachher  Anmerkung
44    2,09    0,12     Fix wirkt, 8-Bit-Ebene wird jetzt bedeckt
13    0,02    0,02     unveraendert (keine Kamera)
77    0,00    0,00     das grosse Overlay-Kostuem 0376 deckt die 8-Bit-Ebene in beiden Staenden zu
61    -       0,27     kein Paar, siehe oben (verschiedene Scrollstaende)
30    -       0,10     Raum nicht verwertbar, Akteure ausserhalb des Bildes
9, 15, 86      unveraendert 0,02 / 0,01 / 0,03 wie in der Verifikation
```

### What open remains

1. The complete figure in the scrolled room is only in the afterwards-stand measured; a pair
   Fails on the not reproducible walk-clocking.
2. Room 61 delivers only one usable entry. The remaining actors stand there on the
   Image edge or are so small, that under 30 points in the window lie.
3. Deeper scroll positions as xstart 210 are without Walk not reachable, `HD_SCROLL_TEST`
   Remains unsuitable.
4. Room 3 is still without hd-material and so that not measurable; room 13 replaces it.

## Room 44: Depth source are the mask layers, two address error fixed (t_e0e43766, comi-build, 25.10.2026)

Task was, the Zeichenreihenfolge in the composite not per room to set, but from the
Game data derive: What in the 8-bit-image front lies, must also in HD front lie.

### The source the depth information

They stands not in one object table and not in the sortKeys, but in the
**Mask layers the room's** (z-buffer). The 8-bit-renderer cuts each figure point for
Point on the layer from, the its Walkbox assigns:

```
Akteur   _zbuf           actor.cpp:2570  getClipZPlane() (aus _forceClip bzw. getMaskFromBox(_walkbox))
Zeichner akos.cpp:773    bdd.maskPtr = getMaskBuffer(0, 0, _zbuf)
Pruefung bomp.cpp:327    bompApplyMask(line_ptr, mask, maskbit, width, 255)
Adresse  bomp.cpp:256    maskbit = revBitMask((bd.x + clip.left) & 7)
         bomp.cpp:258    mask = maskPtr + bd.y*numStrips + (bd.x + clip.left)/8
```

So that is "box back, figure before, cannons whole front" not to guess: Cannons and wall
Are exactly the spots, on those the layer set is. The hd-background needs no
Own order, he is the room image. Objects with hd-texture brings the object step (2.5)
With, objects without hd-texture must from the 8-bit-layer come (`hdMissingMask`,
gfx.cpp:1751). Depth and order come so that complete from the game data, without
Room table.

### Error 1: The mask was a machine column next to it read

The costume cut from t_90713baf read the layer over `ScummEngine::getMaskBuffer(x,y,z)`.
The function adds `vs->xstart` and divides the **total** from (gfx.cpp:4381), drawBomp divides
getrennt: `xstart/8 + Spalte/8` (bomp.cpp:258). At `xstart = 46`, no multiple from 8,
Lies the until to a machine column next to it. Room 44 has exactly this offset.

```cpp
// vorher  (gfx.cpp, Kostuemschritt)
const int stripFirst = (blitX / scale + vs->xstart) / 8;
maskOfs[ox] = (x8 + vs->xstart) / 8 - stripFirst;
// jetzt, bitgleich zu drawBomp
const int stripBase = (int)vs->xstart / 8;
maskRow = _gdi->getMaskBuffer(stripBase + ((blitX / scale) >> 3), (blitY + oy) / scale, clipZ);
maskOfs[ox] = (x8 >> 3) - ((blitX / scale) >> 3);
maskBit[ox] = revBitMask(x8 & 7);
```

The same addressing uses now also the mask capture `hdDumpMaskPlanes`
(HD_DUMP_MASK=1), otherwise measures the image a other layer as the renderer reads, and the
Stage dump is with `HD_DUMP_FULL=1` in full resolution written.

### Error 2: The own 8-bit-seam applied as "content below"

The branch for transparent costume points fetches the hd-background only back, if
Below no 8-bit-foreground lies (`foregroundBelow`). The 8-Bit-Silhouette the same
Figure counts there as foreground, therefore remained around each figure a seam from 8-bit-pixels
Stand, as soon as the HD-Silhouette a pair points next to it lies. New is a owner map:
Step 2 notices itself per 8-bit-point, which actor it with its rectangle covers
(`hdActorMap`, From `getPos()`, `_width`, `_top`, `_bottom`, so from game data). Belongs the
Point same actor, comes the hd-background back; foreign content (other figure,
Object without hd-image) remains stand.

Switch: `HD_NO_CLIPMASK=1` (Cut from), `HD_NO_RING=1` (seam-withdrawal from),
`HD_NO_ACTORMAP=1` (Owner map from), `HD_DUMP_FULL=1` (stages in full resolution).

### Measurement: Three runs, a image, full resolution

All runs with `HD_JUMP_ROOM=44 HD_FIXED_DELTA=20 HD_EXIT_AFTER=140 HD_DUMP_AT=100
HD_DUMP_FULL=1 HD_DUMP_MASK=1 HD_TINT_8BIT=1`, same Binary
(`work/engine/scummvm-z44`, md5 b821ce49). The stages 1 until 3 are between "clip" and "new"
Byte-identical (md5 from7c39f6/b5b3c319), the comparison stands so on same image.

```
                                    alt        clip       neu
Figurpixel ueber der Mauer         1400          0          0    (Kostuem in Maske 1)
Kanonen/Kiste in Maske 2          26359          0          0    (Kostuem in Maske 2)
8-Bit-Rest gesamt                  6611       9077       6847    (magenta nach Stufe 4)
  davon im Figurenfenster          6542       6624       4397
  davon Kanonen/Kiste                69       2373       2370
  davon Schiff/Wasser                 0         80         80
```

Two statements lie in it:

1. **Both depth questions are with 0 answered.** no point the hd-costume's lies more in
   One set mask: The foot stands behind the wall, the cannons along with box stand before
   The sitting pirates and before the player figure. The order comes alone from `_zbuf`.
2. **The 8-bit-remainder in the figure window falls around 33 percent** (6542 on 4397 points, full
   Resolution; the are 409 on 275 8-bit points). He is not null, because the hd-costume on
   Edges semi-transparent is and because step 2.6b the 8-bit-layer outside the
   Actor boxes deliberate again traces.

The 2370 points in the cannon window are **no** error: The three room objects 848/849/850
(Box, cannon) have no hd-texture (section "object-path room 44"), its 8-bit-version
Is the single, the it gives. Earlier lay they under the costume the sitting pirates, now
Before, how in the Original.

### What here not measured was

1. A image, a camera (46), a point in time (`HD_DUMP_AT=100`, image F=139). Other spots
   In room 44 and the rooms 40 until 43 are not re-measured.
2. The numbers are points the composites (2560x1920), not 8-bit points; for the comparison
   With earlier sections through 16 parts.
3. Whether the eye the remainder from 4397 points sees, is not checked; the sheet shows it
   magenta marked.
4. Proven is, that the renderer now the same address reads how drawBomp, not that each
   COMI-mask the same meaning has. Rooms with `xstart` as multiple from 8 were from the
   Address error anyway not affected.

### Files

```
Bild mit markierten Bereichen  projects/comi-hd/reports/vergleich/z_raum44_nachher.png
                               .../z_raum44_nachher_einzeln.png
Laeufe (volle Aufloesung)      projects/comi-hd/work/t_e0e43766/{alt,clip,neu}/
Aenderung                      scummvm/fork/engines/scumm/gfx.cpp (Kostuemschritt,
                               hdActorMap in Schritt 2, hdDumpMaskPlanes, hdDumpStep)
Laufskript                    projects/comi-hd/harness/z44_lauf.sh (eigene cwd + Dumps)
Auswertung                     harness/z44_nachweis.py (die zwei Nachweiszahlen + Bild),
                               z44_stufen.py, z44_messung.py, z44_versatzfenster.py,
                               z44_ausschnitt.py, z44_png.py, z44_blatt.py
Binary                         projects/comi-hd/work/engine/scummvm-z44
```

**Overlap:** the mask cut itself comes from the parallel running map
t_90713baf (same work tree, same file gfx.cpp). This map has whose addressing
Corrected and the seam adds. The change is in the tree, not committed.

## Mask accuracy room 44: The foot before the masonry (t_85c519f8)

Feedback was: The foot is behind the wall, but the covering mask hits the
Outlines not, a remainder the foot remains visible. Measured on one image (F=139, camera
xstart=46, full resolution 2560x1920, `HD_FIXED_DELTA=20`, **a** Binary with switch, so that
The both runs until on the switch identical are).

### The three suspect cases the task, individually checked

1. **Blurring: No.** the mask is bitwise read (`maskOfs`/`maskBit` per column,
   A Bit per 8-bit point) and through integer scaling on 4x4-blocks shown
   (`gfx.cpp`, Costume step). It gives no intermediate step, the smooth could.
2. **Offset: No.** the 8-bit-trace in 8-bit points around -3 until +3 shifted and the
   Overlap with the painted costume points counted: Best result at 0,0 with 124.791
   From 205.355 points (60,8 percent), per a point next to it 121.366 (-1,0) and 119.426 (0,-1).
   The mask is besides bit-identical to `drawBomp` addressed (Byte `xstart/8 + Spalte/8`,
   Bit `revBitMask(Spalte & 7)`): In the old calculation over `ScummEngine::getMaskBuffer`
   lag the result from `(xstart & 7) + (Spalte & 7) >= 8` a machine column next to it.
3. **Only the figure, not the costume surface: Yes, the is the cause.** the hd-costume paints
   Points, the no basis in the 8-bit-layer have: 205.355 painted points, of it
   **80.564 without 8-bit-point on the same spot** (tolerance 0) and **57.454 without 8-bit-point
   In the square from one point all around** (tolerance 1, rule the Engine). The mask covers this
   Spots not from, because there at all no foreground stands, the the 8-bit-renderer cuts off:
   It is masonry, the in the background lies and therefore not in the mask appears. The
   Costume-pixel paints so its own surroundings (edge the cel-rectangle, recorded
   Background) over the masonry.

### Discarded cause: The filling the alpha-holes

`hdFillAlphaHoles` Filled each transparent point with two covering neighbors, on each
Stair step one slanted outline so also the point outside, with three passes until
To three points increase. As own fix-version built (flood fill, only from inside
Enclosed holes): 911 on **901** points on masonry, 3.014 hd-points in the whole image
Changed. So that is the filling as main cause **excluded**, not the explanation.

### Fix (in the work tree, not committed)

- Step 2 writes per 8-bit point with, whether the 8-bit-renderer there painted has
  (`hdFg8Map`, Storage as `hd_fg_8bit.pgm` at `HD_DUMP_MASK=1`).
- Step 2.6 cuts the costume on it from: `HD_CLIP_8BIT=1`, Tolerance in 8-bit points
  Over `HD_CLIP8_TOL` (Standard 1). Without the environment variable ratio itself the Build how
  So far, therefore are both versions the same Build. Checked is on presence
  (`getenv("HD_CLIP_8BIT") != nullptr`), So switches also `HD_CLIP_8BIT=0` the cut a;
  To the disable the Variable omit.
- The count stands as `sil8` in the line `CLIP kostuem` (`hd_state.log`).

### Numbers

```
Ausschnitt Fuss/Mauer (8-Bit x 290..344, y 278..321; Aufruf halboffen
290 345 278 322), Toleranz 1 (Regel der Engine)
  vorher   6.737 gemalte Punkte, davon    342 ohne 8-Bit-Grundlage
  nachher  6.395 gemalte Punkte, davon      0 ohne 8-Bit-Grundlage
derselbe Ausschnitt, Toleranz 0 (streng, ohne Aufweitung)
  vorher   6.737 gemalte Punkte, davon    981 ohne 8-Bit-Punkt an derselben Stelle
  nachher  6.395 gemalte Punkte, davon    639
ganzes Bild, Toleranz 1
  vorher  205.355 gemalt / 57.454 ohne Grundlage
  nachher 147.901 gemalt /      0 ohne Grundlage      (alle Fehlpunkte weg)
ganzes Bild, Toleranz 0 (strenger Massstab ohne Aufweitung)
  vorher  80.564 ohne Grundlage   nachher 23.110 (der ausgelieferte Schnitt arbeitet mit einem Punkt Toleranz)
Spielerfigur akos=2, F=139
  1.127 Punkte am Silhouettenschnitt, 1.775 am Maskenschnitt (unveraendert)
Stufen 1, 2, 3 und die 8-Bit-Referenz: 0 abweichende Punkte zwischen beiden Laeufen
```

What the tolerance 1 stand leaves, stands in the crop numbers: Strict measured (tolerance 0)
Paints the costume after the cut still **639** points without 8-bit-point on exactly the same
Spot, earlier 981. This 639 points lie at most one 8-bit point next to one
8-Bit-point; the cut with tolerance 1 removes so that exactly the 342 points, the further way
Lay (981 - 639 = 342, the same number, the before the cut at tolerance 1 remaining remained).
At `HD_CLIP8_TOL=0` remained this 639 points on the Stand from step 3, so on the
Composite before the costumes: Re-measured on the same points
(`maske_toleranz0_untergrund.py`) is the 386-times hd-background/object layer and 253-times
The upscaled 8-bit-image. A continuous point wider 8-bit-edge would be it so not;
How the version with tolerance 0 looks, is not object this measurement.

With the rule the Engine (tolerance 1 = square from one 8-bit point all around) is the number
null, in the crop how in the whole image; the target the task is so that reaches. A version
With `HD_CLIP8_TOL=0` is for the acceptance not necessary. The earlier on this spot claimed
Side effect this version (a point wider 8-bit-edge around each figure) is in this
General Form not proven; what on the 639 points would stand, stands in the paragraph above it.

The earlier numbers this list (367, 25, 58.462, 1.008) were a measurement error, no
Engine-behavior: `scipy.ndimage.binary_dilation` Takes without `structure` one cross-core with
Four neighbors, the at the widen the corners omits. The Engine checks a full square
(`gfx.cpp`, Step 2.6: `dy` And `dx` per `-clip8Tol..+clip8Tol`). The three evaluation scripts
(`maske_silhouette.py`, `maske_blatt2.py`, `maske_ausschnitt_zaehlung.py`) run now with
Same square and deliver the numbers above. All three import `scipy.ndimage` hart:
Is missing scipy, break they with `ImportError` from, instead of still without dilation to compute and
Tolerance-0-numbers under the label "tolerance 1" output. In the both scripts, the the
Tolerance as argument take (`maske_silhouette.py`, `maske_ausschnitt_zaehlung.py`), is they
Not unchecked on `binary_dilation` passed on: `iterations=0` Means at scipy not
"no dilation", but "widen until no change more" and allows so that each
Pixel; at tolerance 0 is the dilation therefore skipped. `maske_blatt2.py` Has the
Tolerance as fixed constant 1. The specification is in `maske_silhouette.py` tolerance 0 (strict
Version), in `maske_ausschnitt_zaehlung.py` tolerance 1; the numbers above are all with
Explicit argument creates.

### Limits this measurement

1. A image, a camera (46), a point in time (F=139) in room 44. Other spots the room's and
   Other rooms are not re-measured.
2. The numbers are points the composites (2560x1920), not 8-bit points; for the comparison
   With earlier sections through 16 parts.
3. Scale is the rule the Engine (square, tolerance 1). With the cross-core from scipy
   Would be it 367 in the crop and 1.008 in the image; this core forms the Engine not from.
4. The work tree contains to this point in time also the unversioned object order-
   Change one parallel running map (object.cpp, scumm.h, gfx.cpp). The measurement depends
   Not of it from, because both runs the same Binary use and itself only in the switch
   Distinguish.

### Files

```
Bild                      projects/comi-hd/reports/vergleich/maske_fuss_vorher_nachher.png
Laeufe                    projects/comi-hd/work/fall44/s8b_aus (ohne Schnitt),
                          .../s8b_clip (mit Schnitt)
Aenderung                 scummvm/fork/engines/scumm/gfx.cpp
                          (hdFg8Map in Schritt 2, Silhouettenschnitt in Schritt 2.6,
                           hd_fg_8bit.pgm in hdDumpMaskPlanes)
Binary                    projects/comi-hd/work/engine/scummvm-maske8
Laufskript                projects/comi-hd/harness/maske_lauf.sh (eigener Aufnahmeordner
                          je Lauf), maske_wartelauf.sh (wartet auf freien Motor)
Auswertung                harness/maske_silhouette.py (Zahl ohne 8-Bit-Grundlage),
                          maske_versatz.py (Versatzmessung), maske_streuung2.py,
                          maske_ausschnitt_zaehlung.py, maske_blatt2.py (Bild),
                          maske_toleranz0_untergrund.py (Untergrund an den streng
                          verletzten Punkten), maske_vergleich.py (Determinismus),
                          maske_spur.py, maske_blatt_pruefen.py (Blatt gegen die
                          Laeufe pruefen)
Bild md5                  6f4af59dc6a73de0d14313739d739168 (2664x734, 3 Bahnen
                          880x704, Kopf 30, Abstand 12; Zoom 4x HD, 16x 8-Bit)
Kopfzeile Bahn 2          "rot = 342 im Ausschnitt (57.454 im ganzen Bild)",
                          Bahn 3 "rot = 0 im Ausschnitt (0 im ganzen Bild)";
                          die roten Punkte im Bild sind immer die des Ausschnitts
```

## HD-objects in the order the 8-Bit-Zeichenwarteschlange (t_from8b98de, comi-build, 25.10.2026)

Task was, the hd-object layer in the order to draw, in the the 8-Bit-Engine its
Objects draws, instead of in one own fixed order (background, objects, figures).

### The 8-Bit-Engine sorted not after depth

The depth one object's is the position its **last** Zeichenaufrufs. Two spots call
`drawObject`, And both count:

```
drawRoomObjects   object.cpp:644   absteigender Index (COMI, version 8), nur Objekte mit
                                   gesetzter Zustandsmaske
processDrawQue    object.cpp:1244  in der Reihenfolge von _drawObjectQue, gefuellt von
                                   addObjectToDrawQue (object.cpp:1254) aus setObjectState
                                   (object.cpp:1759)
```

A object, the a script with `setObjectState` touches, is so after all room objects
Drawn and lies so that above, also if be index the highest is. Exactly there is the
Index order wrong, and only there. A depth table gives it in the game data not.

### Implementation

```
object.cpp  hdStampObjectDraw(obj)     nach den Sichtbarkeitspruefungen, direkt vor dem Malen
object.cpp  hdResetObjectDrawStamps()  beim Raumwechsel (Aufruf gfx.cpp:2141)
gfx.cpp     Schritt 2.5                aufsteigend nach Stempel; nie gezeichnete Objekte
                                       fallen auf die alte Indexordnung zurueck
Schalter    HD_OBJ_QUEUE=0             alte Ordnung im selben Bau, fuer die Gegenprobe
Spur        HD_TRACE_DRAW=1            "8BITDRAW oi=.. nr=.. state=.." je Aufruf,
                                       "QORDER .. reihenfolge=oi=obj/stempel" je Bild
                                       mit Zeichenaufrufen
```

### Test tool for the state change (HD_QUEUE_TEST=<Objektnummer>)

In one jump run run the room scripts not, therefore remain almost all room objects on
`state=0`. What a script with `setObjectState` does, solves therefore the main run from: The object
Comes in the sign-queue and is from `processDrawQue` last drawn. Without this
Medium would give it only the Fall "all objects in index order", and the distinguishes the both
Orders not.

### Measurement room 61, two runs the same Binary

```
Binary    projects/comi-hd/work/engine/scummvm-zqueue (md5 e57ff8df2a93d3b1ceb26521a6f19bfe)
Lauf      HD_JUMP_ROOM=61 HD_FIXED_DELTA=20 HD_EXIT_AFTER=140 HD_DUMP_STEPS=1 HD_DUMP_REF=1
          HD_TRACE_DRAW=1 HD_QUEUE_TEST=1006, einmal HD_OBJ_QUEUE=1, einmal HD_OBJ_QUEUE=0
Pruefung  projects/comi-hd/harness/zqueue_pruef.py
Bilder    projects/comi-hd/harness/zqueue_pixel.py, zqueue_zoom61.py
```

Drawn are six room objects: 997 (oi 8), 977 (11), 974 (28), 996 (33), 1005 (42),
1006 (43). The trace per image:

```
8-Bit  43, 42, 33, 28, 11, 8    drawRoomObjects, absteigender Index
dann   43                       processDrawQue, Pruefobjekt 1006
```

| Measurement | new order | old order |
| --- | --- | --- |
| Images with at least two drawn objects | 92 | 92 |
| Of it pass around pass how in 8 Bit | 92 | 19 |
| Deviating | 0 | 73 |
| Object points (step 3 against 2) | 29106 | 29106 |
| Points, in those itself both orders distinguish | 80 | 80 |
| Of it closer on the 8-bit-reference | 64 | 16 |

The proximity to the reference is only a plausibility check, the layer criterion is the trace:
Matches the order pass around pass, can no object point in one other layer lie.
Wrong layered points: Earlier 80, afterwards 0. Without test object match 19 from 19 images.
Without each switch is the new order the specification: The run with `env -u HD_OBJ_QUEUE`
(`harness/zqueue_ohne_schalter.sh`) reports in all 19 images `QORDER .. alt=0`, so the
Stamp order and no deviation.

The visible difference is small, because itself object 1006 only on 80 points with other
Objects overlaps. Images: `reports/vergleich/q61_vorher_nachher.png` (New, alt,
Difference points) and `reports/vergleich/q61_zoom_vorher_nachher.png` (crop sixfold).

### Room 44: No hd-objects, so nothing to order

`object_map.json` Has 0 entries for room 44, `hd/objects` 0 files with prefix `0044_`,
`objects_layers` Likewise. The three room objects 848, 849, 850 stand on `state=0`, therefore
Draws `drawRoomObjects` they not: 0 Zeichenaufrufe in the whole run, 0 qorder-lines with
One drawn object. Points the object layer (step 3 against 2): 0. Points the
Costume layer (step 4 against 3): 50979.

Cannons, box, boat and water in room 44 are so painting the hd-background's, the persons
Come from the costume layer. A earlier/afterwards the object layer can it there not give,
And the earlier depth error in room 44 can not on the object order located have.
Image: `reports/vergleich/zqueue_raum44.png`, Left the finished composite with labeled
Surfaces (boat, water, box, cannons, person, pirate), right the object layer alone: Empty.

### Limits

The rooms 15, 40, 41, 42, 43, 77 and 86 have in the jump run 0 Zeichenaufrufe (all
Room objects `state=0`), there is the order not measurable. For a statement over all rooms
Needs it game states with running room scripts; `release/linux/saves` is empty. The
Proof stands so that on one room with really drawn objects and on the test tool,
The the Fall "object comes per script after above" replicates.

## Seam around costumes and water: Partial alpha was covering written (t_10358d65, comi-build, 25.10.2026)

User finding on `pier_check.png` (room 44): Around the figures and around the animated water surface lies
A hard seam, and from the foot is still something to many visible.

### Finding: More as the half of all edge pixels went covering into the image

The costume step wrote each point with `alpha >= 128` as **voll covering** into the composite
(`gfx.cpp`, Step 2.6). A edge point with opacity 130 until 254 is but no covering point: He
Carries the edge color the upscaled texture (at this figures almost black, at the water white)
And was with exactly this color hart into the image set. Measured in the same image (F=139, room 44,
Composite 2560x1920):

```
Punkte mit 0 < alpha < 255 im Kostuemschritt     46.830 je Bild
davon deckend geschrieben (alpha >= 128)         25.264  (54 Prozent)
davon geblendet (alpha < 128)                    21.566
```

The same threshold stand in the object step (step 2.5, `gfx.cpp`) and in the ui-steps; in
Room 44 draws they nothing (0 hd-objects), there is only the costume path affected.

### The Fix

Covering is only still written, if `alpha == 255` is; each point with `0 < alpha < 255` is
Blended (source times Alpha plus target times remainder). Affected are both spots, the scene surfaces
Write: Costumes (`gfx.cpp`, step 2.6) and objects (step 2.5). The counter
`randdeckend`/`randhalb` Stand in the state log
(`step2.6 costumes: ... randdeckend=... randhalb=...` And `step2.5 objects: ...`).

### Measurement earlier/afterwards (two runs the same source, only this change)

```
Lauf                randdeckend   randhalb   geaenderte Punkte im Bild
vorher (Zaehler)       25.264       21.566   -
nachher (Fix)               0       46.830   21.170 von 4.915.200 (0,43 Prozent)
```

The change lies exactly on the outlines: 4.367 points on the half resolution, marked in
`projects/comi-hd/work/saum/bilder/vorher_markiert.png` As purple outline around the player figure, around the
Sitting pirates and as point pattern on the water surface left on the image edge. Box, Fass and
Cannons are **not** marked, they are painting the hd-background's.

On the spots the strongest change was the point earlier almost black and is afterwards the
Blended background color:

```
Feld (1152,832)  vorher RGB (3,1,1)     nachher (80,46,31)    Figur ueber Holz
Feld (0,896)     vorher RGB (11,2,1)    nachher (34,57,75)    Wasserflaeche links
Feld (1216,960)  vorher RGB (0,0,0)     nachher (86,65,29)    Figur ueber Stein
```

The seam was so a hard darker Ring (at the water a hard brighter Ring) from the
Partial alpha-points the texture - no 8-bit-remainder and no mask edge.

### Crops (4-compartment, earlier left, afterwards right)

`projects/comi-hd/reports/vergleich/saum_vorher_nachher.png`, Four lines to per 160x120
Composite points:

```
Zeile                         geaenderte Punkte (>8)   stark (>60)   groesste Aenderung
Guybrush-Kante (1150..1310, 800..920)       742            241            102
Wasser-Kante links (0..160, 880..1000)      637            219            124
Kanonenrand unten rechts (1960..2120, ...)    0              0              0
Fuss an der Mauer (1156..1316, 1160..1280)   171             60            111
```

### Cannons: No to tight crop demonstrable

In room 44 gives it no hd-objects (`hd/objects` 0 files with prefix `0044_`), the object step
Reports in each image `loaded=0`, and the three room objects 848..850 have `state=0`. Cannons, box,
Boat and water are painting the hd-background's `hd/backgrounds/0044_armsdlr.png`. So that can a
To tight object- or costume rectangle the cannon not crop: The cannon edge changes itself
Through the Fix in 0 points.

Two cross-checks to the crop:

```
Komposit gegen Hintergrunddatei (Versatz 184 Punkte = sdLeft 46 x Skalierung 4):
  Abweichung 5,18 Prozent, aber keine einzige Zeile ueber 1500 und keine Spalte ueber 1200
  abweichende Punkte -> keine gerade Kante, die ein Rechteck durch die Kanone zieht.
Raumfenster: Raum 952 Punkte breit, Fenster 640; das Rad rechts ist am FENSTERRAND
  angeschnitten (Raumspalte 686), nicht von einem Rechteck. Nach rechts scrollen zeigt es.
```

What on the cannon edge stood out, is so that no renderer crop. Falls the user there further something
Missing, belongs the spot named (pixel), because they in the background texture itself lies
And not in one the Zeichenschritte.

### Foot

The foot area changes itself with the Fix in 171 points (60 of it strong): The hard Ring around foot
And shadow band was part the same seam. The coverage mask from t_85c519f8 is unchanged
(Cut 1.775 points the costume's per image, how earlier). Whether afterwards still foot surface before the wall
Stands, is with this run **not** decided: The area was not against the 8-bit-reference
Counted.

### What here not measured was

1. Only room 44, only F=139, only camera position 46. The change acts in each room with
   Costumes and objects; other rooms are not re-measured.
2. The ui-steps (verb panel, inventory icons, Cursor) have the same threshold and were not
   Converted: They draw control surfaces, no scene surfaces, and were not object the
   Finding.
3. Whether the bright edge the water texture additional from the Pipeline comes (edge color white,
   `semi`-Points in the cel `LFLF_0044_AKOS_0251` with mean value 165 against 60 in the inner), is open:
   With correct blend is he soft, but still present. A clean up the edge color in the
   Raw image would be the next step.

### Files

```
Lauf vorher (nur Zaehler)   projects/comi-hd/work/saum/zaehler/  (Stufen 1..4 in voller
                            Aufloesung, hd_ref.ppm, hd_state.log)
Lauf nachher (Fix)          projects/comi-hd/work/saum/fix/
Aeltere Laeufe              projects/comi-hd/work/saum/vorher/ (2x), tint/ (HD_TINT_8BIT=1)
Binaries                    projects/comi-hd/work/engine/scummvm-saumz (Zaehler),
                            scummvm-saumf (Fix)
Lauf und Aufnahme           projects/comi-hd/harness/z_lauf.sh <binary> <label> 140 HD_DUMP_FULL=1
Tafel                       projects/comi-hd/reports/vergleich/saum_vorher_nachher.png
Auswertung                  /opt/data/tmp/saum_tafel.py, saum_diff.py, saum_mark.py
```
