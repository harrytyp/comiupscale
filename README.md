# COMI-HD: The Curse of Monkey Island in 4x HD

![COMI-HD: Room 9 with HD textures](docs/screenshots/game-hd.png)

COMI-HD is a ScummVM fork that renders The Curse of Monkey Island in 4x HD
(2560x1920) from the original game files. The repository contains no game data;
you need your own legal copy of the game.

## Download the Launcher

- Windows (x64, start the EXE):
  https://github.com/harrytyp/comiupscale/releases/latest/download/launcher-windows-x64.exe
- Linux (x64):
  https://github.com/harrytyp/comiupscale/releases/latest/download/launcher-linux-x64
- macOS (arm64):
  https://github.com/harrytyp/comiupscale/releases/latest/download/launcher-macos-arm64
- Checksums and release metadata (`SHA256SUMS.txt`, `release.json`) are in the
  same release.

Note: the `v0.1.0` release tag is not pushed yet, so the links may return 404
for a few hours until the release is published.

## Three ways to get COMI-HD running

### 1. Windows / Launcher (quick start)

1. Get a legal copy of the game (Steam or GOG) and copy `COMI.LA0`, `COMI.LA1`,
   `COMI.LA2` and `RESOURCE/` into a `game/` folder. Details:
   [`docs/INSTALL-DETAILS.md`](docs/INSTALL-DETAILS.md).
2. Start the launcher EXE from the download above. It installs the engine, HD
   textures and updates. Launcher details:
   [`docs/LAUNCHER.md`](docs/LAUNCHER.md).

### 2. Build everything yourself

One command: `bash build/build-all.sh` (artifacts in `build/out/`).

- [`docs/BUILD.md`](docs/BUILD.md)
- [`build/BUILD.md`](build/BUILD.md)
- [`docs/BUILD_MATRIX.md`](docs/BUILD_MATRIX.md)
- [`docs/ASSET_PIPELINE.md`](docs/ASSET_PIPELINE.md)

### 3. FAQ / problems

- [`docs/FAQ.md`](docs/FAQ.md)
- [`docs/OFFENE-FEHLER.md`](docs/OFFENE-FEHLER.md)
- [`docs/INSTALL-DETAILS.md`](docs/INSTALL-DETAILS.md)
- [`docs/LAUNCHER.md`](docs/LAUNCHER.md)

## HD vs classic

Same scene in room 9, classic 640x480:

![Classic 640x480](docs/screenshots/game-classic.png)

Same scene in 4x HD (shown at 1280x960):

![HD 4x](docs/screenshots/game-hd.png)

## Features

- 4x HD rendering (2560x1920)
- HD characters: 25,302 costume frame files
- HD backgrounds: 134 rooms
- 982 HD objects
- Optional CD-quality music:
  [`docs/CD_QUALITY_MUSIC.md`](docs/CD_QUALITY_MUSIC.md)
- Optional HD videos: playback needs `ffmpeg` in `PATH` or `[comi] ffmpeg_path`
  in `scummvm.ini`; without it cutscenes silently fall back to 8-bit
- No patching: original game files remain untouched

## Other Curse of Monkey Island HD projects

COMI-HD is not the only fan project working on an HD Curse of Monkey Island. Two
others exist with different approaches. They are independent; no code or assets
are shared with this repository.

### scummvm-ai-upscale

- Repository: https://github.com/fleccy/scummvm-ai-upscale (GPL-3.0, last
  release v0.12.0 on 2026-11-18, Windows and Linux builds)
- Approach: real-time AI upscaling on the GPU while the game runs (ncnn/ONNX
  models), no pre-baked texture pack. Room backgrounds get a second, heavier
  pass that is cached on disk. True 16:9 widescreen (848x480 game screen).
  The Dig, the Indiana Jones games, Loom and Sam & Max are experimental.
- Difference to COMI-HD: COMI-HD ships fixed 4x textures (2560x1920) rendered
  from the original data with RealESRGAN and needs no upscaling at runtime, so
  it runs on any hardware and works offline. This project adds HD character
  frames and backgrounds at a fixed 4x scale, plus optional CD-quality music.

### The Curse of Monkey Island Remastered (thecurseofmonkeyisland.com)

- Website: https://thecurseofmonkeyisland.com/ (fan project, no public
  repository, alpha 2.5.3 on 2026-12-15)
- Approach: retouched HD backgrounds with widescreen framing, redrawn character
  frames, higher-resolution interface, 15 HD cutscenes and 11 text languages
  (5 with original voice recordings). Distribution through its own launcher
  with Steam/GOG ownership verification and signed delta updates. Original
  iMUSE music.
- Difference to COMI-HD: that project is closed source and distributes the full
  remastered game through its launcher. COMI-HD distributes no game data, keeps
  the original game files untouched, is GPL-3.0 and fully buildable from source,
  and keeps the original 4:3 frame with 4x textures instead of a widescreen
  presentation.

## License

Everything in this repository is GNU General Public License v3; game data and
game art remain the property of LucasArts / Disney. Details and the full
license section are in [`LICENSING.md`](LICENSING.md) and
[`docs/INSTALL-DETAILS.md`](docs/INSTALL-DETAILS.md).

*COMI-HD is a fan project. Not affiliated with LucasArts, Disney, or ScummVM.*
