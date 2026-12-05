#!/usr/bin/env python3
"""Scharfer HD-Kandidat fuer das Fadenkreuz (Issue #49d, Melder-Option c).

Zeichnet das Fadenkreuz als gekreuzte Knochen (X) aus Kapseln mit
abgerundeten Enden: weisse Fuellung, satte schwarze Kontur, harte Kanten.
Zwei Zustaende, belegt ueber hd/object_map.json Objekt 105
(0003_system-cursor-icon_0000.png = normal, _0001.png = roter Hotspot).

Leinwand 320x224 (= 4x SD-Flaeche 80x56). Die deckende bbox ist auf
x=64..243, y=36..215 gesetzt, identisch zu hd/objects/0003_bullseye-icon_0000.png.
Kein Filter-Upscale, hd/ bleibt unberuehrt.
"""
import os
from PIL import Image, ImageDraw

W, H = 320, 224
BX0, BY0, BX1, BY1 = 64, 36, 243, 215
BW, BH = BX1 - BX0 + 1, BY1 - BY0 + 1  # 180 x 180

WORK = 720
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   'kandidatenpack', 'objects')


def bone_mask(scale, black=True):
    """Ein X aus zwei Knochen. Rueckgabe: L-Maske (255 = Form).

    black=True zeichnet die aeussere Kontur, black=False die weisse Fuellung.
    """
    S = WORK * scale
    m = Image.new('L', (S, S), 0)
    d = ImageDraw.Draw(m)
    if black:
        r_knob, w_shaft = 78 * scale, 42 * scale
    else:
        r_knob, w_shaft = 58 * scale, 26 * scale
    a0, b0 = r_knob, S - r_knob
    # zwei diagonale Knochen: (a0,a0)-(b0,b0) und (b0,a0)-(a0,b0)
    for (x0, y0), (x1, y1) in [((a0, a0), (b0, b0)),
                               ((b0, a0), (a0, b0))]:
        d.line([(x0, y0), (x1, y1)], fill=255, width=int(2 * w_shaft))
        for cx, cy in ((x0, y0), (x1, y1)):
            d.ellipse([cx - r_knob, cy - r_knob, cx + r_knob, cy + r_knob],
                      fill=255)
    return m


def render(fill_rgb):
    ss = 4
    S = WORK * ss
    # Aeussere schwarze Form, innen transparent, dann Fuellung.
    black = bone_mask(ss, black=True)
    white = bone_mask(ss, black=False)
    rgba = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    rgb = Image.new('RGB', (S, S), (0, 0, 0))
    # Kontur: ueberall wo die aeussere Form steht
    rgba.paste((0, 0, 0, 255), (0, 0), black)
    rgb.paste((0, 0, 0), (0, 0), black)
    # Fuellung
    rgba.paste(fill_rgb + (255,), (0, 0), white)
    rgb.paste(fill_rgb, (0, 0), white)

    # Auf Ziel-bbox herunterskalieren und in 320x224 setzen.
    rgba = rgba.resize((BW, BH), Image.LANCZOS)
    canvas = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    canvas.paste(rgba, (BX0, BY0), rgba)
    # Kanten wieder hart machen: Alpha binaer, aber Farben unveraendert.
    px = canvas.load()
    for y in range(H):
        for x in range(W):
            r, g, b, a = px[x, y]
            px[x, y] = (r, g, b, 255) if a >= 128 else (0, 0, 0, 0)
    return canvas


def check(img, name):
    a = img.getchannel('A')
    bb = a.getbbox()
    print('%s bbox=%s size=%s' % (name, bb, img.size))


def main():
    os.makedirs(OUT, exist_ok=True)
    states = [
        ('0003_system-cursor-icon_0000.png', (255, 255, 255), 'weiss'),
        ('0003_system-cursor-icon_0001.png', (255, 20, 0), 'rot'),
    ]
    for fn, rgb, label in states:
        img = render(rgb)
        check(img, label)
        path = os.path.join(OUT, fn)
        img.save(path)
        print('geschrieben', path)
    print('Ziel-bbox x=%d..%d y=%d..%d' % (BX0, BX1, BY0, BY1))


if __name__ == '__main__':
    main()
