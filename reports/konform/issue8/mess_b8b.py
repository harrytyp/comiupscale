#!/usr/bin/env python3
import sys
from pathlib import Path
import numpy as np
from PIL import Image

D = Path(sys.argv[1])
BG = Path("/opt/data/local/comi-hd-repo/hd/backgrounds/0044_armsdlr.png")
H_SHADOW = (590, 568, 663, 624)
H_GROUND = (590, 624, 663, 680)
R_SHADOW = (295, 284, 332, 312)
R_GROUND = (295, 312, 332, 342)

def load(p):
    return np.asarray(Image.open(p).convert("RGB"), dtype=float)

def luma(a):
    return 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]

def bg_for(h):
    bg = load(BG)
    H, W = h.shape[:2]
    ys, xs = np.meshgrid(np.arange(H), np.arange(W), indexing="ij")
    return bg[np.clip(2 * ys, 0, bg.shape[0] - 1), np.clip(184 + 2 * xs, 0, bg.shape[1] - 1)]

def box(a, b):
    x0, y0, x1, y1 = b
    return a[y0:y1, x0:x1]

for p in sorted(D.glob("h*.ppm")):
    n = int(p.stem[1:])
    hd = load(p)
    r = load(D / f"r{n:05d}.ppm")
    B = bg_for(hd)
    sh = box(hd, H_SHADOW); gr = box(hd, H_GROUND); bg = box(B, H_SHADOW)
    rs = box(r, R_SHADOW); rg = box(r, R_GROUND)
    Ls, Lg, Lb = luma(sh), luma(gr), luma(bg)
    Lrs, Lrg = luma(rs), luma(rg)
    print(f"frame {n}:")
    print(f"  HD shadow mean RGB {sh.mean(axis=(0,1)).round(1)} luma {Ls.mean():.1f}")
    print(f"  HD ground       luma {Lg.mean():.1f}  bg luma {Lb.mean():.1f}")
    print(f"  HD  shadow/ground {Ls.mean()/Lg.mean():.3f}  opacity {(1-Ls.mean()/Lg.mean())*100:.1f}%  darker20 {(Ls<Lg-20).sum()}/{Ls.size}")
    print(f"  8bit shadow mean RGB {rs.mean(axis=(0,1)).round(1)} luma {Lrs.mean():.1f}  shadow/ground {Lrs.mean()/Lrg.mean():.3f}")
