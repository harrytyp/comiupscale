#!/usr/bin/env python3
"""Remove the extraction key colour from a 4x texture after alpha bleed.

The key is read from the 1x cel (most frequent colour on the transparent border,
same rule as removeGreenFringe on fix/lane-c-green2). A pixel within euclidean
distance 20 of the key and inside a 3 pixel ring around the alpha edge is

  * made transparent when alpha < 32, or
  * filled with the nearest visible colour that is not key coloured, keeping
    alpha, otherwise.

Bleed happens before the upscale, so the transparent border no longer carries
the key in the 4x file. That is why the key is taken from the 1x source and not
from the 4x border.
"""
import sys

import cv2
import numpy as np
from PIL import Image

KEY_DIST = 20
EDGE_ALPHA = 32
RING = 3


def key_of(rgb):
    b = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]])
    u, c = np.unique(b, axis=0, return_counts=True)
    key = u[int(c.argmax())].astype(int)
    r, g, bl = key
    if g <= r + 40 or g <= bl + 40:
        return None
    return key


def edge_mask(alpha):
    tr = alpha < EDGE_ALPHA
    op = ~tr
    nb = np.zeros_like(tr)
    nb[1:] |= tr[:-1]
    nb[:-1] |= tr[1:]
    nb[:, 1:] |= tr[:, :-1]
    nb[:, :-1] |= tr[:, 1:]
    return op & nb


def fill_nearest(rgb, safe, todo):
    """Give every todo pixel the colour of the nearest safe pixel."""
    if not todo.any() or not safe.any():
        return rgb
    holes = (~safe).astype(np.uint8)
    dist, labels = cv2.distanceTransformWithLabels(
        holes, cv2.DIST_L2, 3, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(safe)
    lookup = np.zeros(int(labels.max()) + 1, dtype=np.int64)
    lookup[labels[ys, xs]] = np.arange(len(ys))
    out = rgb.copy()
    my, mx = np.nonzero(todo)
    src = lookup[labels[my, mx]]
    out[my, mx] = rgb[ys[src], xs[src]]
    return out


def remove_key(rgba, key):
    rgb = rgba[:, :, :3].copy()
    alpha = rgba[:, :, 3].copy()
    kr, kg, kb = key
    r, g, b = (rgb[:, :, i].astype(int) for i in range(3))
    near = ((r - kr) ** 2 + (g - kg) ** 2 + (b - kb) ** 2) <= KEY_DIST * KEY_DIST

    edge = edge_mask(alpha)
    if not edge.any():
        return rgba, 0, 0
    dist = cv2.distanceTransform((~edge).astype(np.uint8), cv2.DIST_L2, 3)
    ring = dist <= RING
    cand = near & ring
    clear = cand & (alpha < EDGE_ALPHA)
    replace = cand & (alpha >= EDGE_ALPHA)
    if cand.any():
        safe = (alpha >= EDGE_ALPHA) & ~near
        rgb = fill_nearest(rgb, safe, cand)
    if clear.any():
        alpha[clear] = 0
    out = np.dstack([rgb, alpha]).astype(np.uint8)
    return out, int(clear.sum()), int(replace.sum())


def main():
    src_1x, in4x, out4x = sys.argv[1], sys.argv[2], sys.argv[3]
    one = np.array(Image.open(src_1x).convert("RGB"))
    key = key_of(one)
    if key is None:
        raise SystemExit("no green key in " + src_1x)
    rgba = np.array(Image.open(in4x).convert("RGBA"))
    out, cleared, replaced = remove_key(rgba, key)
    Image.fromarray(out, "RGBA").save(out4x, optimize=True)
    print(f"{out4x} key={key.tolist()} cleared={cleared} replaced={replaced}")


if __name__ == "__main__":
    main()
