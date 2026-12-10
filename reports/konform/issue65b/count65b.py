#!/usr/bin/env python3
"""Zaehlt die beiden Farbmasken von Issue #65b wie measure_sicht65.py:
Menueflaeche (255,238,123) und blaue Balken (24,64,213), plus Diff >30 gegen 8-Bit.
Quellen: vorher_8bit/quit_prompt.png (HD_OFF_UNTIL=999999), nachher_hd/quit_prompt.png (mit Fix).
Zum Vergleich auch das alte HD-Bild reports/sicht/65/hd.png (ohne Fix)."""
import numpy as np
from PIL import Image
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
A8 = ROOT / "reports/konform/issue65b/vorher_8bit/quit_prompt.png"
AHD = ROOT / "reports/konform/issue65b/nachher_hd/quit_prompt.png"
OLDHD = ROOT / "reports/sicht/65/hd.png"

def counts(path):
    im = np.asarray(Image.open(path).convert("RGB")).astype(int)
    panel = int(np.all(im == [255, 238, 123], axis=2).sum())
    blue = int(np.all(im == [24, 64, 213], axis=2).sum())
    ys, xs = np.where(np.all(im == [255, 238, 123], axis=2))
    pb = (int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())) if len(xs) else None
    ys, xs = np.where(np.all(im == [24, 64, 213], axis=2))
    bb = (int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())) if len(xs) else None
    return im, panel, pb, blue, bb

a, p8, pb8, b8, bb8 = counts(A8)
h, ph, pbh, bh, bbh = counts(AHD)
o, po, pbo, bo, bbo = counts(OLDHD)
print(f"8bit      panel={p8} bbox={pb8} blue={b8} bbox={bb8}")
print(f"HD alt    panel={po} bbox={pbo} blue={bo} bbox={bbo}  (reports/sicht/65/hd.png, ohne Fix)")
print(f"HD neu    panel={ph} bbox={pbh} blue={bh} bbox={bbh}  (mit Fix 6dda1b39)")
for name, x in [("HD alt", o), ("HD neu", h)]:
    d = np.abs(x - a).max(axis=2) > 30
    ys, xs = np.where(d)
    print(f"Diff>30 {name} gegen 8bit: {int(d.sum())} px bbox x{int(xs.min())}-{int(xs.max())} y{int(ys.min())}-{int(ys.max())}, x>=1280: {int(d[:,1280:].sum())}")
