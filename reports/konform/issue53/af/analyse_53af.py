#!/usr/bin/env python3
# Issue #53af: 8-Bit-Vergleich pre (geschlossen) vs open (Brett offen).
from PIL import Image
import numpy as np

def load(p):
    return np.asarray(Image.open(p).convert('RGB')).astype(int)

def stats(d, pre, opn, objs):
    a = load(f'{d}/dumps/r{pre:05d}.ppm')
    b = load(f'{d}/dumps/r{opn:05d}.ppm')
    sdX = int(open(f'{d}/dumps/cam.txt').read().splitlines()[opn].split()[1])
    print(f'== {d}: pre=r{pre:05d} open=r{opn:05d} sdX={sdX} 8bit={a.shape[1]}x{a.shape[0]}')
    for name, x, y, w, h in objs:
        x0 = max(0, x - sdX); x1 = min(a.shape[1], x - sdX + w)
        y0 = max(0, y); y1 = min(a.shape[0], y + h)
        if x1 <= x0 or y1 <= y0:
            print(f'  {name:12s} ausserhalb 8-Bit-Fenster')
            continue
        pa = a[y0:y1, x0:x1]; pb = b[y0:y1, x0:x1]
        dmax = np.abs(pa - pb).max(axis=2)
        print(f'  {name:12s} ({x0},{y0},{x1-x0}x{y1-y0}) same={100*(dmax<=40).mean():5.1f}% '
              f'chg={100*(dmax>40).mean():5.1f}% mean_abs={np.abs(pa-pb).mean():6.2f}')

stats('before', 69, 84, [
    ('plaque383', 512, 376, 48, 40),
    ('statue376', 244, 264, 104, 160),
])
stats('before15', 67, 83, [
    ('warn430', 832, 208, 56, 40),
    ('trail431', 848, 240, 40, 32),
    ('piratA4', 174, 224, 206, 216),
])
