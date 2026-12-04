#!/usr/bin/env python3
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

SICHT = Path("/opt/data/local/comi-hd-repo/reports/sicht/31")
def load(p): return np.asarray(Image.open(p).convert("RGB"), dtype=np.int16)
h = load(SICHT/"hd.png"); r = load(SICHT/"8bit.png")
d = np.abs(h-r).sum(2)
mask = d>40
lab,n = ndi.label(mask)
objs = ndi.find_objects(lab)
rows=[]
for i,sl in enumerate(objs,1):
    if sl is None: continue
    a=int((lab[sl]==i).sum())
    if a<200: continue
    y0,y1=sl[0].start,sl[0].stop; x0,x1=sl[1].start,sl[1].stop
    rows.append((a,x0,y0,x1,y1))
rows.sort(reverse=True)
print("area  box                         HDmean         8bitmean       HDstd   8bitstd")
for a,x0,y0,x1,y1 in rows:
    hp=h[y0:y1,x0:x1]; rp=r[y0:y1,x0:x1]
    print(f"{a:6d} ({x0:4d},{y0:3d})-({x1-1:4d},{y1-1:3d}) "
          f"{hp.reshape(-1,3).mean(0).round(1)} {rp.reshape(-1,3).mean(0).round(1)} "
          f"{hp.std():6.1f} {rp.std():6.1f}")

print("\n=== mouse cursor check: huge comp is 2x(80x56)? ===")
a,x0,y0,x1,y1 = rows[0]
print("largest box size", x1-x0, "x", y1-y0, "area", a)
# check 8bit patch flatness
rp=r[y0:y1,x0:x1]; hp=h[y0:y1,x0:x1]
print("8bit patch std", round(float(rp.std()),3), "HD patch std", round(float(hp.std()),3))
print("8bit patch equal to median?", np.abs(rp-np.median(rp,axis=(0,1))).max())

print("\n=== top-right deep check x>=900,y<=400 ===")
sub=d[:400,900:]
print("max diff", sub.max(), ">25", int((sub>25).sum()), ">10", int((sub>10).sum()), "size",sub.size)

# Background files
for p in sorted(Path("/opt/data/local/comi-hd-repo/hd/backgrounds").glob("*0040*")):
    print("bg", p.name, Image.open(p).size)
for p in sorted(Path("/opt/data/projects/comi-hd/work/extract-full/backgrounds").glob("*0040*")):
    print("bgx", p.name, Image.open(p).size)
