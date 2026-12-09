#!/usr/bin/env python3
import os
import sys
import numpy as np
from PIL import Image

try:
    import cv2
except ImportError:
    cv2 = None

HERE = os.path.dirname(os.path.abspath(__file__))
HD = os.path.join(HERE, "zunge_hd.png")
B8 = os.path.join(HERE, "zunge_8bit.png")
REGIONS = [
    ("alligator/guybrush", (440, 160, 720, 640)),
    ("zunge", (480, 190, 640, 370)),
    ("full", (0, 0, 1280, 960)),
]


def load(path):
    return np.asarray(Image.open(path).convert("RGB")).astype(np.int16)


def block_size(a):
    eqh = (np.abs(a[:, 1:] - a[:, :-1]).sum(-1) == 0)
    eqv = (np.abs(a[1:] - a[:-1]).sum(-1) == 0)
    hist = {}
    for eq in (eqh, eqv):
        for row in eq:
            i, n = 0, len(row)
            while i < n:
                if row[i]:
                    j = i
                    while j < n and row[j]:
                        j += 1
                    length = j - i
                    if 2 <= length <= 16:
                        hist[length] = hist.get(length, 0) + 1
                    i = j
                else:
                    i += 1
    if hist:
        size = max(hist, key=hist.get)
        share = hist[size] / sum(hist.values())
    else:
        size, share = 0, 0.0
    return float(eqh.mean()), float(eqv.mean()), size, float(share)


def tile_coords(h, w, tile, step):
    ys = list(range(0, max(1, h - tile + 1), step))
    xs = list(range(0, max(1, w - tile + 1), step))
    if h >= tile and ys[-1] != h - tile:
        ys.append(h - tile)
    if w >= tile and xs[-1] != w - tile:
        xs.append(w - tile)
    return xs, ys


def duplicate_peak(gray, x0, y0, tile, max_shift, coherence):
    if cv2 is None:
        return 0.0, 0, 0, 0.0
    t = tile
    ts = t // 2
    off = (t - ts) // 2
    H, W = gray.shape
    X0 = max(0, x0 - max_shift)
    Y0 = max(0, y0 - max_shift)
    X1 = min(W, x0 + t + max_shift)
    Y1 = min(H, y0 + t + max_shift)
    search = gray[Y0:Y1, X0:X1]
    tpl = gray[y0 + off:y0 + off + ts, x0 + off:x0 + off + ts]
    if ts < 1 or search.shape[0] < ts or search.shape[1] < ts:
        return 0.0, 0, 0, 0.0
    R = cv2.matchTemplate(search, tpl, cv2.TM_CCOEFF_NORMED)
    sx = x0 + off - X0
    sy = y0 + off - Y0
    yy, xx = np.ogrid[:R.shape[0], :R.shape[1]]
    outside = ~((np.abs(xx - sx) <= coherence) & (np.abs(yy - sy) <= coherence))
    if outside.sum() == 0:
        return 0.0, 0, 0, 0.0
    k = int(np.argmax(np.where(outside, R, -2.0)))
    py, px = np.unravel_index(k, R.shape)
    noise = float(np.percentile(R[outside], 95))
    return float(R[py, px]), int(px - sx), int(py - sy), noise


def region_scan(rgb, box, tile=128, step=64):
    gray = (rgb @ np.array([0.299, 0.587, 0.114])).astype(np.float32)
    x0, y0, x1, y1 = box
    best = None
    for y in tile_coords(y0, y1, tile, step)[1]:
        for x in tile_coords(x0, x1, tile, step)[0]:
            ncc, dx, dy, noise = duplicate_peak(gray, x, y, tile, 32, 14)
            margin = ncc - noise
            if best is None or margin > best[0]:
                best = (margin, ncc, dx, dy, noise, x, y)
    return best


def fmt_block(rgb, box):
    x0, y0, x1, y1 = box
    eqh, eqv, size, share = block_size(rgb[y0:y1, x0:x1])
    return eqh, eqv, size, share


def detail(rgb, box):
    x0, y0, x1, y1 = box
    gray = cv2.cvtColor(rgb[y0:y1, x0:x1].astype(np.uint8), cv2.COLOR_RGB2GRAY)
    lap = cv2.Laplacian(gray, cv2.CV_64F)
    gx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
    return float(lap.var()), float(np.hypot(gx, gy).mean())


def main():
    hd = load(HD)
    b8 = load(B8)
    print("=== Zungenzug Raum 30, Frame h00083/r00083 (Spiel-F=209) ===")
    print("HD {}x{} | 8bit {}x{} | Anzeige 1280x960 (HD /2 BOX, 8bit x2 NEAREST)".format(
        hd.shape[1] * 2, hd.shape[0] * 2, b8.shape[1] // 2, b8.shape[0] // 2))
    print()
    print("{:<20} {:>18} | {:>10} {:>10} | {:>8} {:>8} | {:>24} | {}".format(
        "Region", "Koordinaten", "MAD HD/8b", "Pixel>25", "Block", "eqH/eqV",
        "Duplikat NCC/dx/dy", "Detail HD/8b"))
    print("-" * 160)
    for name, box in REGIONS:
        x0, y0, x1, y1 = box
        dh = np.abs(hd[y0:y1, x0:x1] - b8[y0:y1, x0:x1]).sum(-1)
        mad = dh.mean()
        frac = (dh > 25).mean() * 100.0
        eqh, eqv, size, share = fmt_block(hd, box)
        best = region_scan(hd, box)
        margin, ncc, dx, dy, noise, bx, by = best
        bhd = region_scan(b8, box)
        dhd = detail(hd, box)
        d8 = detail(b8, box)
        print("{:<20} {:>18} | {:>10.2f} {:>9.1f}% | {:>4d}px {:>7.2f} | NCC {:.3f} dx={:+d} dy={:+d} | {:.0f}/{:.0f}".format(
            name, "{},{}-{},{}".format(*box), mad, frac, size, eqh,
            ncc, dx, dy, dhd[0], d8[0]))
        if name == "zunge":
            print("  Kontrolle 8bit: Duplikat NCC {:.3f} dx={:+d} dy={:+d} Rauschen {:.3f} | Detail Laplace {:.0f}/{:.0f}".format(
                bhd[1], bhd[2], bhd[3], bhd[4], d8[0], d8[1]))
            print("  Detail HD Laplace {:.0f}, Gradient {:.2f}; 8bit Laplace {:.0f}, Gradient {:.2f}".format(
                dhd[0], dhd[1], d8[0], d8[1]))
    print()
    print("Bewertung: Duplikat/Versatz, wenn NCC>=0.75 und NCC-Rauschen>=0.25.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
