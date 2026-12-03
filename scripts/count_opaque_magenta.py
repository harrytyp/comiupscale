#!/usr/bin/env python3
"""Zaehlt deckende Magenta-Pixel in HD-Objekt- und Ebenen-Texturen (Issue #22).

Kriterium wie scripts/mask_index.py: r > 200, b > 150, g < 60. Zusaetzlich muss
der Pixel deckend sein (Alpha > 128), denn nur deckendes Magenta wird als
Bildinhalt sichtbar; halbtransparente Kanten sind der Alpha-Schritt.

Aufruf:
    python3 scripts/count_opaque_magenta.py <ordner-oder-datei> [...]
    python3 scripts/count_opaque_magenta.py --top 20 hd/objects hd/objects_layers

Ausgabe: je Pfad Dateizahl, Summe deckender Magenta-Pixel, die groessten
Dateien. Exit 1, wenn eine der angegebenen Dateien/Ordner nicht existiert.
"""
import argparse
import glob
import os
import sys

import numpy as np
from PIL import Image

R_MIN, B_MIN, G_MAX = 200, 150, 60
ALPHA_OPAQUE = 128


def paths_for(arg):
    if os.path.isdir(arg):
        return sorted(glob.glob(os.path.join(arg, "*.png")))
    if os.path.isfile(arg):
        return [arg]
    matches = sorted(glob.glob(arg))
    return matches or None


def count(path):
    rgba = np.array(Image.open(path).convert("RGBA"))
    r = rgba[:, :, 0].astype(int)
    g = rgba[:, :, 1].astype(int)
    b = rgba[:, :, 2].astype(int)
    alpha = rgba[:, :, 3]
    magenta = (r > R_MIN) & (b > B_MIN) & (g < G_MAX)
    opaque = alpha > ALPHA_OPAQUE
    return int((magenta & opaque).sum()), int(magenta.sum())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--top", type=int, default=12)
    args = ap.parse_args()

    rc = 0
    for arg in args.paths:
        files = paths_for(arg)
        if files is None:
            print("FEHLT:", arg, file=sys.stderr)
            rc = 1
            continue
        total_opaque = total_magenta = 0
        rows = []
        for p in files:
            opaque, magenta = count(p)
            total_opaque += opaque
            total_magenta += magenta
            if opaque:
                rows.append((opaque, magenta, os.path.basename(p)))
        rows.sort(reverse=True)
        print("%s: %d Dateien, deckendes Magenta %d, Magenta inkl. Teilalpha %d"
              % (arg, len(files), total_opaque, total_magenta))
        for opaque, magenta, name in rows[:args.top]:
            print("  %8d deckend %8d gesamt  %s" % (opaque, magenta, name))
    return rc


if __name__ == "__main__":
    sys.exit(main())
