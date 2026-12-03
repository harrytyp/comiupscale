#!/usr/bin/env python3
"""Issue #43 visual sample: packway vs candidate on black, three objects."""
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from measure_fringe import count_key, edge_mask, key_for  # noqa: E402

ROOT = "/opt/data/local/comi-hd-repo"
BEFORE = os.path.join(ROOT, "hd", "objects")
AFTER = os.path.join(ROOT, "hd_candidate43", "objects")
SOURCE = os.path.join(ROOT, ".variants", "extract", "COMI", "IMAGES", "objects")
OUT = os.path.join(ROOT, "reports", "konform", "issue43")
NAMES = [
    ("ramrod", "0009_ramrod-object_0000.png"),
    ("keg", "0023_clearing-b-keg_0000.png"),
    ("rubber_tree", "0023_clearing-b-rubber-tree-anim-obj_0000.png"),
]
ZOOM = 4
W, H = 96, 72


def crop_box(name, rgb, alpha):
    key, _ = key_for(name, SOURCE, BEFORE, alpha)
    edge = edge_mask(alpha)
    if key is not None:
        d = np.abs(rgb.astype(np.int16) - np.array(key, dtype=np.int16))
        cand = edge & (d.max(axis=2) <= 80)
        ys, xs = np.nonzero(cand)
        if len(xs) == 0:
            ys, xs = np.nonzero(edge)
    else:
        ys, xs = np.nonzero(edge)
    if len(xs) == 0:
        return 0, 0
    cx, cy = int(np.median(xs)), int(np.median(ys))
    x0 = max(0, min(rgb.shape[1] - W, cx - W // 2))
    y0 = max(0, min(rgb.shape[0] - H, cy - H // 2))
    return x0, y0


def panel(path, name, box, title):
    rgba = np.array(Image.open(path).convert("RGBA"))
    x0, y0 = box
    crop = rgba[y0:y0 + H, x0:x0 + W]
    a = crop[:, :, 3:4].astype(np.float32) / 255.0
    bg = np.zeros_like(crop[:, :, :3], dtype=np.float32)
    rgb = (crop[:, :, :3].astype(np.float32) * a + bg * (1 - a)).astype(np.uint8)
    img = Image.fromarray(rgb).resize((W * ZOOM, H * ZOOM), Image.NEAREST)
    canvas = Image.new("RGB", (img.width, img.height + 34), (0, 0, 0))
    canvas.paste(img, (0, 34))
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
    draw.text((8, 6), title, fill=(255, 255, 255), font=font)
    return canvas


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = []
    for slug, name in NAMES:
        b = np.array(Image.open(os.path.join(BEFORE, name)).convert("RGBA"))
        a = np.array(Image.open(os.path.join(AFTER, name)).convert("RGBA"))
        box = crop_box(name, b[:, :, :3], b[:, :, 3])
        key, _ = key_for(name, SOURCE, BEFORE, b[:, :, 3])
        cb = count_key(b[:, :, :3], b[:, :, 3], key)[0] if key else 0
        ca = count_key(a[:, :, :3], a[:, :, 3], key)[0] if key else 0
        left = panel(os.path.join(BEFORE, name), name, box,
                     "Packweg: %d Saumpixel" % cb)
        right = panel(os.path.join(AFTER, name), name, box,
                      "Kandidat: %d Saumpixel" % ca)
        gap = 12
        pair = Image.new("RGB", (left.width + right.width + gap * 3, 34 + left.height + 16), (0, 0, 0))
        pair.paste(left, (gap, 0))
        pair.paste(right, (gap * 2 + left.width, 0))
        draw = ImageDraw.Draw(pair)
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
        draw.text((gap, pair.height - 20),
                  "%s, Ausschnitt x=%d..%d y=%d..%d, NEAREST %dx, Grund schwarz, Key %s"
                  % (name, box[0], box[0] + W, box[1], box[1] + H, ZOOM, key),
                  fill=(210, 210, 210), font=font)
        p = os.path.join(OUT, "paar_%s.png" % slug)
        pair.save(p)
        rows.append(p)
        print("written", p, pair.size, "before", cb, "after", ca)

    imgs = [Image.open(p) for p in rows]
    total_h = sum(i.height + 8 for i in imgs)
    max_w = max(i.width for i in imgs)
    allimg = Image.new("RGB", (max_w, total_h), (0, 0, 0))
    y = 0
    for i in imgs:
        allimg.paste(i, (0, y))
        y += i.height + 8
    p = os.path.join(OUT, "vergleich.png")
    allimg.save(p)
    print("written", p, allimg.size)


if __name__ == "__main__":
    main()
