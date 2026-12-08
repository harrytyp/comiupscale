# Asset pipeline: one pipeline, configurable

This document is binding. It describes the only supported way to produce the HD pack.

## The rule

There is exactly **one** pipeline. It starts at `setup.sh` / `python setup.py`, its steps live in
`setup_wizard/pipeline.py`, and everything it does is configured in `setup_wizard/config.yaml`.
Variants are configuration, not separate scripts.

Consequences:

- No second entry point that produces pack content. `scripts/full_pipeline.sh`, `scripts/export_all.sh`
  and any other script that builds assets on its own are not a supported path and must not grow.
- A helper script is allowed only as an internal function called by a pipeline step. If someone can
  run it instead of the pipeline and get a pack, it is a second pipeline and does not belong here.
- Every new option (upscaler model, alpha handling, tile size, GPU, output format) is a key in
  `config.yaml`, asked for by the wizard, and executed by `pipeline.py`.
- The same entry point also installs and starts the game and fetches pre-built assets, so a user
  never has to know which script to call. See #40.

## Modes

| Mode | What happens |
|---|---|
| `express` | Download pre-built assets, no extraction, no upscaling |
| `full` | Extract from the game files and upscale everything locally |
| `bring-your-own` | User supplies HD PNGs, extract and upscale are skipped |

## Steps

| Step in `pipeline.py` | Produces |
|---|---|
| `step_detect` | system check, tool paths |
| `step_find_game` | game files located and validated |
| `step_extract` | 1x PNGs from COMI.LA0/1/2 (`hd/.work/extract`) |
| `step_upscale` | 4x textures via the configured model (`hd/backgrounds`, `hd/objects`, `hd/costumes`, `hd/fonts`) |
| `step_alpha` | alpha mask treatment, edge handling per `alpha.*` config |
| `step_deploy` | files placed where the fork expects them |
| `step_manifest` | `hd/hd.json` |
| `step_assets_download` | pre-built packs for `express` |
| `step_videos` | cutscene videos, or a clear message that they are not included |
| `step_packcheck` | pack completeness and checksums |
| `step_summary` | what was produced, where, with which settings |

## Configuration keys that matter

- `upscale.model`, `upscale.tile_size`, `upscale.gpu`: upscaler choice, no code change needed.
- `upscale.backend`: `local` or `kaggle`. Both call the same object upscale in
  `setup_wizard/alpha_bleed.py`; `local` runs it in a local worker pool, `kaggle` sends the
  same 1x cels and weights to a Kaggle GPU and downloads the result.
- `upscale.kaggle.dataset_slug`, `upscale.kaggle.kernel_slug`: `owner/name` refs for the
  versioned input dataset and the GPU kernel. `upscale.kaggle.accelerator` and
  `upscale.kaggle.timeout_min` set the GPU shape and the run limit. The token is read from
  `KAGGLE_KEY` in the environment, never from a file in the repository.
- `alpha.filter`: how the alpha channel is resized.
- `alpha.edge`: how the colour under transparent pixels is treated before upscaling. The measured
  best option is `bleed` (fill edge colour outward, alpha untouched), see #43. Default stays what
  the shipped pack used until the candidate pack is verified on all 982 object textures.
  With `bleed`, `alpha.keyfill` (default true) also fills the green key colour on the 1x cel
  first, and `alpha.key_distance` (default 20) sets the RGB distance that counts as key.
  `alpha.key_transparent` (default true) makes every palette entry of a mask colour transparent
  before the upscale, even where the room mask picked another index; without it the key area of
  a cel is upscaled as a solid green or magenta rectangle (issue #44).
  Costumes go through the same bleed, without keyfill: their transparency comes from the cel mask.
  Textures upscaled before that rule carried white under transparent pixels and got a light fringe;
  `alpha.repair_white` (default false) makes the new `step_edge_check` fill those colours, and the
  step reports them either way (`scripts/fix_white_alpha.py`, issue #51).
- `scummvm.source`: build the fork or download a binary.

## Only the used part is upscaled

An object layer is a 640x480 canvas that usually carries content in a small corner (measured:
0.05 percent of the area). `step_alpha_bleed` therefore crops to the content plus two pixels,
upscales that patch and pastes it back into the full 4x canvas. Opaque pixels stay the same
(measured mean difference 1.7 of 255 against a full-canvas run), the layer takes seconds
instead of minutes.

## Finding textures that were never upscaled

A 4x nearest upscale reproduces its source exactly: the HD image thinned to 1x is the source
again. `scripts/find_scaled_textures.py --hd hd/objects_layers --onex <1x-dir>` measures that
share per file and lists everything at or above the threshold. Use it before a pack build;
files that appear there went through a plain resize and belong in `step_alpha_bleed`.

`scripts/deprecated/reupscale_layers_x4plus.sh` did that job for the object layers and is
switched off: it wrote the names from the asset zip (room 0000 instead of 0016) and its output
was 206 RGB levels off the installed layer.

## Requirements

`requirements.txt` covers the base (numpy, pillow, typer, rich, pyfiglet, opencv). Mode `full` also
needs the upscaler stack in `requirements-full.txt` (torch) and the model weights under `models/`.
Mode `express` does not need either. The `kaggle` backend additionally needs the Kaggle command
line tool on PATH (`pip install kaggle`) and `KAGGLE_KEY` in the environment; without the tool
the run stops with "kaggle CLI not found on PATH".

## What is still open

Videos and music have no generation step; they are placed, not built. Whoever wants
"assets from source" on every platform has to add them as steps here, not as a side script.
macOS and Windows/MSYS2 are untested for extraction and upscaling.
