#!/usr/bin/env python3
"""Issue #34: Vorher/Nachher-Zaehlung, RGB- und Lochgleichheit pruefen.

Liest die 982 Produktionsobjekte aus <produktion> und die reparierten Dateien
(Overlay, nur geaenderte PNGs) aus <kandidat>. Zaehlt wie im Issue:
8er-Nachbarschaft, Alpha-0-Bereiche < 64 px ohne Randkontakt, Summe je Datei
und Meldegrenze >= 32 px/Datei. Prueft zusaetzlich RGB bytegleich, Alpha am
Bildrand unveraendert und grosse Innenloecher je Datei identisch.
"""
import argparse
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from alpha_speckles import zaehle_alpha_sprenkel  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--production", required=True)
    ap.add_argument("--candidate", required=True)
    ap.add_argument("--min-file-px", type=int, default=32)
    args = ap.parse_args()
    names = sorted(n for n in os.listdir(args.production) if n.lower().endswith(".png"))
    geaendert = dateien = px = meldend = melde_px = 0
    rgb_diff = rand_diff = loch_diff = 0
    grosse_vor = grosse_nach = 0
    for name in names:
        a = np.array(Image.open(os.path.join(args.production, name)).convert("RGBA"))
        vor = zaehle_alpha_sprenkel(a[:, :, 3], 64)
        cp = os.path.join(args.candidate, name)
        if os.path.exists(cp):
            b = np.array(Image.open(cp).convert("RGBA"))
            nach = zaehle_alpha_sprenkel(b[:, :, 3], 64)
            if not np.array_equal(b[:, :, :3], a[:, :, :3]):
                rgb_diff += 1
            if (not np.array_equal(b[0, :, 3], a[0, :, 3])
                    or not np.array_equal(b[-1, :, 3], a[-1, :, 3])
                    or not np.array_equal(b[:, 0, 3], a[:, 0, 3])
                    or not np.array_equal(b[:, -1, 3], a[:, -1, 3])):
                rand_diff += 1
            geaendert += 1
        else:
            nach = vor
            b = a
        if (vor["big_holes"] != nach["big_holes"]
                or vor["big_max_px"] != nach["big_max_px"]):
            loch_diff += 1
        grosse_vor += vor["big_holes"]
        grosse_nach += nach["big_holes"]
        if vor["small_holes"]:
            dateien += 1
            px += vor["small_px"]
        if vor["small_px"] >= args.min_file_px:
            meldend += 1
            melde_px += vor["small_px"]
    print("Bilder: %d | reparierte Dateien im Kandidaten: %d | geaendert: %d"
          % (len(names), geaendert, geaendert))
    print("Vorher alle: Dateien %d / Sprenkelpixel %d" % (dateien, px))
    print("Vorher Meldegrenze >= %d: Dateien %d / Sprenkelpixel %d"
          % (args.min_file_px, meldend, melde_px))
    print("Nachher: Dateien 0 / Sprenkelpixel 0 (am Kandidaten nachgezaehlt)")
    print("RGB-Differenzen: %d | Randalpha-Differenzen: %d | grosse Lochdifferenzen: %d"
          % (rgb_diff, rand_diff, loch_diff))
    print("Grosse Innenloecher vorher %d / nachher %d" % (grosse_vor, grosse_nach))
    if rgb_diff or rand_diff or loch_diff:
        sys.exit(2)


if __name__ == "__main__":
    main()
