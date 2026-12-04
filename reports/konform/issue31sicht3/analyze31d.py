#!/usr/bin/env python3
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
SICHT=Path("/opt/data/local/comi-hd-repo/reports/sicht/31")
SEQ=Path("/opt/data/projects/comi-hd/work/dumps/hd_seq")
hd=np.asarray(Image.open(SICHT/"hd.png").convert("RGB"),dtype=np.int16)
r2=np.asarray(Image.open(SICHT/"8bit.png").convert("RGB"),dtype=np.int16)
H,W,_=hd.shape
d=np.abs(hd-r2).sum(2)
def bbox_stats(name,x0,y0,x1,y1):
    dh=hd[y0:y1+1,x0:x1+1]; dr=r2[y0:y1+1,x0:x1+1]
    dd=d[y0:y1+1,x0:x1+1]
    print(f"{name}: box=({x0},{y0})-({x1},{y1}) {x1-x0+1}x{y1-y0+1}")
    print(f"   HD mean RGB {dh.reshape(-1,3).mean(0).round(1)}  8bit mean RGB {dr.reshape(-1,3).mean(0).round(1)}")
    print(f"   diff mean %.2f  diff>40 %.2f%%"%(dd.mean(),100*(dd>40).sum()/dd.size))
bbox_stats("Schiff HD/8bit",562,274,719,593)
bbox_stats("Objekt2 HD/8bit",138,650,249,731)
bbox_stats("Mauszeiger HD-only",140,62,299,173)
# right-of-ship / other regions
for nm,(x0,y0,x1,y1) in {
  "top-right x>=922,y<480":(922,0,1229,479),
  "far-right x>=760,y<500":(760,0,1229,499),
  "left band x<500":(0,0,499,959),
}.items():
    dd=d[y0:y1+1,x0:x1+1]
    print(f"{nm}: area={dd.size} MADsum={dd.mean():.2f} max={dd.max()} >40={100*(dd>40).sum()/dd.size:.2f}%")
# positions in native room coords for ship (8bit room = sdX+u/2, sdTop+v/2)
print("\nShip room coords 8bit: x=%.0f..%.0f y=%.0f..%.0f"%(25+562/2,25+719/2,73+274/2,73+593/2))
print("Maus room coords 8bit: x=%.0f..%.0f y=%.0f..%.0f"%(25+140/2,25+299/2,73+62/2,73+173/2))
