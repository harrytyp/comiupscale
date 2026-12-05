#!/usr/bin/env python3
"""Issue 51j: Kandidat 51i (Cel 67/57) im Engine-Bild gegen Produktion.

Misst je Frame F:
  - Fenster (608,455)-(736,591) in den h-Dumps aus issue51j (Kandidat) und
    issue51f (Produktion): Mittel-Luma vorher/nachher und Differenz.
  - Cel-Inhalt: Produktions- bzw. Kandidatenasset an der DRAW-Position hd=(x,y)
    auf eine 2560x1920-Leinwand komponiert, Luma auf den deckenden Pixeln
    (Alpha==255). Kontrolle: Vorher muss 138,457 (67) / 136,467 (57) aus 51i
    reproduzieren.
  - Alpha-Kanal Produktion vs. Kandidat: bitgleich? (nur Kontrolle)

Keine Engine, keine Aenderung an hd/. Aufruf:
  python3 reports/konform/issue51j/engine_ab.py
"""
import csv
import os
import re

import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
LANE = os.path.abspath(os.path.join(BASE, "..", "..", ".."))
BEFORE = os.path.join(LANE, "reports", "konform", "issue51f", "dumps")
AFTER = os.path.join(LANE, "reports", "konform", "issue51j", "dumps")
LOG = os.path.join(BASE, "run", "hd_state.log")
PROD = os.path.join(LANE, "hd", "costumes")
KAND = os.path.join(LANE, "reports", "konform", "issue51i", "kandidat")
FRAME = "LFLF_0013_AKOS_0063_aframe_%d.png"
OUTCSV = os.path.join(BASE, "engine_ab.csv")

RX0, RY0, RX1, RY1 = 608, 455, 736, 591
HD_W, HD_H = 2560, 1920
CASES = {5: 67, 53: 67, 101: 67, 9: 57, 57: 57, 105: 57}
EXPECTED_BEFORE = {67: 138.457, 57: 136.467}


def luma(rgb):
    rgb = rgb.astype(np.float64)
    return 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]


def draw_positions():
    """F -> (cel, x, y) aus den DRAW-Zeilen actor=17."""
    rx = re.compile(r"F=(\d+) DRAW kostuem actor=17 .*?cel=(\d+) .*?hd=\((-?\d+),(-?\d+)\)")
    out = {}
    with open(LOG, errors="replace") as f:
        for line in f:
            m = rx.search(line)
            if m:
                F, cel, x, y = (int(m.group(i)) for i in range(1, 5))
                out[F] = (cel, x, y)
    return out


def asset_luma_on_opaque(path, x, y):
    """Asset an (x,y) auf 2560x1920 komponieren und Luma auf Alpha==255 messen."""
    im = np.asarray(Image.open(path).convert("RGBA"), dtype=np.float64)
    h, w = im.shape[:2]
    if x < 0 or y < 0 or x + w > HD_W or y + h > HD_H:
        raise SystemExit("Asset passt nicht an DRAW-Position: %s hd=(%d,%d) %dx%d"
                         % (path, x, y, w, h))
    canvas = np.zeros((HD_H, HD_W, 4), dtype=np.float64)
    a = im[..., 3:4] / 255.0
    dst = canvas[y:y + h, x:x + w]
    dst[..., :3] = im[..., :3] * a
    dst[..., 3:4] = im[..., 3:4]
    opaque = canvas[..., 3] == 255
    return float(luma(canvas[..., :3])[opaque].mean()), int(opaque.sum())


def main():
    draw = draw_positions()
    rows = []
    for F in sorted(CASES):
        cel = CASES[F]
        pb = os.path.join(BEFORE, "h%05d.ppm" % F)
        pa = os.path.join(AFTER, "h%05d.ppm" % F)
        ib = Image.open(pb).convert("RGB")
        ia = Image.open(pa).convert("RGB")
        if ib.size != ia.size:
            raise SystemExit("Dump-Groesse verschieden F=%d: %s vs %s" % (F, ib.size, ia.size))
        if ib.size != (1280, 960):
            raise SystemExit("Unerwartete Dump-Groesse F=%d: %s" % (F, ib.size))
        if F not in draw or draw[F][0] != cel:
            raise SystemExit("DRAW fuer F=%d Cel=%d fehlt/falsch: %r" % (F, cel, draw.get(F)))
        _, x, y = draw[F]

        win_b = luma(np.asarray(ib))[RY0:RY1, RX0:RX1].mean()
        win_a = luma(np.asarray(ia))[RY0:RY1, RX0:RX1].mean()

        prod_path = os.path.join(PROD, FRAME % cel)
        kand_path = os.path.join(KAND, FRAME % cel)
        cel_b, n_b = asset_luma_on_opaque(prod_path, x, y)
        cel_a, n_a = asset_luma_on_opaque(kand_path, x, y)
        if n_b != n_a:
            raise SystemExit("Deckflaeche verschieden F=%d: %d vs %d" % (F, n_b, n_a))

        prod = np.asarray(Image.open(prod_path).convert("RGBA"))
        kand = np.asarray(Image.open(kand_path).convert("RGBA"))
        if prod.shape != kand.shape:
            raise SystemExit("Asset-Groesse verschieden Cel=%d" % cel)
        alpha_equal = bool(np.array_equal(prod[..., 3], kand[..., 3]))

        rows.append({
            "frame": F, "cel": cel, "hd_x": x, "hd_y": y,
            "window_before": float(win_b), "window_after": float(win_a),
            "window_delta": float(win_a - win_b),
            "cel_before": cel_b, "cel_after": cel_a,
            "cel_delta": float(cel_a - cel_b),
            "opaque_pixels": n_b,
            "cel_before_expected_51i": EXPECTED_BEFORE[cel],
            "cel_before_minus_expected": float(cel_b - EXPECTED_BEFORE[cel]),
            "alpha_bitgleich": alpha_equal,
        })

    with open(OUTCSV, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        for r in rows:
            w.writerow({k: (round(v, 6) if isinstance(v, float) else v) for k, v in r.items()})

    print("F  Cel  Fenster vorher  nachher   delta  |  Cel vorher  nachher   delta  | Alpha  Kontrolle")
    for r in rows:
        print("%3d %4d  %13.4f %8.4f %+8.4f  | %9.4f %8.4f %+8.4f  | %-5s  %+.4f"
              % (r["frame"], r["cel"], r["window_before"], r["window_after"],
                 r["window_delta"], r["cel_before"], r["cel_after"], r["cel_delta"],
                 str(r["alpha_bitgleich"]), r["cel_before_minus_expected"]))
    print("CSV:", OUTCSV)


if __name__ == "__main__":
    main()
