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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from alpha_speckles import schliesse_kleine_alpha_inseln, zaehle_alpha_sprenkel  # noqa: E402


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


def repariere_nur_alpha(img, max_hole=64, methode="median"):
    """Wie ``repariere``, aber nur Alpha geglaettet geschlossen (RGB bytegleich)."""
    if img is None or img.ndim != 3 or img.shape[2] != 4:
        return img, 0, 0
    alpha_neu, anzahl, px, _big, _mask = schliesse_kleine_alpha_inseln(
        img[:, :, 3], max_hole, methode)
    out = img.copy()
    out[:, :, 3] = alpha_neu
    return out, anzahl, px


def messe(img, max_hole=64):
    if img is None or img.ndim != 3 or img.shape[2] != 4:
        return {"small_holes": 0, "small_px": 0, "big_holes": 0, "big_max_px": 0}
    return zaehle_alpha_sprenkel(img[:, :, 3], max_hole)


def _count(args):
    from PIL import Image
    names = sorted(n for n in os.listdir(args.input) if n.lower().endswith('.png'))
    meldend = 0
    melde_px = 0
    gesamt_dateien = 0
    gesamt_px = 0
    zeilen = []
    for name in names:
        p = os.path.join(args.input, name)
        with Image.open(p) as im:
            alpha = np.array(im.convert('RGBA'))[:, :, 3]
        m = zaehle_alpha_sprenkel(alpha, args.max_hole)
        if m['small_holes']:
            gesamt_dateien += 1
            gesamt_px += m['small_px']
        if m['small_px'] >= args.min_file_px and m['small_holes']:
            meldend += 1
            melde_px += m['small_px']
            zeilen.append((name, m['small_holes'], m['small_px'], m['big_holes'], m['big_max_px']))
    print('Quelle: %s' % args.input)
    print('Bilder: %d' % len(names))
    print('Konnektivitaet: 8, Schwelle: < %d px, Meldegrenze: >= %d px/Datei'
          % (args.max_hole, args.min_file_px))
    print('Dateien mit Sprenkeln (alle): %d, Sprenkelpixel: %d' % (gesamt_dateien, gesamt_px))
    print('Dateien mit Sprenkeln (>= %d px): %d, Sprenkelpixel: %d'
          % (args.min_file_px, meldend, melde_px))
    if args.report:
        with open(args.report, 'w', newline='') as fh:
            writer = csv.writer(fh)
            writer.writerow(['file', 'small_holes', 'small_px', 'big_holes', 'big_max_px'])
            writer.writerows(zeilen)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--input', required=True, help='Quellordner mit RGBA-PNGs')
    ap.add_argument('--output', default=None, help='Zielordner (getrennt vom Produktionspack)')
    ap.add_argument('--max-hole', type=int, default=64,
                    help='maximale Flaeche in Pixeln, die noch geschlossen wird (Standard 64)')
    ap.add_argument('--report', default=None, help='CSV mit Datei/Loecher/Pixel')
    ap.add_argument('--in-place', action='store_true',
                    help='Quelle direkt ueberschreiben (nur nach Sicherung)')
    ap.add_argument('--alpha-only', action='store_true',
                    help='nur Alpha fuellen, RGB bleibt bytegleich')
    ap.add_argument('--method', choices=('median', 'mean'), default='median',
                    help='Nachbarschaftswert beim Glaetten (Standard: median, kantenerhaltend)')
    ap.add_argument('--count', action='store_true',
                    help='nur messen (8er-Nachbarschaft, < max-hole px)')
    ap.add_argument('--min-file-px', type=int, default=0,
                    help='beim Zaehlen erst Dateien ab dieser Sprenkelsumme melden')
    args = ap.parse_args()

    if args.count:
        _count(args)
        return
    if not args.output:
        raise SystemExit('--output fehlt')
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
        if args.alpha_only:
            neu, anzahl, px = repariere_nur_alpha(img, args.max_hole, args.method)
        else:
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
