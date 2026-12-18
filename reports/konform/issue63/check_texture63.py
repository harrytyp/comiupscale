#!/usr/bin/env python3
import sys
from pathlib import Path
from PIL import Image
import numpy as np

PACK = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/opt/data/local/comi-hd-repo/hd/costumes")
PREFIX = "LFLF_0072_AKOS_0365_aframe_"

failures = []


def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        failures.append(msg)


check(PACK.is_dir(), f"pack dir exists: {PACK}")
if not PACK.is_dir():
    sys.exit(1)

frames = []
for f in range(12):
    p = PACK / f"{PREFIX}{f}.png"
    check(p.is_file(), f"frame {f} exists: {p.name}")
    if not p.is_file():
        continue
    a = np.asarray(Image.open(p).convert("RGBA"))
    al = a[:, :, 3]
    rgb = a[:, :, :3]
    white = ((rgb >= 250).all(-1) & (al > 0))
    frames.append((f, a.shape[1], a.shape[0], al.mean(), 100.0 * (al >= 128).mean(),
                   int(white.sum()), int((al == 255).sum()),
                   rgb[al > 0].mean(0), rgb[(al == 255) & ~((rgb >= 250).all(-1))].mean(0)))

check(len(frames) == 12, "12 AKOS 0365 frames present")
check(all(x[1] == 576 and x[2] == 624 for x in frames), "all frames 576x624")
check(all(28789 <= x[5] <= 28816 for x in frames), "each frame has 28789..28816 opaque white pixels")
check(all(102.08 <= x[3] <= 102.18 for x in frames), "each frame alpha mean 102.08..102.18")
check(all(40.04 <= x[4] <= 40.08 for x in frames), "each frame alpha>=128 fraction 40.04..40.08 %")
check(all(134679 <= x[6] <= 134823 for x in frames), "each frame opaque pixel count 134679..134823")
check(all(x[7][0] > 100 and x[7][1] > 69 and x[7][2] > 54 for x in frames),
      "each frame alpha>0 RGB mean near (101.7,70.4,55.3)")
check(all(x[8][0] < 73 and x[8][1] < 32 and x[8][2] < 11 for x in frames),
      "each frame non-white opaque RGB mean dark near (71.5,30.7,10.1)")

if frames:
    f, w, h, am, ge, white, opaque, rgb_gt0, rgb_nonwhite = frames[0]
    print(f"frame0: {w}x{h} alpha_mean={am:.2f} alpha_ge128={ge:.2f}% white={white} opaque={opaque} "
          f"rgb_a_gt0=({rgb_gt0[0]:.1f},{rgb_gt0[1]:.1f},{rgb_gt0[2]:.1f}) "
          f"rgb_nonwhite_opaque=({rgb_nonwhite[0]:.1f},{rgb_nonwhite[1]:.1f},{rgb_nonwhite[2]:.1f})")

print("ERGEBNIS:", "OK" if not failures else f"FEHLER {len(failures)}")
sys.exit(1 if failures else 0)
