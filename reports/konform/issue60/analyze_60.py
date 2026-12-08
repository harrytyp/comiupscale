#!/usr/bin/env python3
import sys, os, glob
import numpy as np
from PIL import Image

d = sys.argv[1] if len(sys.argv) > 1 else "run_switch/dumps"

def load(path):
    im = Image.open(path).convert("RGB")
    return im

def arr(im, size=(640,480)):
    if im.size != size:
        im = im.resize(size, Image.BILINEAR)
    return np.asarray(im, dtype=np.float32)

def mae(a,b):
    return float(np.mean(np.abs(a-b)))

def corr(a,b):
    a = a.reshape(-1).astype(np.float64); b = b.reshape(-1).astype(np.float64)
    a -= a.mean(); b -= b.mean()
    den = np.sqrt((a*a).sum()*(b*b).sum())
    return float((a*b).sum()/den) if den else 0.0

# frames map
frames = {}
fpath = os.path.join(d, "frames.txt")
if os.path.exists(fpath):
    for line in open(fpath):
        p=line.split()
        frames[int(p[0])]=int(p[1].split('=')[1])

def paths(i, kind):
    return os.path.join(d, "%s%05d.ppm" % (kind, i))

n = len(glob.glob(os.path.join(d, "h*.ppm")))
print("dir",d,"frames h",n)
print("idx frame | h_i-r_i mae corr | h_i-r_(i-1) mae corr | r_i-r_(i-1) mae corr | h_i-h_(i-1) mae corr")
rows=[]
for i in range(1,n):
    if not (os.path.exists(paths(i,'h')) and os.path.exists(paths(i,'r')) and os.path.exists(paths(i-1,'r')) and os.path.exists(paths(i-1,'h'))):
        continue
    hi=arr(load(paths(i,'h'))); ri=arr(load(paths(i,'r')))
    h0=arr(load(paths(i-1,'h'))); r0=arr(load(paths(i-1,'r')))
    m1,c1=mae(hi,ri),corr(hi,ri)
    m2,c2=mae(hi,r0),corr(hi,r0)
    m3,c3=mae(ri,r0),corr(ri,r0)
    m4,c4=mae(hi,h0),corr(hi,h0)
    f=frames.get(i,-1)
    rows.append((i,f,m1,c1,m2,c2,m3,c3,m4,c4))
    print("%3d %4d | %6.2f %+.4f | %6.2f %+.4f | %6.2f %+.4f | %6.2f %+.4f"%rows[-1])
