#!/usr/bin/env python3
"""Erzeugt aus den HD-Komposit-Dumps die Cursor-Ausschnitte und das Vergleichsbild."""
import os
import numpy as np
from PIL import Image, ImageDraw

BASE = os.path.dirname(os.path.abspath(__file__))
PROOF = os.path.join(BASE, 'proof')
# Rohdumps (nicht eingecheckt, zu gross); Ausschnitte und Messung sind eingecheckt.
DUMPS = os.environ.get('C48B_DUMPS', os.path.abspath(os.path.join(
    BASE, '..', '..', '..', '..', 'work', 'c48b_dumps')))
CASES = [
    ('before_hotspot', os.path.join(DUMPS, 'before_hotspot_hd_seq/hd_seq/h00199.ppm'),
     (904, 180, 320, 224), 'VORHER'),
    ('after_hotspot', os.path.join(DUMPS, 'after_hotspot_hd_seq/h00199.ppm'),
     (904, 180, 320, 224), 'NACHHER'),
    ('after_white', os.path.join(DUMPS, 'after_white_hd_seq/h00199.ppm'),
     (-56, 460, 320, 224), 'weiss'),
    ('after_inventory2', os.path.join(DUMPS, 'after_inventory2_hd_seq/h00065.ppm'),
     (1124, 944, 320, 224), 'Inventar'),
]


def read_ppm(path):
    with open(path, 'rb') as f:
        data = f.read()
    parts = data.split(maxsplit=4)
    w, h = int(parts[1]), int(parts[2])
    return np.frombuffer(parts[4], dtype=np.uint8).reshape(h, w, 3)


def crop(path, rect):
    a = read_ppm(path)
    # Dumps sind mit Schritt 2 aus dem Komposit entstanden.
    x, y, w, h = [v // 2 for v in rect]
    H, W = a.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    return a[y0:y1, x0:x1]


def main():
    imgs = {}
    for name, path, rect, label in CASES:
        c = crop(path, rect)
        imgs[name] = c
        out = os.path.join(PROOF, name, 'cursor_rect.png')
        Image.fromarray(c).save(out)
        print('%s %s %s' % (name, label, c.shape))

    a = imgs['before_hotspot']
    b = imgs['after_hotspot']
    zoom = 5
    pad = 8
    label_h = 22
    wa = a.shape[1] * zoom
    wb = b.shape[1] * zoom
    ha = a.shape[0] * zoom
    canvas = Image.new('RGB', (wa + wb + 3 * pad, max(ha, b.shape[0] * zoom) + label_h + 2 * pad),
                       (24, 24, 24))
    draw = ImageDraw.Draw(canvas)
    ia = Image.fromarray(a).resize((wa, ha), Image.NEAREST)
    ib = Image.fromarray(b).resize((wb, b.shape[0] * zoom), Image.NEAREST)
    canvas.paste(ia, (pad, label_h + pad))
    canvas.paste(ib, (2 * pad + wa, label_h + pad))
    draw.text((pad, 4), 'VORHER  (weiss, Zustand 0)', fill=(255, 255, 255))
    draw.text((2 * pad + wa, 4), 'NACHHER (rot, Zustand 1)', fill=(255, 255, 255))
    out = os.path.join(BASE, 'VORHER_NACHHER_cursor_hotspot.png')
    canvas.save(out)
    print('vergleich', out, canvas.size)


if __name__ == '__main__':
    main()
