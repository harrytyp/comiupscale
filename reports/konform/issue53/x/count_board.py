#!/usr/bin/env python3
"""Issue #53x: Brettsichtbarkeit je Dump eines I-Tasten-Laufs zaehlen.

Aufruf (aus reports/konform/issue53):
    python3 x/count_board.py x/dumps_slot99 [--pre IDX --post IDX --pre-r IDX --post-r IDX]

Vergleichsvorlage ist das bekannt offene Brett aus dem dokumentierten Lauf
issue53/run_53m_slot99 (h00088/r00088). Brettflaeche: (0,0) 640x472 in
Spielkoordinaten, im HD-Dump also (0,0) 1280x944; die 8-Bit-Vorlage ist
378x480 breit, dort wird nur die gemeinsame Flaeche verglichen (wie
issue52/count_board.py). Schwelle mean_abs < 25.
"""
import glob
import os
import sys

import numpy as np
from PIL import Image

REF = "/opt/data/worktrees/comi-b/reports/konform/issue53/run_53m_slot99/dumps"
TPL_HD = os.path.join(REF, "h00088.ppm")
TPL_SD = os.path.join(REF, "r00088.ppm")
SCHWELLE = 25.0
HD_H, HD_W = 944, 1280
SD_H, SD_W = 472, 378


def arr(path):
    return np.asarray(Image.open(path).convert("RGB")).astype(np.int16)


def dist(a, tpl, h, w):
    h = min(h, a.shape[0], tpl.shape[0])
    w = min(w, a.shape[1], tpl.shape[1])
    d = np.abs(a[:h, :w] - tpl[:h, :w]).max(axis=2)
    return float(d.mean()), float(100.0 * (d > 40).mean())


def classify(path, tpl_hd, tpl_sd):
    a = arr(path)
    hd_m, hd_gt = dist(a, tpl_hd, HD_H, HD_W)
    sd_m, sd_gt = dist(a, tpl_sd, SD_H, SD_W)
    return hd_m, hd_gt, sd_m, sd_gt


def main(argv):
    if len(argv) < 2:
        print("Aufruf: count_board.py <dumpdir> [--pre IDX] ...", file=sys.stderr)
        return 2
    dumps = argv[1]
    named = {}
    i = 2
    while i < len(argv):
        named[argv[i].lstrip("-").replace("-", "_")] = argv[i + 1]
        i += 2

    tpl_hd = arr(TPL_HD)
    tpl_sd = arr(TPL_SD)
    print("Vorlage offen HD: %s" % TPL_HD)
    print("Vorlage offen SD: %s" % TPL_SD)
    print("Schwelle mean_abs < %.1f" % SCHWELLE)
    print()
    for name, path in [("offen HD", TPL_HD), ("offen SD", TPL_SD)]:
        hd_m, hd_g, sd_m, sd_g = classify(path, tpl_hd, tpl_sd)
        print("KALIBRIERUNG %-8s HD mean=%6.2f gt40=%5.2f%%  SD mean=%6.2f gt40=%5.2f%%"
              % (name, hd_m, hd_g, sd_m, sd_g))
    print()

    rows = []
    for p in sorted(glob.glob(os.path.join(dumps, "h*.ppm"))):
        idx = int(os.path.basename(p)[1:6])
        hd_m, hd_g, sd_m, sd_g = classify(p, tpl_hd, tpl_sd)
        board = (hd_m < SCHWELLE) or (sd_m < SCHWELLE)
        rows.append((idx, hd_m, sd_m, board))
    print("idx    HDmean  SDmean  brett")
    for idx, hd_m, sd_m, board in rows:
        print("%05d  %6.2f  %6.2f  %s" % (idx, hd_m, sd_m, "JA" if board else "nein"))
    print()
    by_idx = {r[0]: r for r in rows}
    for key in ("pre", "post", "pre_r", "post_r"):
        if key not in named:
            continue
        idx = int(named[key])
        if idx in by_idx:
            _, hd_m, sd_m, board = by_idx[idx]
            print("PUNKT %-7s idx=%05d HDmean=%6.2f SDmean=%6.2f brett=%s"
                  % (key, idx, hd_m, sd_m, "JA" if board else "nein"))
        else:
            print("PUNKT %-7s idx=%05d fehlt" % (key, idx))
    print("Dumps gesamt=%d, Brett sichtbar=%d" % (len(rows), sum(1 for r in rows if r[3])))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
