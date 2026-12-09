#!/usr/bin/env python3
"""Vorher/Nachher-Bild fuer #49r als NEAREST-Zoom.

VORHER = Ist-Asset hd/objects/0003_system-cursor-icon_0000.png (weiss).
NACHHER = 49r-Kandidat hd_candidate49r/objects/..._0000.png.
Beide 320x224 RGBA, gleiche bbox. Auf dunklem Schachbrett komponiert, damit
transparente Flaeche und harte Kanten sichtbar bleiben. Zoom = NEAREST.

Aufruf:  python3 compose_49r.py
"""
import os
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(BASE, '..', '..', '..'))
VORHER = os.path.join(REPO, 'hd', 'objects',
                      '0003_system-cursor-icon_0000.png')
NACHHER = os.path.join(REPO, 'hd_candidate49r', 'objects',
                       '0003_system-cursor-icon_0000.png')

BX0, BY0, BX1, BY1 = 108, 64, 171, 139
MARGIN = 20
X0, Y0 = BX0 - MARGIN, BY0 - MARGIN
X1, Y1 = BX1 + 1 + MARGIN, BY1 + 1 + MARGIN
ZOOM = 4


def checker(w, h, a=34, b=44):
    bg = Image.new('RGB', (w, h), (a, a, a))
    px = bg.load()
    for y in range(h):
        for x in range(w):
            if ((x // 8) + (y // 8)) % 2:
                px[x, y] = (b, b, b)
    return bg


def crop(path):
    im = Image.open(path).convert('RGBA').crop((X0, Y0, X1, Y1))
    bg = checker(im.width, im.height).convert('RGBA')
    bg.alpha_composite(im)
    return bg.convert('RGB')


def main():
    vorher = crop(VORHER)
    nachher = crop(NACHHER)
    w, h = vorher.size
    vorher_z = vorher.resize((w * ZOOM, h * ZOOM), Image.NEAREST)
    nachher_z = nachher.resize((w * ZOOM, h * ZOOM), Image.NEAREST)

    label_h = 34
    out = Image.new('RGB', (w * ZOOM * 2 + 12, h * ZOOM + label_h),
                    (20, 22, 26))
    out.paste(vorher_z, (0, label_h))
    out.paste(nachher_z, (w * ZOOM + 12, label_h))
    d = ImageDraw.Draw(out)
    try:
        font = ImageFont.truetype(
            '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 20)
    except Exception:
        font = ImageFont.load_default()
    d.text((8, 6), 'VORHER: Ist-Asset 64x76', fill=(230, 230, 230), font=font)
    d.text((w * ZOOM + 20, 6), 'NACHHER: 49r 64x76 hart',
           fill=(230, 230, 230), font=font)

    ziel = os.path.join(BASE, 'vorher_nachher_49r.png')
    out.save(ziel)
    print('geschrieben', ziel, out.size)
    print('Region:', (X0, Y0, X1, Y1), 'Zoom', ZOOM)


if __name__ == '__main__':
    main()
