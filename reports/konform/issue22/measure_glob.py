import sys, glob, os
import numpy as np
from PIL import Image
pat = sys.argv[1]
tot_o=tot_any=tot_op=0; rows=[]
for p in sorted(glob.glob(pat)):
    a=np.array(Image.open(p).convert("RGBA"))
    r,g,b,al=a[:,:,0].astype(int),a[:,:,1].astype(int),a[:,:,2].astype(int),a[:,:,3]
    mag=(r>200)&(b>150)&(g<60)
    o=int((mag&(al>128)).sum()); anym=int(mag.sum()); op=int((al>128).sum())
    tot_o+=o; tot_any+=anym; tot_op+=op
    if o>0: rows.append((o,anym,os.path.basename(p)))
rows.sort(reverse=True)
print("files",len(glob.glob(pat)),"opaque-mag",tot_o,"any-mag",tot_any,"opaque",tot_op)
for x in rows[:15]: print(x)
