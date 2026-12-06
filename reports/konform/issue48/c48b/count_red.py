#!/usr/bin/env python3
"""Zaehlt Pixel mit der roten Cursor-Grundfarbe (255,18,0) in HD-Komposit-Dumps."""
import glob
import os
import sys
import numpy as np


def read_ppm(path):
    with open(path, 'rb') as f:
        data = f.read()
    parts = data.split(maxsplit=4)
    if parts[0] != b'P6':
        raise SystemExit('kein P6: %s' % path)
    w, h = int(parts[1]), int(parts[2])
    maxv = int(parts[3])
    pix = np.frombuffer(parts[4], dtype=np.uint8)
    if maxv != 255:
        raise SystemExit('maxval %d in %s' % (maxv, path))
    return pix.reshape(h, w, 3)


def main():
    d = sys.argv[1]
    paths = sorted(glob.glob(os.path.join(d, '**', 'h*.ppm'), recursive=True))
    best_exact = (-1, None)
    best_red = (-1, None)
    nonzero = 0
    for p in paths:
        a = read_ppm(p)
        exact = int(np.all(a == np.array([255, 18, 0], dtype=np.uint8), axis=2).sum())
        r = a[:, :, 0].astype(np.int16)
        g = a[:, :, 1].astype(np.int16)
        red = int(((r > 150) & (r * 2 > g * 3)).sum())
        if exact:
            nonzero += 1
            print('%s exact=%d red=%d' % (os.path.basename(p), exact, red))
        if exact > best_exact[0]:
            best_exact = (exact, p)
        if red > best_red[0]:
            best_red = (red, p)
    print('dateien=%d mit_exact=%d max_exact=%d (%s) max_red=%d (%s)' % (
        len(paths), nonzero, best_exact[0],
        os.path.basename(best_exact[1]) if best_exact[1] else '-',
        best_red[0], os.path.basename(best_red[1]) if best_red[1] else '-'))


if __name__ == '__main__':
    main()
