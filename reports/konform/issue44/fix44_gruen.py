#!/usr/bin/env python3
"""Issue #44: Kandidatenfix fuer die opake Key-Farbe im gross-chicken-Objekt.

Liest die ausgelieferten HD-Objekte nur, schreibt die Kandidaten nach
reports/konform/issue44/candidate_objects/ und misst gruen opak vor/nach.
Key-Farbe: (107,199,27) (Palettenindex 5 der 1x-Quelle).
"""
import os

import cv2
import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = "/opt/data/local/comi-hd-repo/hd/objects"
OUT = os.path.join(ROOT, "candidate_objects")
FILES = [
    "0016_gross-chicken-object_0000.png",
    "0016_gross-chicken-object_0001.png",
]


def green_mask(a):
    rgb = a[:, :, :3].astype(int)
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    return ((g - r > 60) & (g - b > 60) & (g > 110)).astype(np.uint8)


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = []
    for fn in FILES:
        im = Image.open(os.path.join(SRC, fn)).convert("RGBA")
        a = np.array(im)
        mask = green_mask(a)
        before = int((mask & (a[:, :, 3] > 0)).sum())
        if mask.any():
            bgr = cv2.cvtColor(a[:, :, :3], cv2.COLOR_RGB2BGR)
            filled = cv2.inpaint(bgr, mask * 255, 3, cv2.INPAINT_TELEA)
            a[:, :, :3] = cv2.cvtColor(filled, cv2.COLOR_BGR2RGB)
        a[:, :, 3][mask > 0] = 0
        Image.fromarray(a).save(os.path.join(OUT, fn))
        after_mask = green_mask(a)
        after = int((after_mask & (a[:, :, 3] > 0)).sum())
        rows.append((fn, before, after))
        print("%s: gruen opak %d -> %d" % (fn, before, after))

    with open(os.path.join(ROOT, "messung_gruen.csv"), "w") as fh:
        fh.write("datei,lauf,gruen_px,gruen_opak,gruen_transparent,transparent_gesamt\n")
        for fn in FILES:
            for tag, d in (("before", SRC), ("after", OUT)):
                a = np.array(Image.open(os.path.join(d, fn)).convert("RGBA"))
                m = green_mask(a)
                al = a[:, :, 3]
                fh.write("%s,%s,%d,%d,%d,%d\n" % (
                    fn, tag, int(m.sum()), int((m & (al > 0)).sum()),
                    int((m & (al == 0)).sum()), int((al == 0).sum())))


if __name__ == "__main__":
    main()
