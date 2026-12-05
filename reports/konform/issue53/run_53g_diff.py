#!/usr/bin/env python3
"""Issue #53g: Pixelvergleich zweier 8-Bit-Referenzbilder (r*.ppm) aus HD_DUMP_SEQ.
Aufruf: python3 run_53g_diff.py <a.ppm> <b.ppm>
Gibt Anzahl unterschiedlicher Pixel und die Bounding-Box aus."""
import sys
import numpy as np
from PIL import Image

a = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(int)
b = np.asarray(Image.open(sys.argv[2]).convert("RGB")).astype(int)
d = np.any(a != b, axis=2)
n = int(d.sum())
if n:
    ys, xs = np.where(d)
    print(f"{sys.argv[1]} vs {sys.argv[2]}: changed={n} bbox=({xs.min()},{ys.min()},{xs.max()},{ys.max()})")
else:
    print(f"{sys.argv[1]} vs {sys.argv[2]}: changed=0")
