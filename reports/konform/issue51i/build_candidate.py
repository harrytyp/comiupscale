#!/usr/bin/env python3
"""Issue 51i: Kandidat fuer Kostuem 0063, Cel 67/57.

Nimmt den RGB-Inhalt aus dem maskenbewussten RealESRGAN-Upscale der korrekten
SD-Extraktion (Palettenindex 255 wird vor dem Skalieren aufgefuellt, nicht als
weisses Bild mitskaliert) und behaelt die Alpha-Silhouette der Produktion bei.
Damit ist der Vorher/Nachher-Vergleich auf exakt derselben Deckflaeche moeglich.
Produktionspack hd/ wird nicht beschrieben.

Aufruf (cv2 noetig):
  /opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue51i/build_candidate.py
"""
import os
import numpy as np
import cv2
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(BASE, "work")
KAND = os.path.join(BASE, "kandidat")
HD = os.path.join(BASE, "..", "..", "..", "hd", "costumes")
FRAME = "LFLF_0013_AKOS_0063_aframe_%d.png"


def nearest_fill(rgb, valid):
    holes = ~valid
    if not holes.any():
        return rgb
    dist, labels = cv2.distanceTransformWithLabels(
        (holes * 255).astype(np.uint8), cv2.DIST_L2, 3, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(valid)
    lookup = np.zeros(int(labels.max()) + 1, dtype=np.int64)
    lookup[labels[ys, xs]] = np.arange(len(ys))
    out = rgb.copy()
    my, mx = np.nonzero(holes)
    src = lookup[labels[my, mx]]
    out[my, mx] = rgb[ys[src], xs[src]]
    return out


def main():
    os.makedirs(KAND, exist_ok=True)
    for cel in (67, 57):
        final = np.asarray(Image.open(os.path.join(HD, FRAME % cel)).convert("RGBA"))
        up = np.asarray(Image.open(os.path.join(WORK, "up%d.png" % cel)).convert("RGBA"))
        if final.shape[:2] != up.shape[:2]:
            raise SystemExit("size mismatch %d: %s vs %s" % (cel, final.shape, up.shape))
        rgb = up[..., :3].astype(np.uint8)
        valid = up[..., 3] == 255
        rgb = nearest_fill(rgb, valid)
        alpha = final[..., 3].copy()
        out = np.dstack([rgb, alpha])
        out[alpha == 0, :3] = 0
        Image.fromarray(out, "RGBA").save(os.path.join(KAND, FRAME % cel))
        print("geschrieben kandidat/%s  RGB aus maskenbewusstem Upscale, Alpha=Produktion" % (FRAME % cel))


if __name__ == "__main__":
    main()
