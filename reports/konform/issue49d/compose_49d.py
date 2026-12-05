#!/usr/bin/env python3
"""Vorher/Nachher-Bild fuer #49d mit NEAREST-Zoom.

VORHER = tatsaechlicher bilinearer SD-Cursor aus dem #49-Lauf
(reports/konform/issue49/data/bg_after.png). NACHHER = der scharfe Kandidat,
mit der Engine-Blendformel (Alpha-ueber) auf denselben HD-Frame
(bg_after_noc.png) komponiert. Der Kandidat laeuft nicht in der Engine,
deshalb ist das Nachher-Bild als "simuliert" gekennzeichnet.
"""
import os
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(BASE, '..', '..', '..'))
SRC = os.path.join(REPO, 'reports', 'konform', 'issue49', 'data')
CAND = os.path.join(BASE, 'kandidatenpack', 'objects',
                    '0003_system-cursor-icon_0000.png')

# Cursorbox im Dump (halbe HD-Aufloesung), siehe BEFUND_49.
BX, BY, BW, BH = 572, 430, 160, 112
MARGIN = 20
X0, Y0 = BX - MARGIN, BY - MARGIN
X1, Y1 = BX + BW + MARGIN, BY + BH + MARGIN
ZOOM = 4


def crop(path):
    return Image.open(path).convert('RGB').crop((X0, Y0, X1, Y1))


def main():
    vorher = crop(os.path.join(SRC, 'bg_after.png'))
    nachher = crop(os.path.join(SRC, 'bg_after_noc.png'))

    cand = Image.open(CAND).convert('RGBA').resize((BW, BH), Image.NEAREST)
    nachher = nachher.convert('RGBA')
    nachher.alpha_composite(cand, (BX - X0, BY - Y0))
    nachher = nachher.convert('RGB')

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
    d.text((8, 6), 'VORHER: bilinear (Ist)', fill=(230, 230, 230), font=font)
    d.text((w * ZOOM + 20, 6),
           'NACHHER: Kandidat scharf (simuliert)', fill=(230, 230, 230),
           font=font)

    ziel = os.path.join(BASE, 'vorher_nachher_49d.png')
    out.save(ziel)
    vorher_z.save(os.path.join(BASE, 'vorher.png'))
    nachher_z.save(os.path.join(BASE, 'nachher.png'))
    print('geschrieben', ziel, out.size)
    print('Region Dump:', (X0, Y0, X1, Y1), 'Zoom', ZOOM)


if __name__ == '__main__':
    main()
