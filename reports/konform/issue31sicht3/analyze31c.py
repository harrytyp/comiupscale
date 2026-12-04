#!/usr/bin/env python3
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

SICHT=Path("/opt/data/local/comi-hd-repo/reports/sicht/31")
SEQ=Path("/opt/data/projects/comi-hd/work/dumps/hd_seq")
BGHD="/opt/data/local/comi-hd-repo/hd/backgrounds/0040_shipcom1.png"
BG8="/opt/data/projects/comi-hd/work/extract-full/backgrounds/0040_bg.png"

hd=np.asarray(Image.open(SICHT/"hd.png").convert("RGB"),dtype=np.int16)
r2=np.asarray(Image.open(SICHT/"8bit.png").convert("RGB"),dtype=np.int16)
hnat=np.asarray(Image.open(SEQ/"h00000.ppm").convert("RGB"),dtype=np.int16)
rnat=np.asarray(Image.open(SEQ/"r00000.ppm").convert("RGB"),dtype=np.int16)
print("hd.png",hd.shape,"8bit.png",r2.shape,"h00000",hnat.shape,"r00000",rnat.shape)

# recover crop x0
best=(1e18,None)
for x0 in range(0, hnat.shape[1]-hd.shape[1]+1):
    c=hnat[:,x0:x0+hd.shape[1]]
    m=np.abs(c-hd).mean()
    if m<best[0]: best=(m,x0)
x0=best[1]; print("crop x0=",x0,"mean",round(best[0],4))

bg=np.asarray(Image.open(BGHD).convert("RGB"),dtype=np.int16)
bg8=np.asarray(Image.open(BG8).convert("RGB"),dtype=np.int16)
H,W,_=hd.shape
sdX,sdTop=25,73
# HD background in hd.png coords: h pixel global x = x0+u, bgX=100+2*(x0+u), y bgY=292+2*v
bg_for_hd=np.empty_like(hd)
for v in range(H):
    ys=292+2*v
    row=bg[ys, 100+2*x0 : 100+2*x0+2*W : 2]
    bg_for_hd[v]=row
# 8bit background: r pixel (u,v) -> bg8[73+v,25+u]; 8bit.png is r resized 2x -> sample bg8 at (25+u/2,73+v/2)
bg_for_r=np.empty_like(r2)
for v in range(H):
    y=sdTop+v//2
    xs=sdX + (np.arange(W)//2)
    bg_for_r[v]=bg8[y, xs]
print("bg_for_hd",bg_for_hd.shape,"bg_for_r",bg_for_r.shape)

dh=np.abs(hd-bg_for_hd).sum(2)
dr=np.abs(r2-bg_for_r).sum(2)
print("HD fg vs bg: mean %.2f >60=%d (%.2f%% of %d)"%(dh.mean(),(dh>60).sum(),100*(dh>60).sum()/dh.size,dh.size))
print("R  fg vs bg: mean %.2f >60=%d (%.2f%%)"%(dr.mean(),(dr>60).sum(),100*(dr>60).sum()/dr.size))

def comps(mask,minarea):
    lab,n=ndi.label(mask)
    out=[]
    for i,sl in enumerate(ndi.find_objects(lab),1):
        if sl is None: continue
        a=int((lab[sl]==i).sum())
        if a<minarea: continue
        y0,y1=sl[0].start,sl[0].stop; x0_,x1=sl[1].start,sl[1].stop
        out.append((a,x0_,y0,x1-1,y1-1))
    out.sort(reverse=True); return out

print("\n=== HD foreground comps (>60, minarea 1000) ===")
for a,x0_,y0,x1,y1 in comps(dh>60,1000)[:12]:
    print(f"area={a:6d} box=({x0_},{y0})-({x1},{y1}) size={x1-x0_+1}x{y1-y0+1}")
print("\n=== 8bit foreground comps (>60, minarea 250) ===")
for a,x0_,y0,x1,y1 in comps(dr>60,250)[:12]:
    print(f"area={a:6d} box=({x0_},{y0})-({x1},{y1}) size={x1-x0_+1}x{y1-y0+1}")

# Top-right region foreground
print("\n=== top-right in each (x>=75%%W, y<50%%H) ===")
def reg(name,m,thr):
    ys=slice(0,H//2); xs=slice(int(W*0.75),W)
    mm=m[ys,xs]>thr
    print(name,"fg pixels",int(mm.sum()),"of",mm.size,"= %.2f%%"% (100*mm.sum()/mm.size))
    for a,x0_,y0,x1,y1 in comps(m[ys,xs]>thr,100)[:6]:
        print("   comp area",a,"box local",(x0_,y0,x1,y1),"global",(x0_+int(W*0.75),y0,x1+int(W*0.75),y1))
reg("HD",dh,60); reg("8bit",dr,60)
