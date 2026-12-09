#!/usr/bin/env python3
"""Issue #64b: Framezahl aus einem SMUSH-`.SAN`-AHDR lesen.

AHDR-Layout (tools/nutcracker/smush/ahdr.py):
  <3H  version, nframes, dummy  + 0x300 Byte Palette
  bei version==2 folgt <5I framerate, maxframe, samplerate, dummy2, dummy3

Aufruf:
  python3 reports/konform/issue64b/smush_frames.py run/game/RESOURCE/ZAP010.SAN
"""
import struct
import sys


def main() -> int:
    path = sys.argv[1] if len(sys.argv) > 1 else "run/game/RESOURCE/ZAP010.SAN"
    data = open(path, "rb").read()
    off = data.find(b"AHDR")
    if off < 0:
        print("kein AHDR", file=sys.stderr)
        return 1
    size = struct.unpack(">I", data[off + 4:off + 8])[0]
    payload = data[off + 8:off + 8 + size]
    version, nframes, dummy = struct.unpack("<3H", payload[:6])
    print(f"file={path} bytes={len(data)} AHDR_size={size} "
          f"version={version} nframes={nframes} dummy={dummy}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
