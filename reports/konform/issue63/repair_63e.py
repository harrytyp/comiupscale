#!/usr/bin/env python3
"""Issue 63e: build a repaired candidate pack for AKOS 0365 (room 72, Mort).

The white block in the 12 HD costume frames is replaced by the matching
content of the 8-bit reference frame (r_scene_f256.ppm, cel 0).

Rules from the briefing:
  * white mask = all three channels >= 250 and alpha > 0
  * replacement source = 144x156 crop at (252,243) from the 8-bit reference,
    upscaled x4 (nearest) to the 576x624 texture size
  * only write inside the white block (largest connected white component);
    the small white specks elsewhere (eye highlights etc.) stay untouched
  * keep the original alpha channel untouched
  * soften the substitution edge by 1-2 px (distance based blend)

Reads the production pack and the scene reference only (never writes there).
Writes the 12 repaired PNGs into hd_candidate63/costumes/.
"""
import argparse
import csv
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
LANE = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
PACK = "/opt/data/local/comi-hd-repo/hd/costumes"
REF = os.path.join(HERE, "run63d", "scene", "r_scene_f256.ppm")
OUTDIR = os.path.join(LANE, "hd_candidate63", "costumes")
# 8-bit Mort box of the reference frame: 144x156 at (252,243), blit 576x624
REF_BOX = (252, 243, 576 // 4, 624 // 4)
SCALE = 4
FRAMES = 12
FEATHER_PX = 2.0


def white_mask(a):
    rgb = a[:, :, :3]
    al = a[:, :, 3]
    return (rgb[:, :, 0] >= 250) & (rgb[:, :, 1] >= 250) & \
        (rgb[:, :, 2] >= 250) & (al > 0)


def block_mask(m):
    """Largest connected white component (the baked block)."""
    lab, n = ndimage.label(m, structure=np.ones((3, 3), dtype=int))
    if n == 0:
        return np.zeros_like(m)
    sizes = ndimage.sum(m, lab, range(1, n + 1))
    return lab == (int(np.argmax(sizes)) + 1)


def load_reference():
    r = np.asarray(Image.open(REF).convert("RGB"))
    x, y, w, h = REF_BOX
    crop = r[y:y + h, x:x + w]
    up = np.asarray(Image.fromarray(crop).resize(
        (w * SCALE, h * SCALE), Image.NEAREST))
    return up


def repair_frame(path, repl):
    a = np.asarray(Image.open(path).convert("RGBA")).copy()
    m = white_mask(a)
    blk = block_mask(m)
    white_all_before = int(m.sum())
    white_block_before = int(blk.sum())

    # distance inside the block -> soft edge over FEATHER_PX pixels
    dist = ndimage.distance_transform_edt(blk)
    strength = np.clip(dist / FEATHER_PX, 0.0, 1.0)[blk][:, None]

    orig = a[:, :, :3].astype(np.float32)
    src = repl[:a.shape[0], :a.shape[1], :].astype(np.float32)
    blended = orig.copy()
    blended[blk] = orig[blk] * (1.0 - strength) + src[blk] * strength
    changed = blk & np.any(np.rint(blended).astype(np.int16) !=
                           orig.astype(np.int16), axis=2)
    a[:, :, :3] = np.rint(blended).astype(np.uint8)
    # alpha channel of a is untouched

    m_after = white_mask(a)
    white_all_after = int(m_after.sum())
    white_block_after = int((m_after & blk).sum())
    return a, white_all_before, white_block_before, \
        white_all_after, white_block_after, int(changed.sum())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUTDIR)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    repl = load_reference()
    print(f"reference={REF} crop={REF_BOX} scale={SCALE} "
          f"repl={repl.shape}")
    print("frame\tweiss_total_vor\tblock_vor\tweiss_total_nach\t"
          "block_nach\tgeaendert\tdatei")
    rows = []
    for i in range(FRAMES):
        name = f"LFLF_0072_AKOS_0365_aframe_{i}.png"
        src = os.path.join(PACK, name)
        dst = os.path.join(args.out, name)
        a, wab, wbb, waa, wba, ch = repair_frame(src, repl)
        Image.fromarray(a, "RGBA").save(dst)
        print(f"{i}\t{wab}\t{wbb}\t{waa}\t{wba}\t{ch}\t{name}")
        rows.append((i, wab, wbb, waa, wba, ch, name))
    print(f"wrote {len(rows)} frames to {args.out}")
    return rows


if __name__ == "__main__":
    main()
