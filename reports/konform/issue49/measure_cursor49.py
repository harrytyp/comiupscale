#!/usr/bin/env python3
"""Kennzahlen zur Cursorflaeche im HD-Komposit (Issue #49).

Vergleicht je Frame das Bild mit Cursor gegen denselben Frame mit
HD_SUPPRESS_CURSOR=1. Aus CURSORTRACE im Laufprotokoll kommt die Cursorbox
(ox, oy, cw, ch, k). Innerhalb dieser Box wird die sichtbare Cursorflaeche aus
dem Nachher-Lauf bestimmt und fuer beide Laeufe dieselbe Flaeche gemessen:
identische Nachbarpixel (Blockigkeit), harte Kanten und mittlerer Gradient.
"""
import os
import re
import sys
import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))


def read_image(path):
    return np.asarray(Image.open(path).convert('RGB')).astype(np.int16)


def cursor_box(logname):
    pat = re.compile(r'CURSORTRACE mx=(\d+) my=(\d+) hs=\((\d+),(\d+)\) '
                     r'ox=(-?\d+) oy=(-?\d+) cw=(\d+) ch=(\d+) k=(\d+)')
    box = None
    with open(os.path.join(BASE, 'logs', logname), 'r', errors='replace') as f:
        for line in f:
            m = pat.search(line)
            if m and int(m.group(1)) != 104:
                box = tuple(int(m.group(i)) for i in range(5, 10))
    if not box:
        raise SystemExit('kein CURSORTRACE in logs/%s' % logname)
    # Dumps sind mit HD_CAPTURE_STEP=2 halbiert.
    ox, oy, cw, ch, k = box
    return (ox // 2, oy // 2, (ox + cw * k) // 2 - 1, (oy + ch * k) // 2 - 1)


def kennzahlen(mask, img, region):
    x0, y0, x1, y1 = region
    sub = img[y0:y1 + 1, x0:x1 + 1]
    m = mask[y0:y1 + 1, x0:x1 + 1]
    d = np.abs(np.diff(sub, axis=1)).max(axis=2)
    e = np.abs(np.diff(sub, axis=0)).max(axis=2)
    okh = m[:, 1:] & m[:, :-1]
    okv = m[1:, :] & m[:-1, :]
    gleich = int((d[okh] == 0).sum() + (e[okv] == 0).sum())
    paare = int(okh.sum() + okv.sum())
    kanten = int((d[okh] > 24).sum() + (e[okv] > 24).sum())
    kanten128 = int((d[okh] > 128).sum() + (e[okv] > 128).sum())
    grad = float((d[okh].mean() if okh.any() else 0.0) +
                 (e[okv].mean() if okv.any() else 0.0)) / 2.0
    return {
        'pixel': int(m.sum()),
        'paare': paare,
        'gleich_prozent': 100.0 * gleich / paare if paare else 0.0,
        'kanten_gt24': kanten,
        'kanten_gt128': kanten128,
        'grad_mittel': grad,
    }


def main():
    frame = sys.argv[1] if len(sys.argv) > 1 else '00002'
    paar = [
        ('before', 'data/bg_before.png', 'data/bg_before_noc.png', 'before_bg.log'),
        ('after', 'data/bg_after.png', 'data/bg_after_noc.png', 'after_bg.log'),
    ]
    daten = {}
    for name, mit, ohne, log in paar:
        box = cursor_box(log)
        a = read_image(os.path.join(BASE, mit))
        b = read_image(os.path.join(BASE, ohne))
        mask = np.abs(a - b).max(axis=2) > 8
        daten[name] = (a, mask, box)

    # Sichtbare Zeilen aus dem Nachher-Lauf innerhalb der Cursorbox. Eine Zeile
    # zaehlt nur, wenn mehr als die Haelfte ihrer Breite vom Cursor bedeckt ist;
    # so fallen einzelne Hintergrundpixel aus dem Rauschabstand heraus.
    x0, y0, x1, y1 = daten['after'][2]
    m = daten['after'][1][y0:y1 + 1, x0:x1 + 1]
    breite = x1 - x0 + 1
    zeilen = np.where(m.sum(axis=1) > breite // 2)[0]
    if len(zeilen) == 0:
        zeilen = np.where(m.any(axis=1))[0]
    fenster = (x0, y0 + int(zeilen.min()), x1, y0 + int(zeilen.max()))

    for name, (a, mask, box) in daten.items():
        k = kennzahlen(mask, a, fenster)
        print('%s frame=%s cursorbox=%s fenster=%s pixel=%d gleich=%.2f%% '
              'kanten>24=%d kanten>128=%d grad_mittel=%.2f'
              % (name, frame, box, fenster, k['pixel'], k['gleich_prozent'],
                 k['kanten_gt24'], k['kanten_gt128'], k['grad_mittel']))

        fx0, fy0, fx1, fy1 = fenster
        pad = 8
        crop = a[max(0, fy0 - pad):fy1 + 1 + pad, max(0, fx0 - pad):fx1 + 1 + pad]
        Image.fromarray(crop.astype(np.uint8)).resize(
            (crop.shape[1] * 3, crop.shape[0] * 3), Image.NEAREST).save(
                os.path.join(BASE, 'cursor_%s_zoom.png' % name))
        Image.fromarray((mask.astype(np.uint8) * 255)).save(
            os.path.join(BASE, 'cursor_%s_maske.png' % name))


if __name__ == '__main__':
    main()
