#!/usr/bin/env python3
"""Schaerfemessung fuer den #49d-Kandidaten.

Gleiche Kennzahlen wie reports/konform/issue49/measure_cursor49.py, aber auf
einem einzelnen RGBA-Bild: Maske = deckende Pixel (Alpha >= 128), Flaeche =
eigene deckende bbox. Gemessen werden Kantenpaare mit Sprung >128 im
8-Bit-Kanal, die mittlere Gradientenstaerke und der Anteil identischer
Nachbarpixel.

Aufruf:  python measure_candidate49d.py
"""
import os
import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(BASE, '..', '..', '..'))
CAND = os.path.join(BASE, 'kandidatenpack', 'objects')
HD = os.path.join(REPO, 'hd', 'objects')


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
        'bbox': (x0, y0, x1, y1),
    }


def messe(path):
    a = np.asarray(Image.open(path).convert('RGBA'))
    al = a[..., 3]
    mask = al >= 128
    ys, xs = np.where(mask)
    if len(xs) == 0:
        raise SystemExit('leer: %s' % path)
    region = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))
    img = a[..., :3].astype(np.int16)
    return kennzahlen(mask, img, region)


def zeile(name, k):
    print('%-52s pixel=%4d bbox=%s gleich=%6.2f%% kanten>24=%4d '
          'kanten>128=%4d grad_mittel=%6.2f'
          % (name, k['pixel'], k['bbox'], k['gleich_prozent'],
             k['kanten_gt24'], k['kanten_gt128'], k['grad_mittel']))


def main():
    print('# Issue 49d - Schaerfemessung (Methode wie measure_cursor49.py)')
    # Ist-Werte aus BEFUND_49.md, nicht neu gemessen.
    print('%-52s pixel=%4d bbox=%s gleich=%6.2f%% kanten>24=%4d '
          'kanten>128=%4d grad_mittel=%6.2f'
          % ('SD-bilinear (Ist, BEFUND_49 "vorher")', 4640,
             '(572,430,731,458)', 94.79, 448, 448, 12.61))
    print('  Hinweis: 448/12.61/94.79 stehen in BEFUND_49 in der Spalte '
          '"vorher" (Naechster-Nachbar); die Spalte "nachher" (bilinear) '
          'nennt 4626 px, 0 Kanten>128, 8.43, 83.50%.')
    zeile('Kandidat weiss (X, schwarze Kontur)',
          messe(os.path.join(CAND, '0003_system-cursor-icon_0000.png')))
    zeile('Kandidat rot (Hotspot-Zustand)',
          messe(os.path.join(CAND, '0003_system-cursor-icon_0001.png')))
    zeile('Kontrollwert HD-Asset system-cursor-icon_0000',
          messe(os.path.join(HD, '0003_system-cursor-icon_0000.png')))
    zeile('Kontrollwert HD-Asset system-cursor-icon_0001',
          messe(os.path.join(HD, '0003_system-cursor-icon_0001.png')))


if __name__ == '__main__':
    main()
