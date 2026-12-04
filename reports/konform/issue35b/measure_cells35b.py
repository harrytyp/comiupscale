#!/usr/bin/env python3
"""Issue #35b: Welche Cursor-Zelle passt zu welchem Asset?

Offline-Messung, kein Spielstart. Verglichen werden die beiden committeten
80x56-CursorDumps (BMP) mit beiden 320x224-HD-Cursor-Assets. Das HD-Asset wird
dafuer in 16 Kacheln a 80x56 (4x4) zerlegt und zusaetzlich als Ganzes auf
80x56 heruntergerechnet (Faktor 4, nearest), weil die SD-Vorlage von obj 105
selbst 80x56 ist.

Metrik wie in den anderen Befunden: je Pixel |dR|+|dG|+|dB| > 25.
Verglichen wird auf der Vereinigung der deckenden Pixel (alpha>0).
"""
from PIL import Image
import numpy as np
import os

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(BASE)))
OBJ = '/opt/data/local/comi-hd-repo/release/linux/game/hd/objects'
BMPS = [os.path.join(ROOT, 'reports/konform/issue35',
                     'cursor_000001_d44230a2.bmp'),
        os.path.join(ROOT, 'reports/konform/issue35',
                     'cursor_000002_77a0f246.bmp')]
PNGS = [os.path.join(OBJ, '0003_system-cursor-icon_0000.png'),
        os.path.join(OBJ, '0003_system-cursor-icon_0001.png')]
THR = 25


def rgba(path):
    return np.asarray(Image.open(path).convert('RGBA')).astype(np.int32)


def bbox(on):
    ys, xs = np.where(on)
    if len(xs) == 0:
        return None
    return (int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max()))


def diff_count(a, b):
    """a,b 80x56 RGBA. Pixel mit alpha>0 in a oder b und RGB-Abweichung > THR."""
    on = (a[..., 3] > 0) | (b[..., 3] > 0)
    d = np.abs(a[..., :3] - b[..., :3]).sum(axis=2)
    return int(((d > THR) & on).sum()), int(on.sum())


bmps = [rgba(p) for p in BMPS]
for p in BMPS:
    a = rgba(p)
    on = a[..., 3] > 0
    print('BMP %-36s size=%dx%d opaque=%d bbox=%s' %
          (os.path.basename(p), a.shape[1], a.shape[0], int(on.sum()),
           bbox(on)))

# Zellraster des BMP: 4 Zellen a 20 Spalten, Inhalt y=0..13.
print('\nBMP-Zellen (4 x 20 Spalten, glyph-bbox lokal):')
for name, a in zip([os.path.basename(p) for p in BMPS], bmps):
    for ci in range(4):
        c = a[:, ci * 20:(ci + 1) * 20]
        dark = (c[..., 3] > 0) & (c[..., :3].sum(axis=2) < 720)
        print('  %s zelle%d opaque=%3d dunkel=%2d bbox=%s' %
              (name, ci, int((c[..., 3] > 0).sum()), int(dark.sum()),
               bbox(dark)))

for png in PNGS:
    a = rgba(png)
    print('\nPNG %-36s size=%dx%d opaque=%d bbox=%s' %
          (os.path.basename(png), a.shape[1], a.shape[0],
           int((a[..., 3] > 0).sum()), bbox(a[..., 3] > 0)))
    print('  Kachel x BMP: kachel, opaque, bbox, diff1, diff2, union')
    for ry in range(4):
        for rx in range(4):
            t = a[ry * 56:(ry + 1) * 56, rx * 80:(rx + 1) * 80]
            on = t[..., 3] > 0
            d1, u1 = diff_count(t, bmps[0])
            d2, u2 = diff_count(t, bmps[1])
            print('  r%d c%d opaque=%4d bbox=%-18s diff1=%4d diff2=%4d union=%d' %
                  (ry, rx, int(on.sum()), str(bbox(on)), d1, d2, u1))
    # Ganzes Asset auf 80x56 herunterrechnen (Faktor 4) und vergleichen.
    small = np.asarray(Image.open(png).convert('RGBA').resize((80, 56),
                                                             Image.NEAREST)).astype(np.int32)
    d1, u1 = diff_count(small, bmps[0])
    d2, u2 = diff_count(small, bmps[1])
    print('  GANZES ASSET /4 -> 80x56: opaque=%d bbox=%s diff1=%d diff2=%d union=%d' %
          (int((small[..., 3] > 0).sum()), bbox(small[..., 3] > 0), d1, d2, u1))

# Gegenprobe am gerenderten Band aus h00000 (1280x960, halbes Komposit).
h = os.path.join(ROOT, 'reports/konform/issue35/h00000_fresh_noclick.png')
b = np.asarray(Image.open(h).convert('RGB')).astype(np.int32).mean(axis=2)
x0, x1, y0, y1 = 140, 300, 62, 90
sub = b[y0:y1, x0:x1]
print('\nRendered band h00000 (%d,%d,%d,%d): white_frac=%.3f' %
      (x0, x1, y0, y1, float((sub > 230).mean())))
# Dark components per 20-SD-px column in the band (effective k = 2 in the dump).
print('  k-Effektiv im 1280x960-Dump = _hdScale/2 = %d' % (4 // 2))
for zelle in range(4):
    # surface x = zelle*20; image x = 140 + zelle*20*k_eff
    cx0 = x0 + zelle * 20 * 2
    cx1 = cx0 + 20 * 2
    col = sub[:, cx0 - x0:cx1 - x0]
    dark = col < 100
    ys, xs = np.where(dark)
    if len(xs):
        print('  zelle%d image x=%d..%d dunkle pixel=%d bbox=(%d..%d,%d..%d)' %
              (zelle, cx0, cx1 - 1, int(dark.sum()), int(cx0 + xs.min()),
               int(cx0 + xs.max()), int(y0 + ys.min()), int(y0 + ys.max())))
    else:
        print('  zelle%d image x=%d..%d keine dunklen pixel' %
              (zelle, cx0, cx1 - 1))
# Native Rechnung.
print('  native: ox=(mx-hsx)*k=(104-34)*4=%d, im Dump /2=%d' %
      ((104 - 34) * 4, (104 - 34) * 4 // 2))
