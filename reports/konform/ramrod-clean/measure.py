#!/usr/bin/env python3
"""Issue #43 follow-up: measure green and key pixels in the two room 9 textures and in room 9."""
import json
import os

import cv2
import numpy as np
from PIL import Image

ROOT = "/opt/data/worktrees/comi-c"
BEFORE = os.path.join(ROOT, "hd/objects")
AFTER = os.path.join(ROOT, "hd_test_ramrod2/objects")
GAME = "/opt/data/cache/scratch/ramrod-clean"
OUT = os.path.join(ROOT, "reports/konform/ramrod-clean")
KEY = np.array([107, 199, 27])
OBJ = [
    ("ramrod", "0009_ramrod-object_0000.png", (216, 184)),
    ("door", "0009_cannon-treasure-door_0000.png", (432, 112)),
]


def green(rgb):
    r, g, b = (rgb[:, :, i].astype(int) for i in range(3))
    return (g > r + 20) & (g > b + 40)


def near_key(rgb):
    return (((rgb.astype(int) - KEY) ** 2).sum(2) <= 20 * 20)


def edge_ring(alpha, radius=3):
    solid = alpha >= 32
    er = cv2.erode(solid.astype(np.uint8), np.ones((3, 3), np.uint8))
    edge = solid & (er == 0)
    if not edge.any():
        return np.zeros_like(solid)
    dist = cv2.distanceTransform((~edge).astype(np.uint8), cv2.DIST_L2, 3)
    return (dist <= radius) & solid


def best_crop(mask, w, h, cw, ch):
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return 0, 0
    ii = cv2.integral(mask.astype(np.uint8))
    best = (-1, 0, 0)
    for y in range(0, max(1, h - ch + 1), 8):
        for x in range(0, max(1, w - cw + 1), 8):
            s = int(ii[y + ch, x + cw] - ii[y, x + cw] - ii[y + ch, x] + ii[y, x])
            if s > best[0]:
                best = (s, x, y)
    return best[1], best[2]


def on_black(rgba):
    a = rgba[:, :, 3:4].astype(np.float32) / 255.0
    return (rgba[:, :, :3].astype(np.float32) * a).astype(np.uint8)


def save_pair(folder, slug, before, after, box, zoom):
    full_before = Image.fromarray(on_black(before))
    full_after = Image.fromarray(on_black(after))
    full_before.save(os.path.join(folder, "tex_%s_shipped_full.png" % slug))
    full_after.save(os.path.join(folder, "tex_%s_new_full.png" % slug))
    x, y, cw, ch = box
    full_before.crop((x, y, x + cw, y + ch)).resize(
        (cw * zoom, ch * zoom), Image.NEAREST).save(
        os.path.join(folder, "tex_%s_shipped_crop.png" % slug))
    full_after.crop((x, y, x + cw, y + ch)).resize(
        (cw * zoom, ch * zoom), Image.NEAREST).save(
        os.path.join(folder, "tex_%s_new_crop.png" % slug))


def main():
    os.makedirs(OUT, exist_ok=True)
    data = {"objects": []}

    for slug, name, pos in OBJ:
        before = np.array(Image.open(os.path.join(BEFORE, name)).convert("RGBA"))
        after = np.array(Image.open(os.path.join(AFTER, name)).convert("RGBA"))
        ring_b = edge_ring(before[:, :, 3])
        ring_a = edge_ring(after[:, :, 3])
        gb, ga = green(before[:, :, :3]), green(after[:, :, :3])
        kb, ka = near_key(before[:, :, :3]), near_key(after[:, :, :3])
        vism_b, vism_a = before[:, :, 3] > 0, after[:, :, 3] > 0
        row = dict(
            slug=slug, file=name, key=KEY.tolist(),
            tex_key_all_before=int(kb.sum()), tex_key_all_after=int(ka.sum()),
            tex_key_visible_before=int((kb & vism_b).sum()),
            tex_key_visible_after=int((ka & vism_a).sum()),
            tex_green_visible_before=int((gb & vism_b).sum()),
            tex_green_visible_after=int((ga & vism_a).sum()),
            tex_green_ring_before=int((gb & ring_b).sum()),
            tex_green_ring_after=int((ga & ring_a).sum()),
            tex_key_ring_before=int((kb & ring_b).sum()),
            tex_key_ring_after=int((ka & ring_a).sum()),
        )
        lost = gb & ~ga & vism_b
        cw, ch = (160, 100) if slug == "ramrod" else (120, 160)
        x, y = best_crop(lost, before.shape[1], before.shape[0], cw, ch)
        row["crop"] = [int(x), int(y), int(cw), int(ch)]
        data["objects"].append(row)
        save_pair(OUT, slug, before, after, row["crop"], 3)

    a = np.array(Image.open(os.path.join(GAME, "delivered_seq/h00000.ppm")))
    b = np.array(Image.open(os.path.join(GAME, "test_seq/h00000.ppm")))
    Image.fromarray(a).save(os.path.join(OUT, "game_shipped.png"))
    Image.fromarray(b).save(os.path.join(OUT, "game_new.png"))
    ga, gb = green(a), green(b)
    ka, kb = near_key(a), near_key(b)

    for slug, name, pos in OBJ:
        before = np.array(Image.open(os.path.join(BEFORE, name)).convert("RGBA"))
        t = np.zeros(a.shape[:2], bool)
        ring = np.zeros(a.shape[:2], bool)
        x0, y0 = pos[0] * 2, pos[1] * 2
        m = cv2.resize(before[:, :, 3], (before.shape[1] // 2, before.shape[0] // 2),
                       interpolation=cv2.INTER_AREA) >= 128
        r = edge_ring(before[:, :, 3])
        r = cv2.resize(r.astype(np.uint8) * 255, (before.shape[1] // 2, before.shape[0] // 2),
                       interpolation=cv2.INTER_AREA) > 127
        h, w = m.shape
        t[y0:y0 + h, x0:x0 + w] = m
        ring[y0:y0 + h, x0:x0 + w] = r
        row = next(o for o in data["objects"] if o["slug"] == slug)
        row.update(
            game_box=[int(x0), int(y0), int(x0 + w), int(y0 + h)],
            game_green_visible_before=int((ga & t).sum()),
            game_green_visible_after=int((gb & t).sum()),
            game_green_ring_before=int((ga & ring).sum()),
            game_green_ring_after=int((gb & ring).sum()),
            game_key_ring_before=int((ka & ring).sum()),
            game_key_ring_after=int((kb & ring).sum()),
        )
        bx = (max(0, x0 - 20), max(0, y0 - 20), min(a.shape[1], x0 + w + 20), min(a.shape[0], y0 + h + 20))
        z = 3 if slug == "ramrod" else 2
        for tag, img in [("shipped", a), ("new", b)]:
            c = Image.fromarray(img).crop(bx)
            c.resize((c.width * z, c.height * z), Image.NEAREST).save(
                os.path.join(OUT, "game_%s_%s_crop.png" % (slug, tag)))

    with open(os.path.join(OUT, "messung.json"), "w") as fh:
        json.dump(data, fh, indent=2)
    print(json.dumps(data, indent=2))


if __name__ == "__main__":
    main()
