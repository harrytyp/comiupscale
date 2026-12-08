#!/usr/bin/env python3
"""Weisse Farbe in durchsichtigen Pixeln finden und auffuellen.

Eine Textur mit Alpha 0 traegt trotzdem eine Farbe. Steht dort Weiss, zieht der
Upscaler dieses Weiss in die Kante und das Motiv bekommt einen hellen Saum. Der
Fehler ist im Pack bei Kostuemen aufgetreten (Nebel in Raum 13, Issue #51).

    python3 scripts/fix_white_alpha.py <verzeichnis> [...] --melden
    python3 scripts/fix_white_alpha.py <verzeichnis> [...] --reparieren

Ohne Schalter wird nur gezaehlt. --reparieren fuellt die Farbe jedes
durchsichtigen Pixels aus dem naechsten deckenden Nachbarn; Alpha bleibt
unangetastet, Dateien ohne Befund werden nicht angefasst.
"""
import argparse
import os
import sys

import cv2
import numpy as np
from PIL import Image

WEISS_MIN = 250      # alle drei Kanaele darueber gelten als Weiss
ALPHA_LEER = 16      # darunter gilt ein Pixel als durchsichtig


def zaehle(pfad):
    a = np.array(Image.open(pfad).convert("RGBA"))
    al = a[..., 3]
    m = al < ALPHA_LEER
    if not m.any():
        return 0, 0
    px = a[m][:, :3]
    return int(m.sum()), int((px.min(1) >= WEISS_MIN).sum())


def repariere(pfad):
    a = np.array(Image.open(pfad).convert("RGBA"))
    al = a[..., 3]
    leer = al < ALPHA_LEER
    if not leer.any() or not (~leer).any():
        return False
    rgb = a[..., :3].copy()
    _, idx = cv2.distanceTransformWithLabels(leer.astype(np.uint8), cv2.DIST_L2, 3,
                                             labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(~leer)
    lut = np.zeros(idx.max() + 1, dtype=np.int32)
    lut[idx[ys, xs]] = np.arange(len(ys))
    ziel = lut[idx]
    rgb[leer] = rgb[ys[ziel[leer]], xs[ziel[leer]]]
    Image.fromarray(np.dstack([rgb, al]), "RGBA").save(pfad)
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ordner", nargs="+")
    ap.add_argument("--reparieren", action="store_true")
    ap.add_argument("--schwelle", type=float, default=0.5,
                    help="Anteil weisser unter den durchsichtigen Pixeln, ab dem gezaehlt wird (Prozent)")
    args = ap.parse_args()

    gesamt_dateien = 0
    betroffen = 0
    repariert = 0
    for ordner in args.ordner:
        for n in sorted(os.listdir(ordner)):
            if not n.lower().endswith(".png"):
                continue
            p = os.path.join(ordner, n)
            gesamt_dateien += 1
            leer, weiss = zaehle(p)
            if leer == 0:
                continue
            anteil = 100.0 * weiss / leer
            if anteil < args.schwelle:
                continue
            betroffen += 1
            if args.reparieren:
                if repariere(p):
                    repariert += 1
                    print("gefuellt  %-60s %6.1f %% weiss" % (n, anteil))
            else:
                print("Befund    %-60s %6.1f %% weiss (%d von %d)" % (n, anteil, weiss, leer))
    print("\nDateien %d, mit weissem Rand %d, repariert %d" % (gesamt_dateien, betroffen, repariert))
    return 0


if __name__ == "__main__":
    sys.exit(main())
