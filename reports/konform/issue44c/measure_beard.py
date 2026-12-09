#!/usr/bin/env python3
"""Issue 44c: count 8-bit fallback (magenta tint) in the missing cel-4 overlay.

The reporter save puts actor 2 / costume 0087 into the state where limb 1 is
composed from cel 4 (head+beard) and cel 60 (hat).  The old HD path used only
the last one, so the cel-4 rectangle stayed 8-bit and HD_TINT_8BIT painted it
magenta.  Coordinates here are game pixels; the HD dump is 2x.
"""
import argparse
import csv
import glob
import os
import numpy as np
from PIL import Image

SHOTS = list(range(19, 89))          # frame 58 .. 265, after save load at frame 55
CEL4_X, CEL4_Y, CEL4_W, CEL4_H = 334, 183, 71, 85
BEARD_Y0, BEARD_Y1 = 220, 268        # lower part of cel 4 (beard box)
SCALE = 2


def magenta(path):
    img = np.asarray(Image.open(path).convert("RGB"), dtype=np.int16)
    return (img[:, :, 0] > 240) & (img[:, :, 1] < 20) & (img[:, :, 2] > 240)


def counts(dump_dir, shot):
    m = magenta(os.path.join(dump_dir, f"h{shot:05d}.ppm"))
    x0, x1 = CEL4_X * SCALE, (CEL4_X + CEL4_W) * SCALE
    y0, y1 = CEL4_Y * SCALE, (CEL4_Y + CEL4_H) * SCALE
    cel4 = int(m[y0:y1, x0:x1].sum())
    beard = int(m[BEARD_Y0 * SCALE:BEARD_Y1 * SCALE, x0:x1].sum())
    return cel4, beard, int(m.sum())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--before", required=True)
    ap.add_argument("--after", required=True)
    ap.add_argument("--csv", default="reports/konform/issue44c/messung_bart.csv")
    args = ap.parse_args()

    rows = []
    for shot in SHOTS:
        b = counts(args.before, shot)
        a = counts(args.after, shot)
        rows.append((shot, 1 + 3 * shot, *b, *a))

    with open(args.csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["shot", "frame",
                    "before_cel4_magenta", "before_beard_magenta", "before_total_magenta",
                    "after_cel4_magenta", "after_beard_magenta", "after_total_magenta"])
        w.writerows(rows)

    b_cel4 = {r[2] for r in rows}
    b_beard = {r[3] for r in rows}
    a_cel4 = {r[5] for r in rows}
    a_beard = {r[6] for r in rows}
    cel4_area = (CEL4_W * SCALE) * (CEL4_H * SCALE)
    beard_area = (CEL4_W * SCALE) * ((BEARD_Y1 - BEARD_Y0) * SCALE)
    print("shots", len(rows), "frames", rows[0][1], "..", rows[-1][1])
    print("before cel4/beard magenta values", sorted(b_cel4), sorted(b_beard))
    print("after  cel4/beard magenta values", sorted(a_cel4), sorted(a_beard))
    print("cel4 area px", cel4_area, "beard area px", beard_area)
    for name, b, a, area in [("cel4", b_cel4.pop(), a_cel4.pop(), cel4_area),
                             ("beard", b_beard.pop(), a_beard.pop(), beard_area)]:
        print(f"{name}: before {b} ({100*b/area:.2f}%) -> after {a} ({100*a/area:.3f}%), "
              f"reduction {100*(b-a)/b:.2f}%")


if __name__ == "__main__":
    main()
