#!/usr/bin/env python3
import numpy as np
from PIL import Image
BG="/opt/data/local/comi-hd-repo/hd/backgrounds/0040_shipcom1.png"
SEQ="/opt/data/projects/comi-hd/work/dumps/hd_seq"
bg=np.asarray(Image.open(BG).convert("RGB"),dtype=np.int16)
h=np.asarray(Image.open(SEQ+"/h00000.ppm").convert("RGB"),dtype=np.int16)
print("bg",bg.shape,"h",h.shape)
# expected camX=4*sdX=100 camY=4*sdTop=292, h=comp/2 -> bg step 2
def test(cx,cy):
    crop=bg[cy:cy+2*h.shape[0]:2, cx:cx+2*h.shape[1]:2]
    if crop.shape[:2]!=h.shape[:2]: return None
    d=np.abs(crop-h).sum(2)
    return d.mean(), (d>60).sum()
for cx,cy in [(100,292),(100,0),(0,0),(100,296),(96,292),(104,292),(100,288),(92,292),(108,292),(0,292)]:
    print(cx,cy,test(cx,cy))
# quick coarse search around
best=(1e9,None)
for cy in range(280,304,2):
  for cx in range(80,132,2):
    r=test(cx,cy)
    if r and r[0]<best[0]: best=(r[0],(cx,cy),r[1])
print("coarse best",best)
