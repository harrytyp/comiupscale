# COMI-HD: Curse of Monkey Island HD Upscale

![COMI-HD Screenshot](docs/screenshots/room9.png)
*Room 9 (Cannon Gallery) with HD textures, 4x upscale*

---

## Table of Contents

- [Overview](#overview)
- [Choose Your Path](#choose-your-path)
  - [Path A: Quick Start (Download & Play)](#path-a-quick-start-download--play)
  - [Path B: Build Everything Yourself](#path-b-build-everything-yourself)
- [Controls](#controls)
- [Configuration](#configuration)
- [Troubleshooting](#troubleshooting)
- [Technical Details](#technical-details)
- [Repository Structure](#repository-structure)
- [Documentation Index](#documentation-index)
- [Acknowledgments](#acknowledgments)
- [License](#license)

---

## Overview

COMI-HD is a **ScummVM fork** that renders Curse of Monkey Island (COMI / SCUMM v8) in **4x HD**. It loads external HD textures (backgrounds, costumes, objects, fonts, videos) from an `hd/` directory and scales coordinates at runtime. No original game file patching is required.

### Features
- ⚡ **4x HD** (2560×1920), AI-upscaled textures via RealESRGAN
- 🎭 **25,303 costume frames**, HD characters in full detail
- 🖼️ **81 HD backgrounds**, every room upscaled
- 🎬 **15 HD videos**, AI-upscaled cutscenes (optional)
- 🎵 **CD-quality music**, replace the compressed in-game music with the lossless soundtrack (optional)
- 🔧 **No patching**, original game files remain untouched

---

## Choose Your Path

There are two ways to get COMI-HD running. Pick the one that suits you:

### 🚀 Path A: Quick Start (Pre-built)
Download everything: game files from your legal copy, HD assets from GitHub, binaries from releases.

### 🛠️ Path B: Build Everything Yourself
Extract original assets, upscale with RealESRGAN, build the ScummVM fork from source. Full control.

---

## Path A: Quick Start (Download & Play)

### 1. Get the Game

You need a **legal copy of "The Curse of Monkey Island"**.

| Source | Link | Price |
|--------|------|:-----:|
| **Steam** | https://store.steampowered.com/app/730820/ | ~€5 |
| **GOG** | https://www.gog.com/en/game/the_curse_of_monkey_island | ~€5, DRM-free |

Copy these files into a `game/` folder:
- `COMI.LA0`, `COMI.LA1`, `COMI.LA2`, `RESOURCE/`

### 2. Install the HD Textures

The user path is the Launcher in [`launcher/`](launcher/).

The following scripts remain developer wrappers (not the user path):

One command downloads, verifies and unpacks everything that is missing:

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
| `hd_assets_part1.zip` | [hd_assets_v1.0.7](https://github.com/harrytyp/comiupscale/releases/tag/hd_assets_v1.0.7) | backgrounds, objects, object layers, fonts, `object_map.json` | 880 MB |
| `hd_assets_part2.zip` | [hd_assets_v1.0.4](https://github.com/harrytyp/comiupscale/releases/tag/hd_assets_v1.0.4) | costumes | 1.4 GB |
| `hd_assets_part3.zip` | [hd_assets_v1.0.4](https://github.com/harrytyp/comiupscale/releases/tag/hd_assets_v1.0.4) | costumes | 1.4 GB |
| `hd_assets_part4.zip` | [hd_assets_v1.0.4](https://github.com/harrytyp/comiupscale/releases/tag/hd_assets_v1.0.4) | costumes | 1.4 GB |
| Engine | [Releases](https://github.com/harrytyp/comiupscale/releases) | `scummvm` (Linux), `scummvm.exe` + `scummvm-win-bundle.zip` (Windows) | ~170 MB |

Costumes are unchanged since v1.0.4; the installer still fetches them because the engine needs them.

**Manual installation**, if you prefer downloads by hand:

1. Download `hd_assets_part1.zip` from `hd_assets_v1.0.7` and the three costume parts from `hd_assets_v1.0.4`.
2. Extract all four into the same folder. They merge into `hd/`.
3. Copy the engine for your system from the latest release.
4. Windows only: also copy `scummvm.ini` and `start_comi_hd.bat` from [`release/windows/`](release/windows/).

**Final folder structure:**
```
your-game-folder/
├── game/              ← your COMI game data (COMI.LA0, etc.)
├── hd/                ← HD textures (from release ZIPs)
├── scummvm.exe        ← from GitHub Releases
├── SDL2.dll           ← Windows: built with audio support
├── zlib1.dll          ← Windows: from MinGW
├── scummvm.ini        ← from release/windows/
├── start_comi_hd.bat  ← from release/windows/
└── playback_comi_hd.bat
```

### Checking and repairing an install

`scripts/install.sh` checks an existing install and fetches only what is missing. It looks at the
engine (`scummvm`), `hd/backgrounds`, `hd/objects`, `hd/objects_layers`, `hd/fonts`, `hd/costumes`,
`hd/audio` and `game/COMI.LA0..LA2`, prints `ok`/`fehlt` per item plus a final `fehlt: <n>`, and
exits 1 when something is missing:

```bash
bash scripts/install.sh --pruefen --ziel ~/COMI-HD
bash scripts/install.sh --holen   --ziel ~/COMI-HD           # download only missing packages
bash scripts/install.sh --holen   --trocken --ziel ~/COMI-HD # show the plan, download nothing
```

To update only the textures later, without touching costumes, videos or music:

```bash
bash scripts/install.sh --aktualisieren --ziel ~/COMI-HD
```

That fetches just the texture archive (`backgrounds`, `objects`, `objects_layers`, `fonts`) even
when files are already present, and leaves everything else alone. The GUI has the same two buttons,
"Texturen holen" and "Texturen aktualisieren", plus a line showing the installed and the available
texture version.

`--holen` reads `scripts/assets_manifest.txt`, checks the size of every archive and unpacks it.
A package is only fetched when one of its parts is missing; costumes come from three archives and
all three are fetched together. `hd/audio` is the optional CD soundtrack, see
[docs/CD_QUALITY_MUSIC.md](docs/CD_QUALITY_MUSIC.md).

### 3. 4K Cutscenes (Optional)
For 4K upscaled cutscenes by **ubertrout** (~6 GB):
📥 https://archive.org/details/COMI_4k
Extract into `hd/videos/`. Without these, cutscenes play in original SD.

### 4. Run
**Windows:** Double-click `start_comi_hd.bat`
**Linux:** `chmod +x scummvm && ./start_comi_hd.sh`

First launch shows the difficulty selection screen. Select a difficulty and the game starts with HD textures.

### 5. CD-Quality Music (Optional)

Replace the game's compressed music (IMX-ADPCM, 22 kHz) with the **lossless CD-quality soundtrack**. The game automatically plays a WAV file whenever the matching music cue exists in `hd/audio/`. Everything else stays on the original music.

**Get the soundtrack:** Download the official soundtrack rip from the Internet Archive (free, legal fan rip of the commercial OST):
- **Archive.org:** [The Curse of Monkey Island Soundtrack](https://archive.org/details/the-curse-of-monkey-island-soundtrack) (FLAC + MP3)

**Convert to WAV:** The game reads **16-bit PCM WAV** files. Convert the FLACs you need, keeping the **original archive.org names** (the game maps them automatically):

```bash
# Example: convert track 18 (The Voodoo Lady)
ffmpeg -i "18 The Voodoo Lady.flac" -ac 2 "18 The Voodoo Lady.wav"
```

**Which tracks?** The game maps these OST tracks to in-game music cues (see `tools/music_map/hq_music_map.json` for all 125):

| OST track | Plays for (cue) |
|-----------|-----------------|
| `01 The Adventure Continues` | Melee Town (`1099-M~1.IMX`) |
| `06 Bloodnose the Pirate` | Ship Deck (`1100-H~1.IMX`) |
| `18 The Voodoo Lady` | Voodoo Lady (`1215-V~1.IMX`) |
| `26 Three Barbers and a Captain` | Barber Shop (`1285-B~1.IMX`) |
| `58 The Goodsoup Hotel` | Hotel Bar (`1435-H~1.IMX`) |
| `55 Western Windmill` | Windmill (`1450-W~1.IMX`) |

**Install:** Copy the converted WAV files into your **`hd/audio/` folder** (next to the other HD assets, keeping their original names):

```
hd/
├── backgrounds/
├── costumes/
├── ...
└── audio/
    ├── 01 The Adventure Continues.wav      ← music replacement
    ├── 18 The Voodoo Lady.wav              ← music replacement
    └── ...
```

**That's it.** The next time that music cue plays, you hear the CD-quality version. Cues without a matching WAV keep the original music. No settings, no config.

> **Note:** 16-bit PCM WAV at any sample rate works (22.05 kHz and 44.1 kHz both tested). Stereo or mono both work. The conversion tool `tools/music_map/convert_ost.py` can batch-convert the whole OST.

---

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

> **Note:** This repo includes a **custom NUTcracker fork** at `tools/nutcracker/` with AKOS costume decoder support added specifically for COMI HD. The original NUTcracker does not support AKOS decoding. See [`docs/SCRIPT_INVENTORY.md`](docs/SCRIPT_INVENTORY.md) for details on all extraction scripts.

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

The build uses the `realesrgan-x4plus-anime` model (or `realesrgan-x4plus` for photorealism). Each asset is upscaled 4× independently.

The PyTorch route (`scripts/upscale_esrgan.py`) expects the weights in `models/<model>.pth` and writes
`upscale_manifest.json` next to its output, recording the model name, the SHA256 of the weights and the mask
handling. Do not point it at `/tmp`: provenance must survive a reboot.

### B3. Build the ScummVM Fork

See [`build/BUILD.md`](build/BUILD.md) for the complete build guide and
[`docs/BUILD_MATRIX.md`](docs/BUILD_MATRIX.md) for what builds on which host.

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
├── game/              ← your COMI game data
├── hd/                ← your upscaled HD textures (from step B2)
├── scummvm.exe        ← from build/out/ (step B3)
├── SDL2.dll           ← built with audio (step B3)
├── zlib1.dll          ← from MinGW (build/install/mingw-prefix/bin/)
├── scummvm.ini        ← from release/windows/scummvm.ini
├── start_comi_hd.bat  ← from release/windows/
└── playback_comi_hd.bat
```

---

## Controls

| Key | Action |
|-----|--------|
| `F5` | Menu (Save/Load) |
| `Ctrl` + `F5` | ScummVM Menu |
| `Ctrl` + `d` | Debug Console |
| `Alt` + `Enter` | Toggle Fullscreen |
| `Esc` | Skip/Back |
| Mouse | Classic Point-and-Click |

---

## Configuration

Key options in `scummvm.ini` under `[comi]`:

| Option | Default | Description |
|--------|---------|-------------|
| `hd_path` | `hd` | Path to HD textures (relative to game dir) |
| `path` | `game` | Path to COMI game data |

---

## Troubleshooting

| Problem | Cause | Fix |
|---------|-------|-----|
| No sound, no video | SDL2.dll built without audio | Rebuild SDL2 with `--enable-audio` |
| Black screen on startup | Missing game data | Check `game/` has `COMI.LA0` etc. |
| HD textures not loading | Missing `hd/` directory | Download or generate HD asset pack |
| Persistent dark overlay at top | Old build | Update to latest (includes inventory fix) |
| High GPU usage | No frame limiter in old builds | Update to latest (has ~30fps cap) |

---

## Technical Details

### ScummVM Fork
- **Base:** ScummVM (custom fork)
- **HD Asset Manager:** Loads external textures from `hd/` directory
- **Coordinate Scaling:** Automatic SD→HD coordinate mapping at runtime
- **Engine Support:** SCUMM v0-v6, v7 & v8 (COMI, Full Throttle, The Dig, etc.)
- **Build:** LLVM MinGW cross-compile (Windows) + GCC (Linux)

### HD Assets
- **Upscaling:** RealESRGAN `x4plus_anime_6B` model
- **Backgrounds:** Original ROOM/IMAG → PNG → 4x upscale → PNG
- **Costumes:** AKOS → PNG frames → 4x upscale → PNG
- **Objects:** 600 foreground + 234 layer textures
- **Videos:** HNM → MP4 → 4x upscale (Topaz) → MP4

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

### Known Issues
- **Inventory FLOBJ positioning:** Inventory HD textures all render at (0,0) because V8 uses a draw queue for positioning, not object coordinates. Items are visible but at the wrong position.
- **SMUSH video skip:** Fixed in latest build. `_hdDebugDumpCount` no longer affects the SMUSH player.

---

## Repository Structure

```
comiupscale/
├── README.md                  ← This file
├── build/                     ← Build system (self-contained)
│   ├── BUILD.md               ← Detailed build guide
│   └── build-all.sh           ← Main build script
├── release/windows/           ← Config files, launchers
├── scummvm/fork/              ← Modified ScummVM source
│   └── engines/scumm/         ← HD rendering engine
├── scripts/                   ← Extraction, upscaling, testing
│   ├── full_pipeline.sh       ← End-to-end: extract → upscale → build
│   ├── extract_akos.py        ← AKOS costume extraction
│   ├── upscale_esrgan.py      ← RealESRGAN batch upscale
│   └── ...
└── docs/                      ← Technical documentation
```

---

## Documentation Index

| File | Contents |
|------|----------|
| [`build/BUILD.md`](build/BUILD.md) | Detailed build guide (prerequisites, steps, troubleshooting) |
| [`scripts/full_pipeline.sh`](scripts/full_pipeline.sh) | End-to-end automation: extract → upscale → build → play |
| [`docs/v8-rendering-pipeline.md`](docs/v8-rendering-pipeline.md) | COMI V8 Rendering Pipeline: FLOBJs, AKOS, Verb-System, HD-Compositing |
| [`docs/HD_MANIFEST_SPEC.md`](docs/HD_MANIFEST_SPEC.md) | HD manifest format for custom asset mapping |
| [`docs/TEXTURE_MASK_PIPELINE.md`](docs/TEXTURE_MASK_PIPELINE.md) | Texture pipeline and the object mask: where the mask lives, the rule that separates mask from artwork, the fix step and its verification |
| [`docs/RELEASE-PROCESS.md`](docs/RELEASE-PROCESS.md) | How texture updates ship: change packages, checksums, verification, and why full packs are not rebuilt for a few files |
| [`launcher/`](launcher/) | User path: Launcher |
| [`setup.sh`](setup.sh) | Developer wrapper: quick setup script (downloads binary + assets); not the user path |

---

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

---

## License

- **Everything in this repository:** GNU General Public License v3. The fork under
  `scummvm/fork/` ships the original `COPYING`, `COPYRIGHT` and the third-party `LICENSES/`
  folder unchanged. The root `LICENSE` file carries the license text.
- **Game data and game art:** not licensed, not part of this repository, and remains the
  property of LucasArts / Disney. The HD packs in the releases are builds for personal use
  with a legally acquired copy of the game; no right to redistribute them is granted.

Details, including what happens if a rights holder objects: [`LICENSING.md`](LICENSING.md).

*COMI-HD is a fan project. Not affiliated with LucasArts, Disney, or ScummVM.*

