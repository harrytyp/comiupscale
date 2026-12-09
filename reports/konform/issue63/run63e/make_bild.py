#!/usr/bin/env python3
"""Issue 63e before/after image: HD production | HD candidate | 8-bit x4 ref.

Uses F=244, the frame both runs drew as cel 0 (same pose).  The white block
is outlined in red in the same relative position on all three panels.
"""
import numpy as np
from PIL import Image, ImageDraw

LANE = "/opt/data/worktrees/comi-c"
SC = f"{LANE}/reports/konform/issue63/run63e/scene"
OUT = f"{LANE}/reports/konform/issue63/BILD_63e_mort_kandidat.png"

HM = (504, 486, 288, 312)   # Mort box in h-PPM
RM = (252, 243, 144, 156)   # Mort box in r-PPM
MARGIN = 8
BLOCK = (54, 138, 114, 99)  # white block bbox relative to HM (prod F=244)


def crop(path, box):
    a = np.asarray(Image.open(path).convert("RGB"))
    x, y, w, h = box
    return a[y - MARGIN:y + h + MARGIN, x - MARGIN:x + w + MARGIN]


def main():
    hb = crop(f"{SC}/h_scene_f244_prod.ppm", HM)
    ha = crop(f"{SC}/h_scene_f244_cand.ppm", HM)
    r = crop(f"{SC}/r_scene_f244_cand.ppm", RM)
    ri = Image.fromarray(r).resize((r.shape[1] * 2, r.shape[0] * 2),
                                   Image.NEAREST)
    hi_b, hi_a = Image.fromarray(hb), Image.fromarray(ha)
    pad = 10
    top = 20
    W = hi_b.width + hi_a.width + ri.width + 2 * pad
    H = max(hi_b.height, hi_a.height, ri.height) + top + pad
    canvas = Image.new("RGB", (W, H), (25, 25, 25))
    xs = [pad, pad + hi_b.width + pad, pad + hi_b.width + hi_a.width + 2 * pad]
    canvas.paste(hi_b, (xs[0], top))
    canvas.paste(hi_a, (xs[1], top))
    canvas.paste(ri, (xs[2], top))
    d = ImageDraw.Draw(canvas)
    bx = BLOCK[0] + MARGIN
    by = BLOCK[1] + MARGIN
    for x0 in xs:
        d.rectangle([x0 + bx, top + by,
                     x0 + bx + BLOCK[2] - 1, top + by + BLOCK[3] - 1],
                    outline=(255, 0, 0), width=2)
    d.text((xs[0] + 2, 4), "HD vorher (prod, F=244, cel 0)",
           fill=(255, 255, 0))
    d.text((xs[1] + 2, 4), "HD nachher (Kandidat, F=244, cel 0)",
           fill=(255, 255, 0))
    d.text((xs[2] + 2, 4), "8-Bit Referenz x4", fill=(255, 255, 0))
    canvas.save(OUT)
    print("saved", OUT, canvas.size)


if __name__ == "__main__":
    main()
