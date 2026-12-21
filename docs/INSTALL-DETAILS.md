# COMI-HD - Installation Details

This document contains the detailed sections from the earlier `README.md`
(getting the game, download packages, manual installation, cutscenes, building
from source, controls, configuration, technical details, repository structure,
acknowledgments and license). The user path is in the launcher and in
[`LAUNCHER.md`](LAUNCHER.md); the summary with the three paths is in
[`../README.md`](../README.md). Problems and known issues are in
[`FAQ.md`](FAQ.md).

## Path A: Quick Start (Download & Play)

### 1. Get the Game

You need a **legal copy of "The Curse of Monkey Island"**.

| Source | Link | Price |
|--------|------|:-----:|
| **Steam** | https://store.steampowered.com/app/730820/ | ~EUR5 |
| **GOG** | https://www.gog.com/en/game/the_curse_of_monkey_island | ~EUR5, DRM-free |

Copy these files into a `game/` folder:
- `COMI.LA0`, `COMI.LA1`, `COMI.LA2`, `RESOURCE/`

### 2. Install the HD Textures

The following scripts remain developer wrappers (not the user path):

One command downloads, verifies and unpacks everything that is missing: the HD texture and
costume packages from `scripts/assets_manifest.txt`, change packages, and the optional 4K
cutscenes from archive.org into `hd/videos/` as `<SAN>.mp4` (archive.org's `.ia.mp4` derivatives
are skipped). The engine, game data and music are not in that manifest and stay separate:

```bash
bash scripts/install.sh --holen --ziel ~/COMI-HD
```

The wizard via `python setup.py` (developer wrapper) does the same thing: choose **express**,
and it calls that installer, so a single click is enough. `--trocken` shows the plan without
downloading anything.

Small fixes ship as change packages (`scripts/patches_manifest.txt`): only the files that actually
changed, usually a few kilobytes. The installer applies them over an existing `hd/` and remembers
them in `hd/.patches`, so a texture update no longer pulls the full pack again.

| Package | Release | Contents | Size |
|---------|---------|----------|-----:|
| `hd_assets_part1.zip` | [hd_assets_v1.0.7](https://github.com/harrytyp/comiupscale/releases/tag/hd_assets_v1.0.7) | backgrounds, objects, `objects_layers`, 5 fonts (`hd/fonts/FONT0..FONT4.NUT_chars.png`), `object_map.json` | 922,376,621 bytes (880 MiB) |
| `hd_assets_part2.zip` | [hd_assets_v1.0.4](https://github.com/harrytyp/comiupscale/releases/tag/hd_assets_v1.0.4) | costumes | 1.4 GB |
| `hd_assets_part3.zip` | [hd_assets_v1.0.4](https://github.com/harrytyp/comiupscale/releases/tag/hd_assets_v1.0.4) | costumes | 1.4 GB |
| `hd_assets_part4.zip` | [hd_assets_v1.0.4](https://github.com/harrytyp/comiupscale/releases/tag/hd_assets_v1.0.4) | costumes | 1.4 GB |
| Engine | [Releases](https://github.com/harrytyp/comiupscale/releases) | `scummvm` (Linux), `scummvm.exe` + `scummvm-win-bundle.zip` (Windows) | ~170 MB |

Measured in the published archives on 2026-12-19 (`reports/konform/BEFUND_40_ASSETS.md`):
`hd_assets_v1.0.7/hd_assets_part1.zip` has 1357 entries including the 5 fonts, while the older
`hd_assets_v1.0.5/hd_assets_part1.zip` has 1352 entries and 0 fonts. `hd_assets_v1.0.4/hd_assets_part1.zip`
has 920 entries and the same 5 fonts, so no separate v1.0.4 part 1 download is needed when using
v1.0.7 part 1.

Costumes are unchanged since v1.0.4; the installer still fetches them because the engine needs them.

**Manual installation**, if you prefer downloads by hand:

1. Download `hd_assets_part1.zip` from `hd_assets_v1.0.7` (includes the five fonts) and the three costume parts from `hd_assets_v1.0.4`.
2. Extract all four into the same folder. They merge into `hd/`.
3. Copy the engine for your system from the latest release.
4. Windows only: also copy `scummvm.ini` and `start_comi_hd.bat` from [`../release/windows/`](../release/windows/).

**Final folder structure:**
```
your-game-folder/
|--- game/              <- your COMI game data (COMI.LA0, etc.)
|--- hd/                <- HD textures (from release ZIPs)
|--- scummvm.exe        <- from GitHub Releases
|--- SDL2.dll           <- Windows: built with audio support
|--- zlib1.dll          <- Windows: from MinGW
|--- scummvm.ini        <- from release/windows/
|--- start_comi_hd.bat  <- from release/windows/
`--- playback_comi_hd.bat
```

### Checking and repairing an install

`scripts/install.sh` checks an existing install and fetches only what is missing. It looks at the
engine (`scummvm`), `hd/backgrounds`, `hd/objects`, `hd/objects_layers`, `hd/fonts`, `hd/costumes`,
`hd/audio`, `hd/videos` and `game/COMI.LA0..LA2`, prints `ok`/`fehlt` per item plus a final
`fehlt: <n>`, and exits 1 when something is missing:

```bash
bash scripts/install.sh --pruefen --ziel ~/COMI-HD
bash scripts/install.sh --holen   --ziel ~/COMI-HD           # download only missing packages/videos
bash scripts/install.sh --holen   --trocken --ziel ~/COMI-HD # show the plan, download nothing
```

To update only the textures later, without touching costumes, videos or music:

```bash
bash scripts/install.sh --aktualisieren --ziel ~/COMI-HD
```

That fetches just the texture archive (`backgrounds`, `objects`, `objects_layers`, `fonts`) even
when files are already present, and leaves everything else alone. The deprecated developer GUI
`setup_wizard/gui.py` has the same two buttons, "Texturen holen" and "Texturen aktualisieren",
plus a line showing the installed and the available texture version
(`reports/launcher/phase83-report.md:12-13`, `scripts/install.sh:40-43`); both buttons call
`scripts/install.sh`.

`--holen` reads `scripts/assets_manifest.txt`, checks the size of every archive and unpacks it.
A package is only fetched when one of its parts is missing; costumes come from three archives and
all three are fetched together. `hd/audio` is the optional CD soundtrack, see
[`CD_QUALITY_MUSIC.md`](CD_QUALITY_MUSIC.md). When `hd/videos` lacks `<SAN>.mp4` files,
`--holen` also fetches the original 4K cutscenes from archive.org's `COMI_4k` metadata list into
`hd/videos/<SAN>.mp4`, verifies the size and MD5 reported there, skips `.ia.mp4`/derivative
entries and leaves existing valid files untouched.

### 3. 4K Cutscenes (Optional)
For 4K upscaled cutscenes by **ubertrout** (~6 GB):
https://archive.org/details/COMI_4k
Extract into `hd/videos/` as `<SAN>.mp4` (the game looks up `<hd_path>/videos/<SAN>.mp4` and skips
archive.org's `.ia.mp4` side files). `setup.sh`, `scripts/install.sh --holen` and the express
wizard download these videos automatically; `scripts/install.sh --trocken` shows the plan without
downloading. Playback needs **`ffmpeg`** available on `PATH`, or set `[comi] ffmpeg_path` in
`scummvm.ini` to the binary (`scummvm/fork/engines/scumm/hd_video_player.cpp:140-142`). Without
ffmpeg or videos, cutscenes fall back to original SD.

### 4. Run
**Windows:** Double-click `start_comi_hd.bat`
**Linux:** `chmod +x scummvm && ./start_comi_hd.sh`

First launch shows the difficulty selection screen. Select a difficulty and the game starts with HD textures.

## Path B: Build Everything Yourself

### B1. Extract Original Assets

Requirements: Python 3 with `numpy` and `Pillow`, plus the custom NUTcracker fork (included in this repo at `tools/nutcracker/`).

```bash
# Install Python dependencies
pip install numpy Pillow parse deal

# Add the custom NUTcracker to your Python path
export PYTHONPATH=tools:$PYTHONPATH

# Extract all assets (backgrounds, objects, costumes, fonts)
python scripts/extract_all_raw.py /path/to/COMI --outdir extracted/
python scripts/extract_akos.py /path/to/COMI/COMI.LA0 extracted/
```

> **Note:** This repo includes a **custom NUTcracker fork** at `tools/nutcracker/` with AKOS costume decoder support added specifically for COMI HD. The original NUTcracker does not support AKOS decoding. See [`SCRIPT_INVENTORY.md`](../archive/docs-20261220/SCRIPT_INVENTORY.md) for details on all extraction scripts.

See `scripts/full_pipeline.sh` for the full automated extraction pipeline:
```bash
bash scripts/full_pipeline.sh --game /path/to/COMI --skip-upscale --skip-build
```

Extracted assets (~38,000 PNGs):
- 40 backgrounds (room images)
- 600 object textures
- 234 object layer textures
- 25,304 costume frames
- 5 fonts
- 12,506 cutscene frames

### B2. Upscale with RealESRGAN

Requirements: [RealESRGAN-NCNN-Vulkan](https://github.com/xinntao/Real-ESRGAN-ncnn-vulkan)

```bash
# Batch upscale all extracted assets
python scripts/batch_upscale_costumes.py --input extracted/ --output hd/ --model realesrgan-x4plus-anime

# Or use the full pipeline with upscaling:
bash scripts/full_pipeline.sh --game /path/to/COMI --skip-build
```

The build uses the `realesrgan-x4plus-anime` model (or `realesrgan-x4plus` for photorealism). Each asset is upscaled 4x independently.

The PyTorch route (`scripts/upscale_esrgan.py`) expects the weights in `models/<model>.pth` and writes
`upscale_manifest.json` next to its output, recording the model name, the SHA256 of the weights and the mask
handling. Do not point it at `/tmp`: provenance must survive a reboot.

### B3. Build the ScummVM Fork

See [`build/BUILD.md`](../build/BUILD.md) for the complete build guide and
[`BUILD_MATRIX.md`](BUILD_MATRIX.md) for what builds on which host.

```bash
# One command. Installs missing system dependencies itself, then builds.
bash build/build-all.sh
```

That builds everything the current machine can produce:

| You are on | You get |
|---|---|
| Linux | Linux binary **and** Windows `.exe` (cross-compiled) |
| macOS | macOS binary **and** Windows `.exe` (cross-compiled) |
| Windows (MSYS2, MINGW64) | Windows `.exe`, native |

Individual targets:

```bash
bash build/build-all.sh native   # just this machine
bash build/build-all.sh linux    # Linux binary, also from macOS
bash build/build-all.sh macos    # macOS binary
bash build/build-all.sh windows  # Windows .exe via llvm-mingw, from Linux or macOS
```

**Artifacts appear in `build/out/`:**
- `build/out/scummvm`: Linux or macOS binary
- `build/out/scummvm.exe`: Windows binary

The build system is fully self-contained. It downloads the LLVM MinGW toolchain matching your host,
plus SDL2, zlib and libpng, and builds them from source. Only the basic toolchain (gcc/g++, make,
cmake, pkg-config, curl) has to be present; `build/install-deps.sh` installs it for apt, dnf,
pacman, zypper, brew and MSYS2.

Every one of those paths runs in CI on a fresh runner (`.github/workflows/build.yml`), so a broken
platform shows up as a red job instead of a support request.


#### Building SDL2 for Windows

The Windows binary needs `SDL2.dll` with audio support:

```bash
cd build/deps/SDL2-2.30.11
./configure --host=x86_64-w64-mingw32 \
    --enable-audio --enable-directsound --enable-wasapi --enable-winmm \
    --disable-joystick --disable-haptic
make -j4 && make install
```

Result: `build/install/sdl2-mingw/bin/SDL2.dll` (7.4 MB, with directsound/wasapi/winmm)

### B4. Assemble & Play

```
your-game-folder/
|--- game/              <- your COMI game data
|--- hd/                <- your upscaled HD textures (from step B2)
|--- scummvm.exe        <- from build/out/ (step B3)
|--- SDL2.dll           <- built with audio (step B3)
|--- zlib1.dll          <- from MinGW (build/install/mingw-prefix/bin/)
|--- scummvm.ini        <- from release/windows/scummvm.ini
|--- start_comi_hd.bat  <- from release/windows/
`--- playback_comi_hd.bat
```

## Controls

| Key | Action |
|-----|--------|
| `F5` | Menu (Save/Load) |
| `Ctrl` + `F5` | ScummVM Menu |
| `Ctrl` + `d` | Debug Console |
| `Alt` + `Enter` | Toggle Fullscreen |
| `Esc` | Skip/Back |
| Mouse | Classic Point-and-Click |

## Configuration

Key options in `scummvm.ini` under `[comi]`:

| Option | Default | Description |
|--------|---------|-------------|
| `hd_path` | `hd` | Path to HD textures (relative to game dir) |
| `path` | `game` | Path to COMI game data |

## Technical Details

### ScummVM Fork
- **Base:** ScummVM (custom fork)
- **HD Asset Manager:** Loads external textures from `hd/` directory
- **Coordinate Scaling:** Automatic SD->HD coordinate mapping at runtime
- **Engine Support:** SCUMM v0-v6, v7 & v8 (COMI, Full Throttle, The Dig, etc.)
- **Build:** LLVM MinGW cross-compile (Windows) + GCC (Linux)

### HD Assets
- **Upscaling:** RealESRGAN `x4plus_anime_6B` model
- **Backgrounds:** Original ROOM/IMAG -> PNG -> 4x upscale -> PNG
- **Costumes:** AKOS -> PNG frames -> 4x upscale -> PNG
- **Objects:** 600 foreground + 234 layer textures
- **Videos:** HNM -> MP4 -> 4x upscale (Topaz) -> MP4

### HD Pack Manifest
An HD pack is a directory with `backgrounds/`, `objects/` and optionally `costumes/`, `fonts/`,
`videos/`, plus an `hd.json` describing it (name, version, scale, room count, object count).

```bash
# write a manifest for a pack
python3 scripts/pack_manifest.py --pack ~/comi/hd --name esrgan-anime --version 1.0.5

# check it against the directory contents
python3 scripts/pack_manifest.py --pack ~/comi/hd --check

# list and check every pack below a directory
python3 scripts/pack_manifest.py --list --pack ~/comi/packs
```

`setup.sh` and `setup_wizard` run the check automatically after downloading a pack, so an
incomplete download is reported instead of silently producing a half-HD game. Videos are matched
by the game's SAN base name (`<SAN>.mp4`), not by a language suffix; missing ones fall back to the
original animation.

## Repository Structure

```
comiupscale/
|--- README.md                  <- This file
|--- build/                     <- Build system (self-contained)
|   |--- BUILD.md               <- Detailed build guide
|   `--- build-all.sh           <- Main build script
|--- release/windows/           <- Config files, launchers
|--- scummvm/fork/              <- Modified ScummVM source
|   `--- engines/scumm/         <- HD rendering engine
|--- scripts/                   <- Extraction, upscaling, testing
|   |--- full_pipeline.sh       <- End-to-end: extract -> upscale -> build
|   |--- extract_akos.py        <- AKOS costume extraction
|   |--- upscale_esrgan.py      <- RealESRGAN batch upscale
|   `--- ...
`--- docs/                      <- Technical documentation
```

## Documentation Index

| File | Contents |
|------|----------|
| [`build/BUILD.md`](../build/BUILD.md) | Detailed build guide (prerequisites, steps, troubleshooting) |
| [`scripts/full_pipeline.sh`](../scripts/full_pipeline.sh) | End-to-end automation: extract -> upscale -> build -> play |
| [`v8-rendering-pipeline.md`](v8-rendering-pipeline.md) | COMI V8 Rendering Pipeline: FLOBJs, AKOS, Verb-System, HD-Compositing |
| [`HD_MANIFEST_SPEC.md`](HD_MANIFEST_SPEC.md) | HD manifest format for custom asset mapping |
| [`TEXTURE_MASK_PIPELINE.md`](TEXTURE_MASK_PIPELINE.md) | Texture pipeline and the object mask: where the mask lives, the rule that separates mask from artwork, the fix step and its verification |
| [`RELEASE-PROCESS.md`](RELEASE-PROCESS.md) | How texture updates ship: change packages, checksums, verification, and why full packs are not rebuilt for a few files |
| [`LAUNCHER.md`](LAUNCHER.md) | Launcher documentation: screens, services, on-demand components, state and paths, updates and rollback, limits, and the platform capability matrix |
| [`launcher/`](../launcher/) | User path: Launcher (source and binary); see [`LAUNCHER.md`](LAUNCHER.md) |
| [`setup.sh`](../setup.sh) | Developer wrapper: quick setup script (downloads binary + assets); deprecated, not the user path |

## Acknowledgments

| Person/Project | For | Link |
|----------------|-----|:----:|
| **ScummVM Team** | The engine that makes this possible | [scummvm.org](https://www.scummvm.org/) |
| **NUTcracker (BLooperZ / pycd02)** | Asset extraction toolkit (AKOS decoder) | [GitHub](https://github.com/BLooperZ/nutcracker) |
| **RealESRGAN (xinntao)** | AI upscaling model (x4plus_anime_6B) | [GitHub](https://github.com/xinntao/Real-ESRGAN) |
| **MMUCS (haywirephoenix)** | Godot-powered SCUMM V8 content explorer | [GitHub](https://github.com/haywirephoenix/MMUCS) |
| **Happy-Ferret (Mark Bauermeister)** | Pioneering ScummVM v6 HD fork | [Patreon](https://patreon.com/HappyFerret) |
| **Laserschwert** | Early ESRGAN upscales (2020) | MixnMojo |
| **ubertrout** | 4K Topaz Video upscale of all COMI cutscenes | [Archive](https://archive.org/details/COMI_4k) |

## License

- **Everything in this repository:** GNU General Public License v3. The fork under
  `scummvm/fork/` ships the original `COPYING`, `COPYRIGHT` and the third-party `LICENSES/`
  folder unchanged. The root `LICENSE` file carries the license text.
- **Game data and game art:** not licensed, not part of this repository, and remains the
  property of LucasArts / Disney. The HD packs in the releases are builds for personal use
  with a legally acquired copy of the game; no right to redistribute them is granted.

Details, including what happens if a rights holder objects: [`LICENSING.md`](../LICENSING.md).

*COMI-HD is a fan project. Not affiliated with LucasArts, Disney, or ScummVM.*
