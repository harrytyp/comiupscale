#!/usr/bin/env python3
"""Pixelvergleich #47f2: behaelt das HD-Bild die 8-Bit-Huhn-Pixel am linken Rand?

Liest die committed Crops in reports/konform/issue47f/crops/:
  r_F153/hd_F153 = Hintergrund (Randhuhn in diesem Frame mit sichtbarer Breite 0)
  r_F173/hd_F173, r_F175/hd_F175 = Randhuhn sichtbar, DRAWHC skip=offscreen

Gezaehlt wird im Ausschnitt Display x=0..40, y=110..150. Schwelle: ein Pixel gilt
als Vordergrund, wenn sich mindestens ein RGB-Kanal um >25 von der jeweiligen
Hintergrundaufnahme unterscheidet.
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
CROPS = HERE / 'crops'
THR = 25

def load(name):
    return np.asarray(Image.open(CROPS / name).convert('RGB'), dtype=np.int16)

rb = load('r_F153_links.ppm')
hb = load('hd_F153_links.ppm')
rb_img = Image.open(CROPS / 'r_F153_links.ppm').convert('RGB')
hb_img = Image.open(CROPS / 'hd_F153_links.ppm').convert('RGB')

def fg(arr, bg):
    return np.abs(arr - bg).max(axis=2) > THR

print('Frame  R_Huhn  H_Huhn  gemeinsam  R_nur(Hintergrund im HD)  H_nur')
results = {}
for F in (153, 173, 175):
    r = load(f'r_F{F}_links.ppm')
    h = load(f'hd_F{F}_links.ppm')
    fr = fg(r, rb)
    fh = fg(h, hb)
    both = int((fr & fh).sum())
    r_only = int((fr & ~fh).sum())
    h_only = int((fh & ~fr).sum())
    exact = int((np.abs(r - h).max(axis=2)[fr] <= 2).sum()) if fr.any() else 0
    print(f'{F:5d}  {int(fr.sum()):6d}  {int(fh.sum()):6d}  {both:8d}  {r_only:22d}  {h_only:5d}   (R-Pixel exakt gleich im HD: {exact}/{int(fr.sum())})')
    results[F] = (fr, fh, r_only)

# Markierte Region fuer F173: rotes Rechteck um die 8-Bit-Huhn-Silhouette.
fr, fh, _ = results[173]
ys, xs = np.where(fr)
scale = 8
img = hb_img.resize((hb_img.width * scale, hb_img.height * scale), Image.NEAREST)
d = ImageDraw.Draw(img)
if len(xs):
    d.rectangle([int(xs.min()) * scale, int(ys.min()) * scale,
                 (int(xs.max()) + 1) * scale - 1, (int(ys.max()) + 1) * scale - 1],
                outline=(255, 0, 0), width=2)
img.save(HERE / 'region_marked_F173.png')
print('region_marked_F173.png bbox (Crop-Pixel):',
      (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())) if len(xs) else None)
