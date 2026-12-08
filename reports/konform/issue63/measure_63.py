#!/usr/bin/env python3
# Issue #63: Flaeche/Groesse von Mort (Akteur 4, Kostüm 0363) in HD und 8 Bit.
# Frame-Paar h00030/r00030 aus dem Raum-72-Lauf (boot-param=72, build-x11).
# Referenzen: engine-eigener HD-Hintergrund und 8-Bit-Vergleichsvorlage ohne Figuren.
from PIL import Image
import numpy as np

H='reports/konform/issue63/h00030.ppm'
R='reports/konform/issue63/r00030.ppm'
HBG='reports/konform/issue63/refs/hd_bg_loaded_0072.ppm'
RBG='reports/konform/issue63/refs/hd_clean_full_0072.ppm'
# DRAW kostuem actor=4 costume=0363 cel=24 hd=(408,1012) 8bit=(102,253) blit=580x500
# HD-Komposit 2560x1920, PPM-Aufnahme 1280x960 -> Faktor 2.
HD_FULL=(408,1012,580,500)
PPM_DIV=2
B8=(102,253,145,125)

h=np.asarray(Image.open(H).convert('RGB'),dtype=np.int16)
r=np.asarray(Image.open(R).convert('RGB'),dtype=np.int16)
hb=np.asarray(Image.open(HBG).convert('RGB'),dtype=np.int16)
rb=np.asarray(Image.open(RBG).convert('RGB'),dtype=np.int16)

def measure(img, bg, box, thr, tag):
    x,y,w,hh=box
    sub=img[y:y+hh, x:x+w]; bsub=bg[y:y+hh, x:x+w]
    d=np.abs(sub-bsub).sum(axis=2)
    mask=d>thr
    area=int(mask.sum())
    ys,xs=np.nonzero(mask)
    bb=(int(xs.min()),int(ys.min()),int(xs.max()-xs.min()+1),int(ys.max()-ys.min()+1)) if len(xs) else (0,0,0,0)
    print(f"{tag}: suchbox={w}x{hh}@{x},{y} flaeche={area} bbox={bb[0]},{bb[1]},{bb[2]}x{bb[3]}")
    return area,bb

print('Frame h00030/r00030, Schwelle Summe|dRGB|>60 gegen figurenfreie Engine-Referenz')
a_hd,bb_hd=measure(h,hb,(HD_FULL[0]//PPM_DIV,HD_FULL[1]//PPM_DIV,HD_FULL[2]//PPM_DIV,HD_FULL[3]//PPM_DIV),60,'HD(1280x960)')
a_8,bb_8=measure(r,rb,B8,60,'8bit(640x480)')
print(f"Flaeche HD={a_hd} px, 8bit={a_8} px, Verhaeltnis={a_hd/a_8:.3f} (ideal bei 2x linear: 4.0)")
if bb_hd[2] and bb_8[2]:
    print(f"Breite HD/8bit={bb_hd[2]/bb_8[2]:.3f}, Hoehe HD/8bit={bb_hd[3]/bb_8[3]:.3f}")
    print(f"HD-Bbox in 8-Bit-Koordinaten: {bb_hd[0]/2:.1f},{bb_hd[1]/2:.1f} {bb_hd[2]/2:.1f}x{bb_hd[3]/2:.1f}")
