#!/usr/bin/env python3
# Issue #47i: HD-Dump (h00000) gegen 8-Bit-Referenz (r00000) und gegen das
# HD-Hintergrund-Asset 0026_bchclub.png. Zeigt, dass die hellen Huettenflaechen
# rechts in beiden Ebenen aus dem Hintergrund stammen.
# Aufruf aus reports/konform/issue47i/:
#   python3 pixel_region_47i.py
from PIL import Image
import numpy as np

r = np.asarray(Image.open('run_room26/dumps/r00000.ppm').convert('RGB')).astype(int)
h = np.asarray(Image.open('run_room26/dumps/h00000.ppm').convert('RGB')
               .resize((640, 480), Image.BOX)).astype(int)
bg = np.asarray(Image.open('../../../hd/backgrounds/0026_bchclub.png').convert('RGB')
                .resize((640, 480), Image.BOX)).astype(int)
boxes = {
    'rechts-oben': (500, 140, 610, 235),
    'rechts-unten': (500, 250, 610, 310),
    'mitte': (225, 130, 350, 200),
    'Guybrush': (160, 180, 260, 280),
    'Tanning-Oil': (260, 170, 300, 230),
}
for label, arr in (('hd_vs_8bit', np.abs(h - r).sum(axis=2)),
                   ('bg_vs_8bit', np.abs(bg - r).sum(axis=2)),
                   ('bg_vs_hd', np.abs(bg - h).sum(axis=2))):
    print(f'{label}: global mean={arr.mean():.2f}')
    for name, (x0, y0, x1, y1) in boxes.items():
        reg = arr[y0:y1, x0:x1]
        print(f'  {name:14s} mean={reg.mean():6.2f} max={int(reg.max()):3d} '
              f'pixels>60={int((reg > 60).sum())}')
