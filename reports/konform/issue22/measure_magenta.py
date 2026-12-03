import sys, glob, os
import numpy as np
from PIL import Image

def count(path):
    im = Image.open(path).convert("RGBA")
    a = np.array(im)
    r,g,b,al = a[:,:,0].astype(int), a[:,:,1].astype(int), a[:,:,2].astype(int), a[:,:,3]
    mag = (r>200)&(b>150)&(g<60)
    opaque = al>128
    return int((mag&opaque).sum()), int(mag.sum()), int(opaque.sum()), a.shape

for d in sys.argv[1:]:
    tot_op=0; tot_mag=0; rows=[]
    for p in sorted(glob.glob(os.path.join(d,"*.png"))):
        o,m,op,shape = count(p)
        tot_op+=o; tot_mag+=m
        if o>0: rows.append((o,m,os.path.basename(p)))
    rows.sort(reverse=True)
    print("DIR", d, "files", len(glob.glob(os.path.join(d,'*.png'))))
    print("  opaque-magenta total:", tot_op, " any-magenta total:", tot_mag)
    for o,m,n in rows[:20]:
        print("   %8d opaque %8d any  %s" % (o,m,n))
