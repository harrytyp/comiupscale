# HD texture pipeline and the object mask

This page documents how the HD object textures are produced, where the object mask
comes from, and how a mask problem is fixed reproducibly. It exists because a
one-off colour filter once damaged textures (see Issue #22).

## Pipeline order

| Step | Script | Output |
|------|--------|--------|
| 1. Extract | `scripts/extract_all_raw.py` (NUTcracker) | 1x palette PNGs: backgrounds, objects, objects_layers, fonts, costumes |
| 2. Upscale | `scripts/upscale_esrgan.py` / RealESRGAN ncnn | 4x PNGs, RGB plus an alpha contour |
| 3. Alpha from source | `scripts/add_object_alpha_v6.py` (legacy) | alpha from the border dominant palette index |
| 3b. Alpha from mask | `scripts/fix_mask_alpha.py` (current) | alpha from the proven mask, magenta band filled |
| 4. Manifest | `scripts/hd_manifest_gen.py` | load list for the fork |
| 5. Package | `scripts/build_texture_pack.py` | release ZIPs |

The engine loads the result from `hd/objects` and `hd/objects_layers`
(`hd_object_manager.cpp`, path pattern `%04d_%s_%04d.png` = room, name, state).

## Where the mask lives

The extracted sources are 8-bit palette images with no transparency at all
(`info['transparency'] is None`). The mask is a palette entry. Its colour depends on
the room palette, and it is not always the same index:

| Source | Mask index | Palette colour | Area | Border share |
|--------|-----------|----------------|------|--------------|
| `0003_system-cursor-icon_0000` | 255 | (227,0,195) | 96.1% | 100% |
| `0003_lice-icon-object_0000` | 255 | (227,0,195) | 97.6% | 100% |
| `0003_inventory-bg-object_0000` | 255 | (227,0,195) | 14.4% | 76.5% |
| `0001_logo-logo-object_0000` | 33 (not a mask) | (203,0,223) | 14.9% | 0% |
| `0022_clring-a-balcony-door_0000` | none | - | - | - |

Because the mask colour equals a magenta in most room palettes, an upscaled texture
shows a magenta background where the mask was never turned into alpha. The same
magenta also appears blurred into the object edges, because the upscaler treats it
as image content.

## The rule that decides

`scripts/mask_index.py` returns a mask index only if **both** conditions hold:

1. the palette colour is in the magenta family (`r > 200`, `b > 150`, `g < 60`), and
2. the area of that index touches the image border (at least 10% of the border pixels).

A magenta area that sits entirely inside the image is artwork (the logo case), and a
texture whose palette has no magenta entry at all has no mask to remove (the room
object case). The rule reproduces the manual review outcome exactly.

## The step

`scripts/fix_mask_alpha.py --hd <folder> --src-zip comi-original-assets.zip --apply`

- mask from the 1x source, upscaled with NEAREST (the game mask is binary, a soft
  edge leaves semi transparent magenta pixels behind)
- alpha is only lowered, never raised
- RGB inside the mask and in the 2 px band just inside it is filled from the
  neighbouring pixels, but only where the colour is still in the magenta family;
  every other colour is artwork and stays untouched
- abort rule per file: if a changed pixel lies outside the 2 px dilated mask, the
  file is written unchanged and reported

`scripts/apply_mask_alpha_all.sh [BACKUP_DIR]` runs the step over all four texture
copies (linux release, game folder, windows release, fork) and can restore a known
state first. `scripts/restore_pristine_textures.sh` restores from the backups.

## Verification

- per file inside the step: change set must be a subset of the dilated mask
- per run outside the step: group the changed files by room and compare with the
  approved group, measure the residual magenta, expect zero aborts
- review sheets: `scripts/asset_review_sheets.py --before <backup> --after <hd> --out <dir>`
  writes before and after contact sheets per asset type

Last run: 366 of 600 object textures changed, all `0003_*` (room 3 system UI,
inventory background, inventory icons). Opaque magenta in those files went from
1,811,664 to 912 pixels. Logo and room objects untouched, object layers untouched,
0 aborts.

## Object layers (the second step)

`hd/objects_layers` is a different case and gets its own mode (`--layer --object-hd <hd>/objects`).

A layer is the object placed on a full screen canvas. It carries two masks:

1. the canvas mask: NUTcracker index 39, set by `resize_pil_image(*room_bg_image.size, 39, im, ...)`
   in the extraction. Its palette colour is an ordinary room colour (measured `(63,63,27)` for room 9,
   `(107,79,19)` for room 22), so a colour test is useless here.
2. the object's own mask inside that canvas.

The object area inside the canvas is an exact rectangle (checked on 14 sources, fill grade 1.000, and
its size matches the object source size, for example 176x152 for `0022_clring-a-balcony-door`), and
the corresponding object texture is already reviewed and shipped. So the layer step does not guess:

- find the object rectangle as the bounding box of the non index 39 area
- take the alpha of the sibling object texture (`<hd>/objects/<name>`) and place it at that rectangle
- everything outside stays transparent, alpha is only lowered

Result: the layer shows exactly the pixels the object texture shows. Verified on 14 files across 7
rooms: visible area of layer against object texture, deviation 0.000% in all 14 cases.

Runtime note: fill the visible rim only. Filling every transparent pixel of a 2560x1920 image cost
about 9 s per file, restricting the fill to the rim costs 0.9 s.

## Tools that must not be used

`scripts/add_object_alpha_v7.py` is deprecated. It decided by colour alone and
removed real violet from the logo and from room object textures.

## Open work

- Issue about the extraction: write the mask as alpha or as a `tRNS` chunk so the
  mask never enters the RGB pipeline, and pre-fill masked areas before upscaling.
- Issue about the object layers: they carry their mask through NUTcracker index 39
  (border share 100%), which is not a magenta entry, so `mask_index.py` skips them
  on purpose.

## Root fix: the mask is created during extraction (Issue #23)

The repair step above works on finished assets. The cause lay before that: the extraction
wrote the mask as a palette index without transparency, the upscaler read the image as
opaque RGB and scaled the mask color along as image content. That is now fixed in both
places.

**Extraction** (`scripts/extract_all_raw.py`, rule in `scripts/mask_detect.py`): the mask is
written as tRNS into the palette PNG, but the index is not guessed; it is measured per room:

- The mask entry is the palette entry that covers at least 60 % of the border pixels and 15 % of the
  image area.
- It must cover at least 80 % of the room's object images.
- Its color must match a measured mask color: (227,0,195) magenta in the system room,
  (107,199,27) green in the ship, (141,47,255) violet, (0,255,0) green.
- Without this majority nothing happens. A wrongly set mask cuts away graphics, that is
  the more expensive error. Reason for the color guard: a pure border rule would hit the logo room,
  whose blue border is graphics.

The decision per room lands in `mask_indices.json` next to the raw images, with vote count.

**Upscaler** (`scripts/upscale_esrgan.py`): masked sources get the mask color filled in
from the neighborhood (`cv2.inpaint`, 3 px) before scaling, so no fringe is pulled into the motif.
The alpha is then taken over binary and edge-true (INTER_NEAREST), because the game only
knows hard masks. Both paths are supported: cv2 delivers the tRNS as fourth channel, PIL
via the palette index, so the step works independently of the reader.

**Test** (`scripts/test_root_fix.py`, runs without GPU):

    python3 scripts/test_root_fix.py [--sheet /path/sheet.png]

Measured on the raw images and the approved HD textures:

- Mask detection: room 3 index 255 magenta 60/60, room 39 index 255 violet 60/60,
  room 55 index 5 green 3/3, logo room without majority -> no mask.
- tRNS round trip: transparency read, mask correct.
- Comparison with the approved HD textures in room 3: 60 files, largest deviation 0.089 %,
  thus reproduction of the approved state.
- Fill routine: magenta 3755 -> 0 and 3307 -> 0 pixels.

Not executed in this environment: `cv2.inpaint` and the ESRGAN step itself, cv2 and torch
are missing here. The fill logic was checked via the reference implementation, the GPU run
belongs on the machine with the model.

## Upscaler: model path and provenance (addendum 25.09.)

Kolja's observation that the object textures do not look like the right upscaler is measurable.
Comparison of the shipped texture against a cheap Lanczos enlargement, deviation and
detail ratio (Laplacian variance, visible area, mask edge 3 px left out):

    0003_anchor-icon_0000.png          Abweichung 31,5/255   Detailverhaeltnis 31,3
    0003_system-cursor-icon_0000.png   Abweichung 38,9/255   Detailverhaeltnis 13,8
    0009_ramrod-object_0000.png        Abweichung  9,0/255   Detailverhaeltnis 34,8

So the objects are not simply interpolated, a model ran. In direct image comparison,
however, the shipped version looks *softer* than Lanczos, with smoothed, partly
redrawn structures. That fits a strongly denoising model, not the documented
`x4plus_anime_6B`.

**What was missing:** from a PNG one cannot read with which model it was produced. The path in the
script pointed to `/tmp/RealESRGAN_x4plus_anime_6B.pth`, i.e. to a directory that is empty after a
restart (currently no `.pth` exists there). The run was therefore not reproducible.

**Fixed in `scripts/upscale_esrgan.py`:**

- The model path comes from the project: `models/<model>.pth`, overridable with
  `COMI_MODELS_DIR`, `COMI_UPSCALE_MODEL`, `COMI_MODEL_PATH`. If the file is missing, the script
  aborts with an instruction instead of a torch error.
- The script has a command line: `--input`, `--output`, `--limit`, `--pattern`.
- Every run writes `upscale_manifest.json` next to the results: model name, path, SHA256 of the
  weights, architecture parameters, mask handling, start and end, file count.

    python3 scripts/upscale_esrgan.py --input raw/objects --output hd/objects --limit 8

For the already shipped packages there is no provenance note, they were created before this
change. A new build with the documented model needs the weights and torch plus cv2,
both are not present in this environment.

## The Pipeline at a Glance (stand 25.09.)

Everything is in the repo, nothing must be reconstructed from memory:

| Stage | File | What it does |
|-------|------|-------------|
| 1 Extraction | `scripts/export_all.sh`, `scripts/extract_all_raw.py` | Raw images from COMI.LA0/1/2, mask as tRNS (see below) |
| 2 Upscale backgrounds | `config/upscale/batch_upscale.sh` | RealESRGAN NCNN Vulkan, model `realesrgan-x4plus-anime` |
| 3 Upscale objects and layers | `config/upscale/upscale_objects.sh` | same layout and same model, 600 objects + 234 layers |
| 4 Alpha and mask | `scripts/add_object_alpha_v7.py` (historic), now extraction plus `scripts/fix_mask_alpha.py` | mask reproducible from the source |
| 5 Package | `scripts/build_texture_pack.py` | ZIP for the release, table in the release note |
| 6 Orchestration | `scripts/full_pipeline.sh`, `setup_wizard/pipeline.py` | extract, upscale, build, place in one run |

The prescribed model is `realesrgan-x4plus-anime` (as in `config/upscale/upscale_objects.sh`,
`config/upscale/batch_upscale.sh`, `scripts/full_pipeline.sh` and in the README). That is the NCNN route,
not the PyTorch script `scripts/upscale_esrgan.py`; that is a substitute path and expects the weights
in `models/`.

**Known gap:** the tool binaries are missing in a fresh clone because `.gitignore` excludes them
(`tools/realesrgan-ncnn-vulkan/`, `tools/nutcracker-Windows_X64/`). On this system
no NCNN binary and no `.param` file exist, so stages 2 and 3 are not
executable here. `scripts/fetch_upscaler.sh` closes this: it fetches `realesrgan-ncnn-vulkan` v0.2.0
for Windows or Linux into `tools/`, checks the checksum against
`scripts/upscaler_checksum.txt` and lists the models.

    bash scripts/fetch_upscaler.sh --windows
    bash scripts/fetch_upscaler.sh --linux
