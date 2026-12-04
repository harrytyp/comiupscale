#!/usr/bin/env python3
import sys, glob
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

SICHT = Path("/opt/data/local/comi-hd-repo/reports/sicht/31")
SEQ = Path("/opt/data/projects/comi-hd/work/dumps/hd_seq")

def load(p):
    return np.asarray(Image.open(p).convert("RGB"), dtype=np.int16)

def comps(mask, minarea):
    lab, n = ndi.label(mask)
    out = []
    for i in range(1, n+1):
        ys, xs = np.where(lab == i)
        a = len(xs)
        if a < minarea:
            continue
        out.append((a, int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())))
    out.sort(reverse=True)
    return out

print("=== native dump sizes ===")
for p in [SEQ/"h00000.ppm", SEQ/"r00000.ppm", SEQ/"h00010.ppm", SEQ/"r00010.ppm"]:
    im = Image.open(p); print(p.name, im.size, im.mode)

h = load(SICHT/"hd.png"); r = load(SICHT/"8bit.png")
print("hd.png", h.shape, "8bit.png", r.shape)
d = np.abs(h - r).sum(2)
print("MAD RGB-sum over all px: %.3f" % d.mean())
print("mean per-channel abs: %.3f" % np.abs(h-r).mean())
print("pixels diff>25: %d / %d = %.2f%%" % ((d>25).sum(), d.size, 100.0*(d>25).sum()/d.size))
print("pixels diff>40: %d = %.2f%%" % ((d>40).sum(), 100.0*(d>40).sum()/d.size))
print("pixels diff>90: %d = %.2f%%" % ((d>90).sum(), 100.0*(d>90).sum()/d.size))
H,W,_ = h.shape
print()
print("=== diff components (sumRGB>40, minarea 200) ===")
for a,x0,y0,x1,y1 in comps(d>40, 200)[:15]:
    print(f"area={a:6d} box=({x0},{y0})-({x1},{y1}) size={x1-x0+1}x{y1-y0+1}")

def region(name, xs, ys):
    dd = d[ys[0]:ys[1], xs[0]:xs[1]]
    print(f"{name}: box=({xs[0]},{ys[0]})-({xs[1]-1},{ys[1]-1}) area_px={dd.size} "
          f"MADsum={dd.mean():.2f} >40={100.0*(dd>40).sum()/dd.size:.2f}% max={dd.max()}")
print()
print("=== quadrants / regions ===")
region("top-right  (x>=75%, y<50%)", (int(W*0.75), W), (0, int(H*0.5)))
region("top-left   (x<25%,  y<50%)", (0, int(W*0.25)), (0, int(H*0.5)))
region("top-right strict (x>=85%,y<35%)", (int(W*0.85), W), (0, int(H*0.35)))
region("full top half", (0,W),(0,H//2))
