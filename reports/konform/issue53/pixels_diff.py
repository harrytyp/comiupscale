#!/usr/bin/env python3
"""Issue #53q: zwei PPM-Bilder nachrechenbar vergleichen.

Aufruf: pixels_diff.py <referenz.ppm> <vergleich.ppm>

Gibt `mean_abs` (Mittel der absoluten RGB-Differenz) und `pixels_gt40`
(Anteil Bildpunkte, deren groesste Kanaldifferenz > 40 ist) aus. Haben die
Bilder unterschiedliche Groessen (HD-Dump 1280x960 gegen 8-Bit-Dump 640x480),
wird das zweite Bild auf die Groesse des ersten skaliert (PIL BICUBIC), wie im
53m-Pixelbeleg.
"""
import sys

from PIL import Image
import numpy as np


def load(path, size=None):
    image = Image.open(path).convert("RGB")
    if size is not None and image.size != size:
        image = image.resize(size, Image.BICUBIC)
    return np.asarray(image).astype(int)


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Aufruf: pixels_diff.py <referenz.ppm> <vergleich.ppm>")
    ref = load(sys.argv[1])
    ref_size = (ref.shape[1], ref.shape[0])
    cmp_ = load(sys.argv[2], size=ref_size)
    delta = np.abs(ref - cmp_)
    mean_abs = delta.mean()
    pixels_gt40 = 100.0 * (delta.max(axis=2) > 40).mean()
    print("ref=%s size=%dx%d mean_abs=%.2f pixels_gt40=%.1f%%" %
          (sys.argv[1], ref_size[0], ref_size[1], mean_abs, pixels_gt40))


if __name__ == "__main__":
    main()
