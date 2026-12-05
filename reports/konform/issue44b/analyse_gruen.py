#!/usr/bin/env python3
import os, csv
import numpy as np
from PIL import Image

OUT = "/opt/data/worktrees/comi-b/reports/konform/issue44b"
HD = "/opt/data/local/comi-hd-repo/hd"
DUMPS = "/opt/data/projects/comi-hd/work/dumps/hd_seq"
X0, Y0, X1, Y1 = 424, 336, 496, 384

def green_mask(rgb):
    r = rgb[:, :, 0].astype(np.int16); g = rgb[:, :, 1].astype(np.int16); b = rgb[:, :, 2].astype(np.int16)
    return (g - r > 60) & (g - b > 60) & (g > 110)

def read_ppm(path):
    with open(path, "rb") as f: data = f.read()
    p = data.split(b"\n", 3); w, h = map(int, p[1].split())
    return np.frombuffer(p[3], dtype=np.uint8)[:w*h*3].reshape(h, w, 3)

def stats_png(path):
    im = Image.open(path).convert("RGBA")
    a = np.asarray(im)
    rgb = a[:, :, :3]; alpha = a[:, :, 3]
    gm = green_mask(rgb)
    ys, xs = np.where(gm)
    res = dict(file=os.path.basename(path), w=im.width, h=im.height,
               green_total=int(gm.sum()),
               alpha0=int(((alpha==0)&gm).sum()),
               alpha128=int(((alpha==128)&gm).sum()),
               alpha255=int(((alpha==255)&gm).sum()),
               alpha_other=int((gm & (alpha!=0) & (alpha!=128) & (alpha!=255)).sum()))
    if len(xs):
        res.update(bbox=f"({xs.min()},{ys.min()})-({xs.max()},{ys.max()})")
        # dominant green colors
        gv = rgb[gm]
        cols, cnt = np.unique(gv.reshape(-1,3), axis=0, return_counts=True)
        dom = cols[cnt.argmax()]
        res.update(dominant=f"({dom[0]},{dom[1]},{dom[2]})", dominant_n=int(cnt.max()))
    return res

rows = [stats_png(os.path.join(HD, "objects", "0016_gross-chicken-object_0000.png")),
        stats_png(os.path.join(HD, "objects", "0016_gross-chicken-object_0001.png"))]
with open(os.path.join(OUT, "messung_hd_textur_alpha.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

# Loaded frame: pick shot 60 (frame 61 per frames.txt, after load F=57)
shot = 60
r = read_ppm(os.path.join(DUMPS, f"r{shot:05d}.ppm"))
h = read_ppm(os.path.join(DUMPS, f"h{shot:05d}.ppm"))
rb = r[Y0:Y1, X0:X1]; hb = h[Y0*2:Y1*2, X0*2:X1*2]
gr = green_mask(rb); gh = green_mask(hb)
ys, xs = np.where(gh)
print("shot", shot)
print("8bit bbox green", int(gr.sum()), "HD bbox green", int(gh.sum()))
print("HD green bbox (dump coords)", f"({xs.min()+X0*2},{ys.min()+Y0*2})-({xs.max()+X0*2},{ys.max()+Y0*2})")
print("HD green bbox (8bit coords)", f"({xs.min()/2+X0:.1f},{ys.min()/2+Y0:.1f})-({xs.max()/2+X0:.1f},{ys.max()/2+Y0:.1f})")
cols = hb[gh]
if len(cols):
    u,c = np.unique(cols.reshape(-1,3), axis=0, return_counts=True)
    print("HD green dominant", tuple(int(v) for v in u[c.argmax()]), "n", int(c.max()))
for row in rows:
    print(row)

# texture-alpha mapping: state used in frame is 0 -> alpha at green texture pixels
# Whole texture alpha histogram and green alpha histogram already in rows.
