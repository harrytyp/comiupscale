#!/usr/bin/env python3
"""Schaerfemessung fuer #49r, gleiche Methode wie measure_candidate49d.py.

Zusaetzlich:
- SD-Form: beide #35-BMPs messen und die in der 80x56-Flaeche liegende
  SD-Glyphe (16x19) aus der harten 4x-Silhouette des Ist-Assets pruefen.
- Form-IoU: Kandidaten-Silhouette auf 16x19 herunterskaliert und gegen die
  SD-Silhouette verglichen.

Aufruf:  python3 measure_candidate49r.py
"""
import os
import numpy as np
from PIL import Image

import draw_candidate49r as D

BASE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(BASE, '..', '..', '..'))
HD = os.path.join(REPO, 'hd', 'objects')
BMP = os.path.join(REPO, 'reports', 'konform', 'issue35')
C49D = os.path.join(REPO, 'reports', 'konform', 'issue49d',
                    'kandidatenpack', 'objects')
C49R = os.path.join(REPO, 'hd_candidate49r', 'objects')

SD_OUTER = np.array([[c == '#' for c in row] for row in D.SD_OUTER])
SD_FILL = np.array([[c == 'O' for c in row] for row in D.SD_FILL])
SD_W, SD_H = 16, 19
SD_PX = int(SD_OUTER.sum())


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
    return kennzahlen(mask, img, region), mask


def form_iou(mask, region):
    x0, y0, x1, y1 = region
    crop = mask[y0:y1 + 1, x0:x1 + 1]
    im = Image.fromarray((crop * 255).astype(np.uint8), 'L')
    im = im.resize((SD_W, SD_H), Image.NEAREST)
    m = np.asarray(im) >= 128
    inter = int((m & SD_OUTER).sum())
    union = int((m | SD_OUTER).sum())
    return 100.0 * inter / union if union else 0.0


def zeile(name, k, iou=None):
    extra = '' if iou is None else ' form_iou=%5.2f%%' % iou
    print('%-50s pixel=%5d bbox=%s gleich=%6.2f%% kanten>24=%5d '
          'kanten>128=%5d grad_mittel=%6.2f%s'
          % (name, k['pixel'], k['bbox'], k['gleich_prozent'],
             k['kanten_gt24'], k['kanten_gt128'], k['grad_mittel'], extra))


def sd_bmp(name):
    p = os.path.join(BMP, name)
    a = np.asarray(Image.open(p).convert('RGBA'))
    al = a[..., 3]
    for thr, label in ((0, 'alpha>0'), (128, 'alpha>=128')):
        m = al > thr
        ys, xs = np.where(m)
        bw = int(xs.max() - xs.min() + 1)
        bh = int(ys.max() - ys.min() + 1)
        print('  %-28s %-11s px=%4d bbox=%s x4=%dx%d'
              % (name, label, int(m.sum()),
                 (int(xs.min()), int(ys.min()), int(xs.max()),
                  int(ys.max())), bw * 4, bh * 4))


def main():
    print('# Issue 49r - Schaerfemessung (Methode wie 49d)')
    print('SD 16x19: px=%d bbox=(27,16,42,34) -> x4=%dx%d an (108,64)'
          % (SD_PX, SD_W * 4, SD_H * 4))

    print('\n[SD-Form: #35-BMPs, wie gespeichert]')
    sd_bmp('cursor_000001_d44230a2.bmp')
    sd_bmp('cursor_000002_77a0f246.bmp')
    print('  Hinweis: beide BMPs enthalten eine weisse 80x14-Leiste, nicht die')
    print('  16x19-Glyphe. Die SD-Form wird deshalb aus der harten 4x-Silhouette')
    print('  des Ist-Assets gelesen; diese ist blockweise uniform.')

    print('\n[Messung]')
    # 49d: Zahlen aus messung_49d.txt uebernommen, Form-IoU aus der Datei.
    k49d, m49d = messe(os.path.join(
        C49D, '0003_system-cursor-icon_0000.png'))
    print('%-50s pixel=11125 bbox=(64, 36, 243, 215) gleich= 58.60%% '
          'kanten>24= 2574 kanten>128= 1180 grad_mittel= 15.33 form_iou=%5.2f%%'
          % ('49d Kandidat weiss (uebernommen aus messung_49d.txt)',
             form_iou(m49d, k49d['bbox'])))

    ki, mi = messe(os.path.join(HD, '0003_system-cursor-icon_0000.png'))
    zeile('Ist-Asset system-cursor-icon_0000', ki, form_iou(mi, ki['bbox']))
    ki1, mi1 = messe(os.path.join(HD, '0003_system-cursor-icon_0001.png'))
    zeile('Ist-Asset system-cursor-icon_0001', ki1, form_iou(mi1, ki1['bbox']))

    k0, m0 = messe(os.path.join(C49R, '0003_system-cursor-icon_0000.png'))
    zeile('49r Kandidat weiss', k0, form_iou(m0, k0['bbox']))
    k1, m1 = messe(os.path.join(C49R, '0003_system-cursor-icon_0001.png'))
    zeile('49r Kandidat rot (255,20,0)', k1, form_iou(m1, k1['bbox']))

    print('\nweiche Kanten (24<diff<=128) = kanten>24 - kanten>128:')
    for name, k in [('Ist _0000', ki), ('49d weiss (uebernommen)', k49d),
                    ('49r weiss', k0)]:
        print('  %-26s %d' % (name, k['kanten_gt24'] - k['kanten_gt128']))


if __name__ == '__main__':
    main()
