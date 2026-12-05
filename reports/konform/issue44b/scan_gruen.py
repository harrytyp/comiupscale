#!/usr/bin/env python3
import os, sys, glob, csv
import numpy as np
from PIL import Image

DUMPS = "/opt/data/projects/comi-hd/work/dumps/hd_seq"
OUT = "/opt/data/worktrees/comi-b/reports/konform/issue44b"
# 8-Bit-Bereich des Tisches/Objekts 441: 8bit pos (424,336) sz 72x48
X0, Y0, X1, Y1 = 424, 336, 496, 384

def read_ppm(path):
    with open(path, "rb") as f:
        data = f.read()
    # P6\nW H\n255\n
    parts = data.split(b"\n", 3)
    assert parts[0] == b"P6", (path, parts[0])
    w, h = map(int, parts[1].split())
    maxv = int(parts[2])
    assert maxv == 255
    arr = np.frombuffer(parts[3], dtype=np.uint8)
    assert arr.size >= w*h*3, (path, arr.size, w*h*3)
    return arr[:w*h*3].reshape(h, w, 3)

def green_mask(rgb):
    r = rgb[:, :, 0].astype(np.int16)
    g = rgb[:, :, 1].astype(np.int16)
    b = rgb[:, :, 2].astype(np.int16)
    return (g - r > 60) & (g - b > 60) & (g > 110)

rows = []
for i in range(200):
    rp = os.path.join(DUMPS, f"r{i:05d}.ppm")
    hp = os.path.join(DUMPS, f"h{i:05d}.ppm")
    if not (os.path.exists(rp) and os.path.exists(hp)):
        continue
    r = read_ppm(rp)
    h = read_ppm(hp)
    # 8bit table bbox
    rb = r[Y0:Y1, X0:X1]
    gm_r = green_mask(rb)
    # HD: dump is 2x of 640x480 (composite /2); table bbox scales by 2
    hx0, hy0, hx1, hy1 = X0*2, Y0*2, X1*2, Y1*2
    hb = h[hy0:hy1, hx0:hx1]
    gm_h = green_mask(hb)
    rows.append(dict(shot=i, frame_guess="",
                     r_green_bbox=int(gm_r.sum()), h_green_bbox=int(gm_h.sum()),
                     r_green_full=int(green_mask(r).sum()), h_green_full=int(green_mask(h).sum()),
                     r_bbox_mean_r=float(rb[:,:,0].mean()), r_bbox_mean_g=float(rb[:,:,1].mean()), r_bbox_mean_b=float(rb[:,:,2].mean()),
                     h_bbox_mean_r=float(hb[:,:,0].mean()), h_bbox_mean_g=float(hb[:,:,1].mean()), h_bbox_mean_b=float(hb[:,:,2].mean())))

with open(os.path.join(OUT, "messung_8bit_hd_scan.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)

print("shots", len(rows))
# show frames with any green in bbox
for row in rows:
    if row["h_green_bbox"] or row["r_green_bbox"]:
        print(row["shot"], "r_bbox", row["r_green_bbox"], "h_bbox", row["h_green_bbox"], "r_full", row["r_green_full"], "h_full", row["h_green_full"])
