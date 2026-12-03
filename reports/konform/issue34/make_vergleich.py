#!/usr/bin/env python3
"""Erzeugt die Vorher/Nachher-Sichtprobe fuer Issue #34.

Zeigt einen dichten Sprenkel-Ausschnitt von 0087_foreign-placard-object_0000.
Vorher: Produktionspack, Alpha-0-Sprenkel rot markiert.
Nachher: Kandidatenpack, gleiche Stelle, keine Markierung noetig.
Beides NEAREST vergroessert, Transparenz als Schachbrett.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

BEFORE = '/opt/data/local/comi-hd-repo/hd/objects/0087_foreign-placard-object_0000.png'
AFTER = '/opt/data/local/comi-hd-repo/hd/objects_candidate34/0087_foreign-placard-object_0000.png'
OUT = '/opt/data/worktrees/comi-b/reports/konform/issue34/vergleich.png'
X0, Y0, W, H = 1189, 1732, 120, 90
ZOOM = 8
S8 = np.ones((3, 3), dtype=np.uint8)


def hole_mask(alpha):
    lab, n = ndimage.label(alpha == 0, structure=S8)
    sizes = np.bincount(lab.ravel(), minlength=n + 1)
    border = set(np.unique(lab[0, :])) | set(np.unique(lab[-1, :]))
    border |= set(np.unique(lab[:, 0])) | set(np.unique(lab[:, -1]))
    klein = [i for i in range(1, n + 1) if i not in border and sizes[i] < 64]
    return np.isin(lab, klein), len(klein), int(sizes[klein].sum()) if klein else 0


def checker(w, h, a=64, b=96):
    yy, xx = np.mgrid[0:h, 0:w]
    base = np.where(((yy // 8) + (xx // 8)) % 2 == 0, a, b).astype(np.uint8)
    return np.dstack([base, base, base])


def panel(path, mark_holes):
    rgba = np.array(Image.open(path).convert('RGBA'))
    alpha = rgba[:, :, 3]
    holes, n, px = hole_mask(alpha)
    crop = rgba[Y0:Y0 + H, X0:X0 + W]
    ch = checker(W, H)
    af = (crop[:, :, 3:4].astype(np.float32) / 255.0)
    rgb = (crop[:, :, :3].astype(np.float32) * af + ch.astype(np.float32) * (1 - af)).astype(np.uint8)
    if mark_holes:
        hm = holes[Y0:Y0 + H, X0:X0 + W]
        rgb[hm] = (255, 0, 0)
    img = Image.fromarray(rgb).resize((W * ZOOM, H * ZOOM), Image.NEAREST)
    return img, n, px


def main():
    left, nl, pl = panel(BEFORE, True)
    right, nr, pr = panel(AFTER, True)
    font_big = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 26)
    font_small = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 19)
    gap, header, footer = 24, 84, 74
    out = Image.new('RGB', (left.width * 2 + gap * 3, header + left.height + footer), (245, 245, 245))
    out.paste(left, (gap, header))
    out.paste(right, (gap * 2 + left.width, header))
    draw = ImageDraw.Draw(out)
    draw.text((gap, 14), 'Issue #34: Alpha-Sprenkel in 0087_foreign-placard-object_0000.png',
              fill=(20, 20, 20), font=font_big)
    draw.text((gap, 50), 'Ausschnitt x=%d..%d, y=%d..%d, NEAREST %dx, Transparenz = Schachbrett, rot = Alpha-0-Sprenkel'
              % (X0, X0 + W, Y0, Y0 + H, ZOOM), fill=(60, 60, 60), font=font_small)
    draw.text((gap, header - 26), 'VORHER (Produktionspack): %d Sprenkel, %d Pixel' % (nl, pl),
              fill=(150, 0, 0), font=font_small)
    draw.text((gap * 2 + left.width, header - 26),
              'NACHHER (Kandidatenpack): %d Sprenkel, %d Pixel' % (nr, pr),
              fill=(0, 110, 0), font=font_small)
    draw.text((gap, header + left.height + 16),
              'Fix: scripts/fill_alpha_speckles.py schliesst nur abgeschlossene Alpha-0-Bereiche unter 64 Pixeln '
              '(8er-Nachbarschaft, nicht am Bildrand).', fill=(40, 40, 40), font=font_small)
    draw.text((gap, header + left.height + 42),
              'Grosse gewollte Innenflaechen (Bilderrahmen, Fenster, Kranz) liegen ueber der Schwelle und bleiben '
              'unveraendert.', fill=(40, 40, 40), font=font_small)
    out.save(OUT)
    print('geschrieben:', OUT, out.size)


if __name__ == '__main__':
    main()
