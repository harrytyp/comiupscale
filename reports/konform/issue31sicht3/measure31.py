#!/usr/bin/env python3
# Nachrechnung Issue #31 Sichtpaar Raum 40 (shipcom1), Frame h00000/r00000.
# Aufruf:
#   /opt/data/local/comi-hd-repo/venv/bin/python \
#     reports/konform/issue31sicht3/measure31.py
# Erwartet das Sichtpaar unter reports/sicht/31/ (neben diesem Skript im Repo).
# Geometrie aus cam.txt Frame 0: sdX=25, sdTop=73; hd.png ist h00000 ungeschnitten
# (x0=0) und 2x Bildschirm; HD-Hintergrund 0040_shipcom1.png ist 4x Raum.
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[3]      # /opt/data/worktrees/comi-c
SICHT = ROOT / "reports/sicht/31"
BGHD = Path("/opt/data/local/comi-hd-repo/hd/backgrounds/0040_shipcom1.png")
BG8  = Path("/opt/data/projects/comi-hd/work/extract-full/backgrounds/0040_bg.png")

def load(p): return np.asarray(Image.open(p).convert("RGB"), dtype=np.int16)

hd = load(SICHT/"hd.png"); r2 = load(SICHT/"8bit.png")
H, W, _ = hd.shape
d = np.abs(hd - r2).sum(2)
print(f"Bildpaar {W}x{H}, Pixel gesamt {d.size}")
print(f"mittlere Abweichung pro Kanal {np.abs(hd-r2).mean():.3f}")
print(f"mittlere Abweichung RGB-Summe {d.mean():.3f}")
print(f"Pixel RGB-Summe>25 {int((d>25).sum())} = {100*(d>25).sum()/d.size:.2f}%")
print(f"Pixel RGB-Summe>40 {int((d>40).sum())} = {100*(d>40).sum()/d.size:.2f}%")

def boxreport(name, x0, y0, x1, y1):
    dd = d[y0:y1+1, x0:x1+1]
    print(f"{name}: Box=({x0},{y0})-({x1},{y1}) {x1-x0+1}x{y1-y0+1} "
          f"Flaeche={dd.size}px ({100*dd.size/d.size:.2f}%) MADsum={dd.mean():.2f} "
          f"max={int(dd.max())} >40={100*(dd>40).sum()/dd.size:.2f}%")

print("\n-- Bereiche --")
boxreport("oben rechts x>=922,y<480", 922, 0, W-1, 479)
boxreport("ganz rechts x>=760,y<500", 760, 0, W-1, 499)

print("\n-- Differenz-Zusammenhaenge RGB-Summe>40, min 200px --")
lab, n = ndi.label(d > 40)
rows = []
for i, sl in enumerate(ndi.find_objects(lab), 1):
    if sl is None: continue
    a = int((lab[sl] == i).sum())
    if a < 200: continue
    rows.append((a, sl[1].start, sl[0].start, sl[1].stop-1, sl[0].stop-1))
rows.sort(reverse=True)
for a, x0, y0, x1, y1 in rows:
    print(f"  area={a:6d} box=({x0},{y0})-({x1},{y1}) {x1-x0+1}x{y1-y0+1}")

print("\n-- Vordergrund gegen Hintergrund (RGB-Summe>60) --")
bg  = load(BGHD); bg8 = load(BG8)
sdX, sdTop, x0 = 25, 73, 0
bg_hd = np.empty_like(hd)
for v in range(H):
    bg_hd[v] = bg[4*sdTop + 2*v, 4*sdX + 2*x0 : 4*sdX + 2*x0 + 2*W : 2]
bg_r = np.empty_like(r2)
xx = sdX + (np.arange(W)//2)
for v in range(H):
    bg_r[v] = bg8[sdTop + v//2, xx]
dh = np.abs(hd - bg_hd).sum(2); dr = np.abs(r2 - bg_r).sum(2)

def comps(m, minarea):
    lab, n = ndi.label(m)
    out = []
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        if sl is None: continue
        a = int((lab[sl] == i).sum())
        if a < minarea: continue
        out.append((a, sl[1].start, sl[0].start, sl[1].stop-1, sl[0].stop-1))
    out.sort(reverse=True); return out

for name, m, ma in (("HD", dh, 1000), ("8bit", dr, 250)):
    print(f"  {name} Vordergrundflaechen (min {ma}px):")
    for a, x0_, y0_, x1_, y1_ in comps(m > 60, ma):
        print(f"    area={a:6d} box=({x0_},{y0_})-({x1_},{y1_}) {x1_-x0_+1}x{y1_-y0_+1}")
    ys, xs = slice(0, H//2), slice(int(W*0.75), W)
    print(f"  {name} oben rechts Vordergrundpixel = {int((m[ys,xs]>60).sum())} "
          f"von {(H//2)*(W-int(W*0.75))} = {100*(m[ys,xs]>60).sum()/((H//2)*(W-int(W*0.75))):.2f}%")
