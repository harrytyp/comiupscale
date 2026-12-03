#!/usr/bin/env python3
"""Vergleicht Produktionspack und Kandidatenpack fuer Issue #34.

Prueft ueber alle 982 Objekttexturen:
- kleine Alpha-0-Innenloecher (<64 px, 8er-Nachbarschaft, nicht am Rand)
- grosse Innenloecher (>=64 px) muessen unveraendert bleiben
- jede Pixel-Aenderung muss in einem kleinen Loch des Vorherbildes liegen
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

BEFORE = '/opt/data/local/comi-hd-repo/hd/objects'
AFTER = '/opt/data/local/comi-hd-repo/hd/objects_candidate34'
S8 = np.ones((3, 3), dtype=np.uint8)


def components(alpha):
    lab, n = ndimage.label(alpha == 0, structure=S8)
    sizes = np.bincount(lab.ravel(), minlength=n + 1)
    border = set(np.unique(lab[0, :])) | set(np.unique(lab[-1, :]))
    border |= set(np.unique(lab[:, 0])) | set(np.unique(lab[:, -1]))
    small = [i for i in range(1, n + 1) if i not in border and sizes[i] < 64]
    large = [i for i in range(1, n + 1) if i not in border and sizes[i] >= 64]
    return (lab, small, int(sizes[small].sum()) if small else 0,
            large, int(sizes[large].sum()) if large else 0,
            int(sizes[large].max()) if large else 0)


def main():
    names = sorted(n for n in os.listdir(BEFORE) if n.endswith('.png'))
    totals = dict(small_files_b=0, small_n_b=0, small_px_b=0,
                  small_files_a=0, small_n_a=0, small_px_a=0,
                  large_n_b=0, large_px_b=0, large_n_a=0, large_px_a=0,
                  diff_outside=0, changed_files=0)
    for name in names:
        b = np.array(Image.open(os.path.join(BEFORE, name)).convert('RGBA'))
        a = np.array(Image.open(os.path.join(AFTER, name)).convert('RGBA'))
        if b.shape != a.shape:
            print('FORMAT', name, b.shape, a.shape)
            return 1
        lb, sb, spb, grb, gpb, mxb = components(b[:, :, 3])
        la, sa, spa, gra, gpa, mxa = components(a[:, :, 3])
        if sb:
            totals['small_files_b'] += 1
        totals['small_n_b'] += len(sb)
        totals['small_px_b'] += spb
        if sa:
            totals['small_files_a'] += 1
        totals['small_n_a'] += len(sa)
        totals['small_px_a'] += spa
        totals['large_n_b'] += len(grb)
        totals['large_px_b'] += gpb
        totals['large_n_a'] += len(gra)
        totals['large_px_a'] += gpa
        diff = np.any(a != b, axis=2)
        if diff.any():
            totals['changed_files'] += 1
            allowed = np.isin(lb, sb)
            outside = int((diff & ~allowed).sum())
            totals['diff_outside'] += outside
            if outside:
                print('AENDERUNG AUSSERHALB KLEINER LOECHER:', name, outside)
    print('Dateien:', len(names))
    print('VORHER  kleine Loecher: %d Dateien, %d Loecher, %d Pixel'
          % (totals['small_files_b'], totals['small_n_b'], totals['small_px_b']))
    print('NACHHER kleine Loecher: %d Dateien, %d Loecher, %d Pixel'
          % (totals['small_files_a'], totals['small_n_a'], totals['small_px_a']))
    print('VORHER  grosse Innenloecher: %d, %d Pixel' % (totals['large_n_b'], totals['large_px_b']))
    print('NACHHER grosse Innenloecher: %d, %d Pixel' % (totals['large_n_a'], totals['large_px_a']))
    print('geaenderte Dateien:', totals['changed_files'])
    print('Aenderungen ausserhalb kleiner Loecher:', totals['diff_outside'])
    return 0 if totals['diff_outside'] == 0 and totals['large_n_b'] == totals['large_n_a'] else 1


if __name__ == '__main__':
    sys.exit(main())
