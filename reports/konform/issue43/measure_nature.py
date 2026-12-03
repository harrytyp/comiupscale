#!/usr/bin/env python3
"""Issue #43: core colour and alpha loss for green/nature objects.

Core = 11x11 erosion of the visible (alpha >= 128) area of the before image.
Reports mean RGB deviation and share of core pixels with more than 16 in one
channel.  Outside the 3 px edge ring, counts visible pixels lost (before alpha > 0,
after alpha == 0).
"""
import argparse
import json
import os

import cv2
import numpy as np
from PIL import Image

DEFAULT_NAMES = [
    "0023_clearing-b-rubber-tree-anim-obj_0000.png",
    "0023_clearing-b-keg_0000.png",
    "0023_clearing-b-sawhorse_0000.png",
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--before", default="/opt/data/local/comi-hd-repo/hd/objects")
    ap.add_argument("--after", default="/opt/data/local/comi-hd-repo/hd_candidate43/objects")
    ap.add_argument("--names", nargs="*", default=DEFAULT_NAMES)
    ap.add_argument("--json", default="/opt/data/local/comi-hd-repo/reports/konform/issue43/nature_summary.json")
    args = ap.parse_args()

    out = []
    for name in args.names:
        b = np.array(Image.open(os.path.join(args.before, name)).convert("RGBA"))
        a = np.array(Image.open(os.path.join(args.after, name)).convert("RGBA"))
        alpha = b[:, :, 3]
        solid = (alpha >= 128).astype(np.uint8)
        core = cv2.erode(solid, np.ones((11, 11), np.uint8)).astype(bool)
        if core.any():
            delta = np.abs(a[:, :, :3].astype(np.int16) - b[:, :, :3].astype(np.int16))[core]
            mean_delta = float(delta.mean())
            big = float((delta.max(axis=1) > 16).mean() * 100.0)
        else:
            mean_delta = big = 0.0
        edge = (solid & (~cv2.erode(solid, np.ones((3, 3), np.uint8)).astype(bool))).astype(bool)
        dist = cv2.distanceTransform((~edge).astype(np.uint8), cv2.DIST_L2, 3)
        outside = dist > 3
        lost = int(((alpha > 0) & (a[:, :, 3] == 0) & outside).sum())
        gained = int(((alpha == 0) & (a[:, :, 3] > 0) & outside).sum())
        changed_core = int((np.any(a[:, :, :3] != b[:, :, :3], axis=2) & core).sum())
        out.append(dict(file=name, core_pixels=int(core.sum()), color_delta=round(mean_delta, 3),
                        over16_pct=round(big, 2), alpha_lost_outside_ring=lost,
                        alpha_gained_outside_ring=gained, core_rgb_changed_pixels=changed_core))
        print("%-52s core %7d delta %6.3f >16 %5.2f%% lost_outside %d gained_outside %d"
              % (name, core.sum(), mean_delta, big, lost, gained))
    with open(args.json, "w") as fh:
        json.dump(out, fh, indent=2)


if __name__ == "__main__":
    main()
