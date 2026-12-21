# Build matrix - what gets built where

This table is the binding state. Every row is a CI job in
`.github/workflows/build.yml` that starts on a freshly installed runner and installs its
dependencies itself. There is no row that would only have to "should work".

| Host (where you build) | Command | Result | Evidence |
|---|---|---|---|
| Linux (x86_64) | `bash build/build-all.sh` | Linux binary **and** Windows exe | CI job `Linux -> Linux + Windows`: green |
| macOS (Apple Silicon) | `bash build/build-all.sh` | macOS binary **and** Windows exe | CI job `macOS -> macOS + Windows`: green |
| Windows (MSYS2, MINGW64) | `bash build/build-all.sh native` | Windows exe, native | CI job `Windows (MSYS2) -> Windows`: green |
| Windows (WSL) | `bash build/build-all.sh` | like Linux | no separate job, same scripts as Linux |

Results are in `build/out/`:

| File | Platform | Format |
|---|---|---|
| `build/out/scummvm` | Linux | ELF x86_64 |
| `build/out/scummvm` | macOS | Mach-O arm64 |
| `build/out/scummvm.exe` | Windows | PE x86_64 |

## Individual targets

```bash
bash build/build-all.sh            # everything this machine can do (native + Windows cross)
bash build/build-all.sh native     # only the local system
bash build/build-all.sh linux      # Linux binary, also from macOS
bash build/build-all.sh macos      # macOS binary, only makes sense on macOS
bash build/build-all.sh windows    # Windows exe via llvm-mingw, from Linux OR macOS
```

`native` is the command for users: it resolves by itself whether Linux, macOS or Windows is meant.
Under MSYS2 the result is a Windows exe, under macOS a Mach-O binary, under Linux an ELF.
On a Windows machine without MSYS2 there is no build path; use WSL or MSYS2.

## Self-build in the launcher

For desktop, the launcher ships a service for optional self-build and uses the
same paths as this matrix. `launcher/src/services/build.rs` expects a local
repo folder with `build/build-all.sh` and `scummvm/fork`
(`launcher/src/services/build.rs:140-167`, `launcher/src/services/build.rs:191-221`), checks
`gcc`/`clang`, `make`, `cmake`, `pkg-config`, `git` and `bash`
(`launcher/src/services/build.rs:24`, `launcher/src/services/build.rs:272-296`) and starts
`bash build/build-all.sh native` in the source folder, without a shell string
(`launcher/src/services/build.rs:602-626`). The artifact under `build/out/scummvm` or
`scummvm.exe` is checked by `check_build_artifact`/`check_artifact` for ELF/PE/Mach-O, version and
SHA-256 (`launcher/src/services/build.rs:385`, `launcher/src/services/build.rs:528-535`); the
result carries `official_build=false`, commit SHA, ref and build time, and the service writes
nothing into the installation (`launcher/src/services/build.rs:758-791`).

At the current state only the local source is implemented. The remote ref as source tarball
is in the plan (`docs/LAUNCHER_PLAN.md:419-420`), but is not part of this service
(`reports/launcher/phase74-report.md:157-162`); screen and adoption in state and
version screen are still pending (`reports/launcher/phase75-report.md:29-30`). On Android,
self-build is not planned (`launcher/src/services/platform_caps.rs:31-37`, `launcher/src/services/platform_caps.rs:57-64`). Operation
and modules are described in `docs/LAUNCHER.md`.

## Dependencies

`bash build/install-deps.sh` detects the package manager and installs what is missing:

| System | Package manager | Detected via |
|---|---|---|
| Debian/Ubuntu | apt | `apt-get` |
| Fedora/RHEL | dnf | `dnf` |
| Arch | pacman | `pacman` |
| openSUSE | zypper | `zypper` |
| macOS | brew | `uname -s` = Darwin |
| Windows/MSYS2 | pacman (mingw-w64) | `$MSYSTEM` |

`build-all.sh` calls this automatically. `--no-deps` turns it off and only shows the list.
`sudo` is prefixed only if it exists and we are not already root; never for brew.

## Windows cross in detail

Both non-Windows hosts use llvm-mingw, but different archives:
`build/deps.list` selects based on `uname -s`/`uname -m`

- Linux x86_64 -> `llvm-mingw-<v>-ucrt-ubuntu-22.04-x86_64.tar.xz`
- Linux aarch64 -> `llvm-mingw-<v>-ucrt-ubuntu-22.04-aarch64.tar.xz`
- macOS (Intel and Apple Silicon) -> `llvm-mingw-<v>-ucrt-macos-universal.tar.xz`

What can go wrong and why it is fixed is in `docs/WINDOWS-CROSS-PITFALLS.md`.

## What does not work, and why

**Linux binary from Windows.** There is no ready toolchain that produces a
Linux ELF with glibc from an MSYS2 shell. Whoever needs that uses WSL; there the same scripts run as under
Linux, and the Linux job of the CI covers exactly this path.

**Windows cross from Windows.** Not needed: under MSYS2 the native build already is a
Windows exe.

**macOS binary from Linux or Windows.** Needs the Apple SDK, which may not be passed on.
macOS binaries are therefore produced only on a Mac.

**Intel macOS binary.** The CI builds on `macos-latest`, which is Apple Silicon; the result is
arm64. Whoever has an Intel Mac builds locally with `bash build/build-all.sh macos`.

## Runtime dependencies of the Linux binary

The Linux binary is deliberately built so that it starts without additional installation. Dynamically linked
are only libraries that exist on every Linux desktop:

| Library | Package (Debian/Ubuntu) | Why |
|---|---|---|
| `libc.so.6`, `libm.so.6` | glibc | system |
| `libstdc++.so.6`, `libgcc_s.so.1` | g++/gcc | C++ runtime |
| `libz.so.1` | zlib1g | compression |
| `libpng16.so.16` | libpng16-16 | HD textures are PNG |
| `libasound.so.2` | libasound2 | ALSA audio |
| `libfreetype.so.6` | libfreetype6 | font smoothing in the GUI |

SDL2, JPEG and image decoding are linked statically. CI checks this on every run: if
another library shows up, the job turns red (`ldd` allowlist in the Linux job).

The build runs on `ubuntu-22.04` so the glibc requirement stays low; the binary therefore runs
on Ubuntu 22.04/24.04, Debian 12 and newer.

## HD textures: how this is proven per platform

Every CI job decodes a real HD texture after the build through **the same decoder the
HD loader uses** (`Image::PNGDecoder`). The call needs no game data:

```bash
HD_CHECK_PNG="$PWD/tests/data/hd_check.png" ./build/out/scummvm
# hd-check: ok 2560x1920 bpp=4 px(10,20)=10,20,3,128 alpha=yes
```

`tests/data/hd_check.png` is a self-generated 2560x1920 RGBA texture (29 KB) with a semi-transparent
upper half. Checked are size, channel depth, a known pixel value and that the alpha channel
is preserved. If that fails, the job turns red.

Evidence from run `45633662512`: all three jobs report
`hd-check: ok 2560x1920 bpp=4 px(10,20)=10,20,3,128 alpha=yes`.

Additionally, with real game data on Linux: the shipped binary reports
`HDAssetManager: HD mode ENABLED at ./hd`, `HD: loaded bg for room 87 (2560x1920)` and
`OBJQUEUE: 982 object textures queued`.
