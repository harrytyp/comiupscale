# Building the Windows binary

The shipped `release/windows/scummvm.exe` is older than the engine changes. In this
environment there is no cross-compiler (no mingw), so it has to be built on Windows or in a CI.
The Linux path is independent of this.

## On Windows (MSYS2, recommended)

    pacman -S mingw-w64-x86_64-toolchain mingw-w64-x86_64-SDL2 mingw-w64-x86_64-libpng \
              mingw-w64-x86_64-zlib mingw-w64-x86_64-freetype mingw-w64-x86_64-make git
    git clone <repo> comi-hd && cd comi-hd/scummvm/fork
    ./configure --host=mingw32 --enable-release
    make -j"$(nproc)"

Result: `scummvm/fork/scummvm.exe`. Then

    cp scummvm.exe ../../release/windows/

and check in `release/windows` that it starts.

## In a CI

A Windows runner with MSYS2 does the same in one step; the commands above are the
complete chain. Important: run `scripts/verify_release.sh` afterwards so the
binary does not age again.

## What the gate checks

`scripts/verify_release.sh` compares the date of `release/windows/scummvm.exe` with the
newest commit of the engine sources. If the binary is older, the gate reports an open item.
