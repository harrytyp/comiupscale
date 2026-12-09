#!/usr/bin/env python3
"""Issue #64b: room-30-Skripte nach Palette-/Uebergangs-Opcodes scannen.

Die Skripte werden mit ScummVM selbst gedumpt (`-u` / `--dump-scripts`):

  cd reports/konform/issue64b/run
  DISPLAY=:99 SDL_AUDIODRIVER=dummy HD_EXIT_AFTER=120 \
    /opt/data/worktrees/comi-b/scummvm/fork/build-x11/scummvm \
    --config=/opt/data/local/comi-hd-repo/release/linux/scummvm_video.ini \
    --path=/opt/data/worktrees/comi-b/run/game --boot-param=30 -u comi

`dumpResource()` schreibt die Ressourcen unter `dumps/` relativ zum
Arbeitsverzeichnis (Verzeichnis muss vorher existieren).

Aufruf:
  python3 reports/konform/issue64b/scan_palette_ops.py [dumps-verzeichnis]
"""
import glob
import os
import sys

SUBS = {
    0x52: "SO_ROOM_PALETTE",
    0x57: "SO_ROOM_FADE",
    0x58: "SO_ROOM_RGB_INTENSITY",
    0x59: "SO_ROOM_TRANSFORM",
    0x5c: "SO_ROOM_NEW_PALETTE",
    0x5f: "SO_ROOM_SATURATION",
}


def main() -> int:
    dumps = sys.argv[1] if len(sys.argv) > 1 else "reports/konform/issue64b/run/dumps"
    files = sorted(glob.glob(os.path.join(dumps, "*-30*.dmp")))
    files += sorted(glob.glob(os.path.join(dumps, "entry-30.dmp")))
    files += sorted(glob.glob(os.path.join(dumps, "exit-30.dmp")))
    if not files:
        print(f"keine Raum-30-Dumps in {dumps}", file=sys.stderr)
        return 1

    count = 0
    for path in files:
        data = open(path, "rb").read()
        for i in range(len(data) - 1):
            if data[i] == 0xAB and data[i + 1] in SUBS:
                ctx = data[max(0, i - 8):i + 14].hex(" ")
                print(f"{os.path.basename(path)} file_off={i} (0x{i:x}) "
                      f"subop=0x{data[i + 1]:02x} {SUBS[data[i + 1]]} ctx={ctx}")
                count += 1
    print(f"# Treffer: {count} in {len(files)} Raum-30-Dumps")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
