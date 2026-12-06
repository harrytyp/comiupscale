#!/usr/bin/env python3
"""Issue #53ac: Brett- und Itemflaeche im Raum 22 vergleichen.

HD-Dump (1280x960) deckt die vollen 640 logischen Spalten bei 2x ab, die
8-Bit-Referenz nur den sichtbaren linken Fensterteil (hier 378 Spalten).
Deshalb wird der HD-Dump auf die linken 378*2 Spalten beschnitten und die
8-Bit-Referenz darauf skaliert (BICUBIC), sonst vergleicht man zwei
verschiedene Bildbreiten (das war der Fehler im ersten Vollbildversuch).

Aufruf: analyse_ac.py <run-verzeichnis>
"""
import itertools
import sys

import numpy as np
from PIL import Image

RUN = sys.argv[1] if len(sys.argv) > 1 else "."
HD_BOARD_BOXES = [(200, 360, 360, 472), (380, 360, 540, 472),
                  (560, 360, 720, 472), (740, 360, 900, 472)]
HD_EMPTY_BOX = (920, 360, 1080, 472)
# 8-Bit-Kaesten aus BEFUND_53u; die 4. liegt am Rand der 378 breiten Referenz.
R_BOARD_BOXES = [(100, 180, 180, 236), (190, 180, 270, 236),
                 (280, 180, 360, 236), (370, 180, 450, 236)]


def arr(path, box=None, size=None):
    im = Image.open(path).convert("RGB")
    if box is not None:
        im = im.crop(box)
    if size is not None and im.size != size:
        im = im.resize(size, Image.BICUBIC)
    return np.asarray(im).astype(int)


def board_diff(idx, label):
    h = Image.open("%s/dumps/h%s.ppm" % (RUN, idx)).convert("RGB")
    r = Image.open("%s/dumps/r%s.ppm" % (RUN, idx)).convert("RGB")
    # hd_x = 2 * r_x; Referenz deckt r.size[0] logische Spalten ab.
    crop = h.crop((0, 0, r.size[0] * 2, h.size[1]))
    a = np.asarray(crop).astype(int)
    b = arr("%s/dumps/r%s.ppm" % (RUN, idx), size=crop.size)
    d = np.abs(a - b)
    print("Brett %s idx=%s ref=%dx%d hd_crop=%dx%d mean_abs=%.2f pixels_gt40=%.1f%%"
          % (label, idx, r.size[0], r.size[1], crop.size[0], crop.size[1],
             d.mean(), 100.0 * (d.max(axis=2) > 40).mean()))


def item_boxes(idx, label):
    hs = [arr("%s/dumps/h%s.ppm" % (RUN, idx), b) for b in HD_BOARD_BOXES]
    hempty = arr("%s/dumps/h%s.ppm" % (RUN, idx), HD_EMPTY_BOX)
    rs = [arr("%s/dumps/r%s.ppm" % (RUN, idx), b, (160, 112))
          for b in R_BOARD_BOXES]
    pair = [np.abs(hs[a] - hs[b]).mean()
            for a, b in itertools.combinations(range(4), 2)]
    print("Items %s idx=%s HD-paarweise min/avg/max=%.1f/%.1f/%.1f"
          % (label, idx, min(pair), sum(pair) / len(pair), max(pair)))
    print("Items %s HD gegen Leerslot: %s"
          % (label, ["%.1f" % np.abs(h - hempty).mean() for h in hs]))
    print("Items %s HD gegen 8 Bit: %s"
          % (label, ["%.1f" % np.abs(h - r).mean() for h, r in zip(hs, rs)]))


for idx, label in [("00018", "zu_vor-oeffnen"),
                   ("00029", "offen_key-i"),
                   ("00046", "offen_rclick")]:
    board_diff(idx, label)
for idx, label in [("00029", "key-i"), ("00046", "rclick")]:
    item_boxes(idx, label)
