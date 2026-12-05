#!/usr/bin/env python3
import os, shutil
import numpy as np
from PIL import Image

OUT = "/opt/data/worktrees/comi-b/reports/konform/issue44b"
DUMPS = "/opt/data/projects/comi-hd/work/dumps/hd_seq"
HD = "/opt/data/local/comi-hd-repo/hd"
shot = 60

def read_ppm(path):
    with open(path, "rb") as f: data = f.read()
    p = data.split(b"\n", 3); w, h = map(int, p[1].split())
    return np.frombuffer(p[3], dtype=np.uint8)[:w*h*3].reshape(h, w, 3)

r = read_ppm(os.path.join(DUMPS, f"r{shot:05d}.ppm"))
h = read_ppm(os.path.join(DUMPS, f"h{shot:05d}.ppm"))
shutil.copyfile(os.path.join(DUMPS, f"r{shot:05d}.ppm"), os.path.join(OUT, f"8BIT_frame{shot:05d}.ppm"))
shutil.copyfile(os.path.join(DUMPS, f"h{shot:05d}.ppm"), os.path.join(OUT, f"HD_frame{shot:05d}.ppm"))

Image.fromarray(r).save(os.path.join(OUT, f"8BIT_frame{shot:05d}.png"))
Image.fromarray(h).save(os.path.join(OUT, f"HD_frame{shot:05d}.png"))

# Tischbereich: 8bit x=400..520 y=310..400 ; HD = 2x
rbox = (400, 310, 520, 400)
hbox = (800, 620, 1040, 800)
Image.fromarray(r[rbox[1]:rbox[3], rbox[0]:rbox[2]]).resize(((rbox[2]-rbox[0])*8, (rbox[3]-rbox[1])*8), Image.NEAREST).save(os.path.join(OUT, "8BIT_tisch_zoom.png"))
Image.fromarray(h[hbox[1]:hbox[3], hbox[0]:hbox[2]]).resize(((hbox[2]-hbox[0])*4, (hbox[3]-hbox[1])*4), Image.NEAREST).save(os.path.join(OUT, "HD_tisch_zoom.png"))

# HD-Textur Objekt 441 Zustand 0, Gruenbereich
tex = Image.open(os.path.join(HD, "objects", "0016_gross-chicken-object_0000.png")).convert("RGBA")
ta = np.asarray(tex)
crop = ta[140:196, 220:288]
Image.fromarray(crop).resize((crop.shape[1]*6, crop.shape[0]*6), Image.NEAREST).save(os.path.join(OUT, "HD_obj441_state0_gruen_zoom.png"))

# Colors of 8bit at the HD-green bbox in game coords (481..496, 374..384)
sub = r[374:384, 481:496]
cols, cnt = np.unique(sub.reshape(-1,3), axis=0, return_counts=True)
print("8bit colors at HD-green bbox (top5):")
for i in np.argsort(cnt)[::-1][:5]:
    print("  ", tuple(int(v) for v in cols[i]), int(cnt[i]))
print("files written")
