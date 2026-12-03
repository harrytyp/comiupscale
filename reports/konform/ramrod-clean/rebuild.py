#!/usr/bin/env python3
"""Rebuild the two room 9 cels: key mask and fill on the 1x cel, then bleed and upscale."""
import argparse
import os
import sys

import cv2
import numpy as np
from PIL import Image

ROOT = "/opt/data/worktrees/comi-c"
sys.path.insert(0, ROOT)
from setup_wizard import alpha_bleed

KEY_DIST = 20
NAMES = ["0009_ramrod-object_0000.png", "0009_cannon-treasure-door_0000.png"]


def key_of(rgb):
    border = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]])
    uniq, counts = np.unique(border, axis=0, return_counts=True)
    key = uniq[int(counts.argmax())].astype(int)
    r, g, b = key
    if g <= r + 40 or g <= b + 40:
        return None
    return key


def fill_nearest(rgb, holes):
    return alpha_bleed.flood_fill_border(rgb, holes)


def build(source, out_dir, mode):
    os.makedirs(out_dir, exist_ok=True)
    stats = {}
    for name in NAMES:
        rgb = np.array(Image.open(os.path.join(source, name)).convert("RGB"))
        key = key_of(rgb)
        if key is None:
            raise SystemExit("no green key in " + name)
        d = np.sqrt(((rgb.astype(int) - key) ** 2).sum(2))
        holes = d <= KEY_DIST
        if mode == "telea":
            filled = cv2.inpaint(rgb, (holes * 255).astype(np.uint8), 3, cv2.INPAINT_TELEA)
        elif mode == "nearest":
            filled = fill_nearest(rgb, holes)
        else:
            raise SystemExit("unknown fill mode " + mode)
        Image.fromarray(filled, "RGB").save(os.path.join(out_dir, name))
        other = d[~holes]
        stats[name] = {
            "key": key.tolist(),
            "mask": int(holes.sum()),
            "min_other_distance": float(other.min()) if other.size else None,
        }
    return stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--mode", choices=["telea", "nearest"], required=True)
    args = ap.parse_args()
    for name, row in build(args.source, args.out, args.mode).items():
        print(name, row)


if __name__ == "__main__":
    main()
