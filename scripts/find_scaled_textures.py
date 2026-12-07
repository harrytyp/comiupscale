#!/usr/bin/env python3
"""Findet Texturen, die keine Zeichnung enthalten, sondern nur ihre 1x-Quelle vervierfachen.

Eine 4x-Nearest-Vergroesserung reproduziert die Quelle exakt: das HD-Bild auf 1x ausgeduennt
(jedes 4. Pixel) ist wieder die Quelle. Alles andere (bilinear, RealESRGAN) weicht ab.

    python3 scripts/find_scaled_textures.py --hd hd/objects --onex <1x-Ordner> [--schwelle 0.99]

Ausgabe je Datei: Anteil Pixel, die der Vervierfachung entsprechen, sortiert absteigend.
Rueckgabewert 1, wenn mindestens eine Datei die Schwelle erreicht.
"""
import argparse
import os
import sys

import numpy as np
from PIL import Image


def anteil(hd_path, onex_path):
    one = np.array(Image.open(onex_path).convert("RGBA"))
    hd = np.array(Image.open(hd_path).convert("RGBA"))
    if hd.shape[0] != one.shape[0] * 4 or hd.shape[1] != one.shape[1] * 4:
        return None
    up = np.repeat(np.repeat(one, 4, axis=0), 4, axis=1)
    gleich = (np.abs(up[..., :3].astype(int) - hd[..., :3].astype(int)).max(2) <= 4)
    return float(gleich.mean())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hd", required=True, help="Ordner mit den 4x-Bildern")
    ap.add_argument("--onex", required=True, help="Ordner mit den 1x-Quellen, gleiche Namen")
    ap.add_argument("--schwelle", type=float, default=0.99)
    args = ap.parse_args()

    treffer = []
    geprueft = 0
    for name in sorted(os.listdir(args.onex)):
        if not name.endswith(".png"):
            continue
        hd_path = os.path.join(args.hd, name)
        if not os.path.exists(hd_path):
            continue
        wert = anteil(hd_path, os.path.join(args.onex, name))
        if wert is None:
            continue
        geprueft += 1
        if wert >= args.schwelle:
            treffer.append((wert, name))

    treffer.sort(reverse=True)
    print("geprueft: %d, nur vergroessert: %d (Schwelle %.2f)"
          % (geprueft, len(treffer), args.schwelle))
    for wert, name in treffer[:50]:
        print("  %.4f %s" % (wert, name))
    if len(treffer) > 50:
        print("  ... und %d weitere" % (len(treffer) - 50))
    return 1 if treffer else 0


if __name__ == "__main__":
    sys.exit(main())
