# COMI-HD: Curse of Monkey Island HD Upscale

![COMI-HD Screenshot](docs/screenshots/room9.png)
*Room 9 (Cannon Gallery) with HD textures, 4x upscale*

---

## Overview

COMI-HD is a **ScummVM fork** that renders Curse of Monkey Island (COMI / SCUMM v8) in **4x HD**. It loads external HD textures (backgrounds, costumes, objects, fonts, videos) from an `hd/` directory and scales coordinates at runtime. No original game file patching is required.

### Features
- ⚡ **4x HD** (2560×1920), AI-upscaled textures via RealESRGAN
- 🎭 **25,302 costume frame files**, HD characters in full detail (`hd/costumes`)
- 🖼️ **134 background PNGs**, every room upscaled (`hd/backgrounds/*.png`)
- 🎬 **HD videos**, optional AI-upscaled cutscenes downloaded into `hd/videos/` (not in the repo); playback needs `ffmpeg` in `PATH` or `[comi] ffmpeg_path` in `scummvm.ini`, otherwise cutscenes silently fall back to 8-bit
- 🎵 **CD-quality music**, replace the compressed in-game music with the lossless soundtrack (optional)
- 🔧 **No patching**, original game files remain untouched

---

## Choose Your Path

There are three ways to get COMI-HD running. Pick the one that suits you:

### 🚀 1. Launcher / Exe-Start (Quick Start)

The user path is the one-click Launcher in `launcher/`; screens,
services, updates, repair, bug report and limits are documented in
[`docs/LAUNCHER.md`](docs/LAUNCHER.md).

1. Get the game: a **legal copy of "The Curse of Monkey Island"** (Steam or GOG,
   see [`docs/INSTALL-DETAILS.md`](docs/INSTALL-DETAILS.md)). Copy
   `COMI.LA0`, `COMI.LA1`, `COMI.LA2` and `RESOURCE/` into a `game/` folder.
2. Install the HD textures and engine through the Launcher (or the wiring in
   [`docs/LAUNCHER.md`](docs/LAUNCHER.md)); the manual downloads, packages,
   folder structure and repair commands are in
   [`docs/INSTALL-DETAILS.md`](docs/INSTALL-DETAILS.md).
3. Start the game: **Windows** double-click `start_comi_hd.bat`; **Linux**
   `chmod +x scummvm && ./start_comi_hd.sh` (details in
   [`docs/INSTALL-DETAILS.md`](docs/INSTALL-DETAILS.md)).

Optional: 4K cutscenes, see
[`docs/INSTALL-DETAILS.md`](docs/INSTALL-DETAILS.md) (playback requires
`ffmpeg` in `PATH` or `[comi] ffmpeg_path` in `scummvm.ini`; without it
cutscenes silently fall back to 8-bit); CD-quality music, see
[`docs/CD_QUALITY_MUSIC.md`](docs/CD_QUALITY_MUSIC.md).

### 🛠️ 2. Selbstbau (Build Everything Yourself)

Extract the original assets, upscale them with RealESRGAN and build the ScummVM
fork from source:

- Extraction, upscaling and the full pipeline:
  [`docs/ASSET_PIPELINE.md`](docs/ASSET_PIPELINE.md) and
  [`docs/INSTALL-DETAILS.md`](docs/INSTALL-DETAILS.md).
- Build guide: [`build/BUILD.md`](build/BUILD.md),
  [`docs/BUILD.md`](docs/BUILD.md) and
  [`docs/BUILD_MATRIX.md`](docs/BUILD_MATRIX.md). One command:
  `bash build/build-all.sh`; artifacts appear in `build/out/`.
- Controls, configuration, technical details, repository structure and the full
  documentation index: [`docs/INSTALL-DETAILS.md`](docs/INSTALL-DETAILS.md).

### ❓ 3. FAQ / Probleme

- Troubleshooting table and known issues:
  [`docs/FAQ.md`](docs/FAQ.md)
- Open defects from visual review:
  [`docs/OFFENE-FEHLER.md`](docs/OFFENE-FEHLER.md)
- Launcher limits and platform capability matrix:
  [`docs/LAUNCHER.md`](docs/LAUNCHER.md)
- Texture updates and release process:
  [`docs/RELEASE-PROCESS.md`](docs/RELEASE-PROCESS.md)

---

## License

Everything in this repository is GNU General Public License v3; game data and
game art remain the property of LucasArts / Disney. Details, acknowledgments and
the full license section are in
[`docs/INSTALL-DETAILS.md`](docs/INSTALL-DETAILS.md) and
[`LICENSING.md`](LICENSING.md).

*COMI-HD is a fan project. Not affiliated with LucasArts, Disney, or ScummVM.*
