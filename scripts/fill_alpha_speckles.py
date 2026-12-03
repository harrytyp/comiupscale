#!/usr/bin/env python3
"""Issue #34: kleine Alpha-0-Innenloecher in HD-Texturen schliessen.

Die ausgelieferten Objekttexturen tragen im deckenden Bereich viele winzige
Alpha-0-Sprenkel. Sie stammen aus der Maskenrekonstruktion der Quelle (der
Masken-Index kommt als gestreutes Palettenpixel im Motiv vor) und werden beim
4x-Upscale mitvergroessert. Dieses Werkzeug schliesst ausschliesslich
abgeschlossene Loecher unter ``--max-hole`` Pixeln; grosse gewollte
Innenflaechen (Bilderrahmen, Fenster, Kranz) bleiben unangetastet, weil sie
ueber der Schwelle liegen.

Gefuellt wird nicht mit einer festen Farbe: jeder Lochpixel uebernimmt Alpha
und RGB des naechsten bereits deckenden Nachbarn (Voronoi/Distanztransformation).
So bleibt eine weiche Kante weich, und unter Alpha 0 liegende schwarze RGB-Werte
werden nicht als schwarze Punkte sichtbar.

Aufruf (cv2/numpy/Pillow, z. B. .venv-upscale):
    python scripts/fill_alpha_speckles.py --input <hd>/objects \
        --output <hd>/objects_candidate34 --max-hole 64 --report report.csv

Das Produktionspack nie direkt als ``--output`` verwenden; der Aufruf bricht
sonst ab, ausser ``--in-place`` ist ausdruecklich gesetzt.
"""
import argparse
import csv
import os
import shutil
import sys

import cv2
import numpy as np


def kleine_innenloecher(alpha, max_hole):
    """Labelt Alpha-0-Bereiche (8er-Nachbarschaft) und liefert die kleinen,
    die den Bildrand nicht beruehren."""
    h, w = alpha.shape
    zero = (alpha == 0).astype(np.uint8)
    if not zero.any():
        return zero, []
    n, labels, stats, _ = cv2.connectedComponentsWithStats(zero, connectivity=8)
    treffer = []
    for i in range(1, n):
        x, y, bw, bh, area = (int(stats[i, cv2.CC_STAT_LEFT]),
                              int(stats[i, cv2.CC_STAT_TOP]),
                              int(stats[i, cv2.CC_STAT_WIDTH]),
                              int(stats[i, cv2.CC_STAT_HEIGHT]),
                              int(stats[i, cv2.CC_STAT_AREA]))
        if area >= max_hole:
            continue
        if x == 0 or y == 0 or x + bw == w or y + bh == h:
            continue
        treffer.append(i)
    return labels, treffer


def naechster_bekannter(known):
    """Fuer jeden Pixel Index (y,x) des naechsten deckenden Pixels (Alpha > 0)."""
    src = np.where(known, 0, 255).astype(np.uint8)
    _, labels = cv2.distanceTransformWithLabels(
        src, cv2.DIST_L2, 3, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(known)
    zero_labels = labels[ys, xs]
    lut_y = np.zeros(int(labels.max()) + 1, dtype=np.int32)
    lut_x = np.zeros(int(labels.max()) + 1, dtype=np.int32)
    lut_y[zero_labels] = ys
    lut_x[zero_labels] = xs
    return lut_y[labels], lut_x[labels]


def repariere(img, max_hole):
    """Fuellt kleine Innenloecher. Rueckgabe: (Bild, Anzahl Loecher, Pixel)."""
    if img is None or img.ndim != 3 or img.shape[2] != 4:
        return img, 0, 0
    alpha = img[:, :, 3]
    labels, treffer = kleine_innenloecher(alpha, max_hole)
    if not treffer:
        return img, 0, 0
    known = alpha > 0
    ny, nx = naechster_bekannter(known)
    kreis = np.isin(labels, treffer)
    out = img.copy()
    out[kreis, 0] = img[ny[kreis], nx[kreis], 0]
    out[kreis, 1] = img[ny[kreis], nx[kreis], 1]
    out[kreis, 2] = img[ny[kreis], nx[kreis], 2]
    out[kreis, 3] = img[ny[kreis], nx[kreis], 3]
    return out, len(treffer), int(kreis.sum())


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--input', required=True, help='Quellordner mit RGBA-PNGs')
    ap.add_argument('--output', required=True, help='Zielordner (getrennt vom Produktionspack)')
    ap.add_argument('--max-hole', type=int, default=64,
                    help='maximale Flaeche in Pixeln, die noch geschlossen wird (Standard 64)')
    ap.add_argument('--report', default=None, help='CSV mit Datei/Loecher/Pixel')
    ap.add_argument('--in-place', action='store_true',
                    help='Quelle direkt ueberschreiben (nur nach Sicherung)')
    args = ap.parse_args()

    if os.path.abspath(args.input) == os.path.abspath(args.output) and not args.in_place:
        raise SystemExit('--input und --output sind gleich; ohne --in-place wird nicht ueberschrieben')
    if not args.in_place:
        os.makedirs(args.output, exist_ok=True)

    names = sorted(n for n in os.listdir(args.input) if n.lower().endswith('.png'))
    zeilen = []
    dateien = 0
    loecher = 0
    pixel = 0
    for name in names:
        src = os.path.join(args.input, name)
        dst = os.path.join(args.output, name)
        img = cv2.imread(src, cv2.IMREAD_UNCHANGED)
        neu, anzahl, px = repariere(img, args.max_hole)
        if anzahl:
            dateien += 1
            loecher += anzahl
            pixel += px
            zeilen.append((name, anzahl, px))
        if args.in_place:
            if anzahl:
                cv2.imwrite(src, neu)
        else:
            if anzahl:
                cv2.imwrite(dst, neu)
            else:
                try:
                    os.link(src, dst)
                except OSError:
                    shutil.copy2(src, dst)
        if anzahl:
            print('  %-52s %5d Loecher %6d px' % (name, anzahl, px))
    print('-' * 78)
    print('Dateien: %d | mit Sprenkeln: %d | Loecher geschlossen: %d | Pixel: %d | Schwelle: < %d'
          % (len(names), dateien, loecher, pixel, args.max_hole))
    if args.report:
        with open(args.report, 'w', newline='') as fh:
            writer = csv.writer(fh)
            writer.writerow(['file', 'small_holes', 'small_px'])
            writer.writerows(zeilen)


if __name__ == '__main__':
    main()
