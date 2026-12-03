#!/usr/bin/env python3
"""Vergleicht aufeinanderfolgende 8-Bit-Referenzbilder (r*.ppm) eines HD-Sequenzdumps.

Aufruf: measure_water.py <dumpverzeichnis> <x0,y0,x1,y1> [anzahl] [heat.png]
Ausgabe je Bildpaar: geaenderte Punkte im Fenster (Summe RGB-Differenz > 25) und
Abweichung gegen Bild 0. Zusaetzlich die Anzahl verschiedener Muster (Periode).
Die Engine schreibt die r-Dumps mit HD_DUMP_SEQ=1; das Fenster ist in
8-Bit-Fensterkoordinaten (wie die Komposition liest).
"""
import hashlib
import glob
import os
import sys

import numpy as np
from PIL import Image


def main() -> int:
    d = sys.argv[1]
    x0, y0, x1, y1 = (int(v) for v in sys.argv[2].split(","))
    n = int(sys.argv[3]) if len(sys.argv) > 3 else 20
    files = sorted(glob.glob(os.path.join(d, "r*.ppm")))[:n]
    if len(files) < 2:
        print("zu wenige r*.ppm in", d)
        return 1
    stack = np.stack([np.asarray(Image.open(f).convert("RGB")).astype(np.int16)[y0:y1, x0:x1]
                      for f in files])
    diff = np.abs(np.diff(stack, axis=0)).sum(axis=3)
    changed = (diff > 25)
    vs0 = np.abs(stack - stack[0]).sum(axis=3)
    print("frame,pair_changed,vs_frame0,md5")
    seen = {}
    for i, f in enumerate(files):
        h = hashlib.md5(stack[i].tobytes()).hexdigest()[:8]
        seen.setdefault(h, []).append(i)
        pair = int(changed[i - 1].sum()) if i else 0
        v0 = int((vs0[i] > 25).sum())
        print("%d,%d,%d,%s" % (i, pair, v0, h))
    print("muster=%d periode=%s" % (len(seen), sorted(seen.values())[:4]))
    if len(sys.argv) > 4:
        heat = (changed.sum(axis=0) * 255 // max(1, len(changed))).astype(np.uint8)
        Image.fromarray(heat).save(sys.argv[4])
        print("heat:", sys.argv[4])
    return 0


if __name__ == "__main__":
    sys.exit(main())
