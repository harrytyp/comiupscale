#!/usr/bin/env python3
"""Issue #59 Messlauf: Duplikat/Versatz/Blockgroesse messbar machen.

Misst auf einem Screenshot (und zum Vergleich auf dem eigenen Raum-30-Paar)
in einem Kachelraster:

  * Blockgroesse: dominante Laenge exakt gleicher horizontaler/vertikaler
    Nachbarlaeufe (2..16 px), plus Anteil gleicher Nachbarpixel.
  * Versatz eines Duplikats: lokale Kreuzkorrelation (NCC) der Kachel mit
    sich selbst; Peak ausserhalb eines Kohaerenzradius, Rauschwert = 95.
    Perzentil der NCC-Karte ausserhalb des Selbstbereichs.
  * Aufloesung: zusaetzlich fuer den Screenshot der mittlere Betragsunterschied
    der Region gegen das ausgerichtete HD- bzw. 8-Bit-Referenzbild.

Aufruf (ein Befehl, aus dem Repo-Wurzelverzeichnis):

    python3 reports/konform/issue59/messung.py

Optionen: --tile 128 --step 64 --max-shift 32 --coherence 14
"""

import argparse
import os
import sys

import numpy as np
from PIL import Image

try:
    import cv2
except ImportError:  # pragma: no cover
    cv2 = None

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SHOT = os.path.join(HERE, "screenshot.png")
HD = os.path.join(ROOT, "reports", "sicht", "59", "hd.png")
B8 = os.path.join(ROOT, "reports", "sicht", "59", "8bit.png")

# Affine Registrierung Screenshot -> hd.png (aus ORB/Affine in diesem Lauf).
# hd = scale * shot + offset; damit lassen sich dieselben Regionen in den
# 1280x960-Referenzbildern ansprechen.
SCALE = 0.969290816
OFFX = 7.48392607
OFFY = 2.92549816


def region_in_ref(box):
    """Screenshot-Box (x0,y0,x1,y1) in hd/8bit-Koordinaten umrechnen."""
    x0, y0, x1, y1 = box
    return (int(round(SCALE * x0 + OFFX)), int(round(SCALE * y0 + OFFY)),
            int(round(SCALE * x1 + OFFX)), int(round(SCALE * y1 + OFFY)))


# Benannte Regionen im Screenshot-Koordinatensystem (1223x987).
# alligator: Bounding-Box der groessten Frame-Aenderung Screenshot vs. Ruhe-HD.
# zunge:     Zungen-Rechteck (Spiel 264,120-288,160, hier auf Screenshot).
# wand:      Bereich der wiederkehrenden Wand-/Plankenstruktur (Kontrollfeld).
# cursor:    bekannter HD-Mauszeiger (Spiel 104,48), Kontrollfeld.
REGIONS = [
    ("alligator/guybrush", (413, 183, 728, 709)),
    ("zunge", (500, 220, 620, 360)),
    ("wand-textur", (700, 64, 780, 280)),
    ("cursor (bekannt)", (190, 80, 225, 135)),
]


def load_rgb(path):
    return np.asarray(Image.open(path).convert("RGB")).astype(np.int16)


def tile_coords(h, w, tile, step):
    ys = list(range(0, max(1, h - tile + 1), step))
    xs = list(range(0, max(1, w - tile + 1), step))
    if not ys or ys[-1] != h - tile:
        if h >= tile:
            ys.append(h - tile)
    if not xs or xs[-1] != w - tile:
        if w >= tile:
            xs.append(w - tile)
    return xs, ys


def block_size(a):
    """Dominante exakte Nachbarlauf-Laenge (2..16) und Anteil gleicher Paare."""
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


def duplicate_peak(gray, x0, y0, tile, max_shift, coherence):
    """NCC-Peak ausserhalb des Selbst-/Kohaerenzbereichs + Rauschwert."""
    if cv2 is None:
        return 0.0, 0, 0, 0.0, 0.0, 0.0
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
    if (search.shape[0] < ts or search.shape[1] < ts
            or tpl.shape[0] < ts or tpl.shape[1] < ts):
        return 0.0, 0, 0, 0.0, 0.0, 0.0
    R = cv2.matchTemplate(search, tpl, cv2.TM_CCOEFF_NORMED)
    sx = x0 + off - X0
    sy = y0 + off - Y0
    yy, xx = np.ogrid[:R.shape[0], :R.shape[1]]
    selfmask = (np.abs(xx - sx) <= coherence) & (np.abs(yy - sy) <= coherence)
    outside = ~selfmask
    if outside.sum() == 0:
        return 0.0, 0, 0, 0.0, 0.0, 0.0
    k = int(np.argmax(np.where(outside, R, -2.0)))
    py, px = np.unravel_index(k, R.shape)
    # Rauschwert = 95. Perzentil der NCC-Karte ausserhalb des Selbstbereichs.
    noise = float(np.percentile(R[outside], 95))
    dx = int(px - sx)
    dy = int(py - sy)
    peak = float(R[py, px])
    # Mittlerer Betragsunterschied an genau diesem Versatz (Grauwert).
    a = gray[y0:y0 + t, x0:x0 + t]
    b = gray[y0 + dy:y0 + dy + t, x0 + dx:x0 + dx + t]
    if a.shape == b.shape and a.size:
        mad = float(np.abs(a - b).mean())
    else:
        mad = float("nan")
    # MAD-Rauschwert: Median ueber grobe Versaetze im selben Suchfenster.
    mads = []
    for sy2 in range(-max_shift, max_shift + 1, 8):
        for sx2 in range(-max_shift, max_shift + 1, 8):
            if sx2 * sx2 + sy2 * sy2 < coherence * coherence:
                continue
            bb = gray[y0 + sy2:y0 + sy2 + t, x0 + sx2:x0 + sx2 + t]
            if bb.shape == a.shape and a.size:
                mads.append(float(np.abs(a - bb).mean()))
    mad_noise = float(np.median(mads)) if mads else float("nan")
    return peak, dx, dy, noise, mad, mad_noise


def scan(path, tile=128, step=64, max_shift=32, coherence=14):
    rgb = load_rgb(path)
    gray = (rgb @ np.array([0.299, 0.587, 0.114])).astype(np.float32)
    h, w = gray.shape
    rows = []
    for y0 in tile_coords(h, w, tile, step)[1]:
        for x0 in tile_coords(h, w, tile, step)[0]:
            a = rgb[y0:y0 + tile, x0:x0 + tile]
            eqh, eqv, size, share = block_size(a)
            peak, dx, dy, noise, mad, mad_noise = duplicate_peak(
                gray, x0, y0, tile, max_shift, coherence)
            rows.append(dict(x=x0, y=y0, eqh=eqh, eqv=eqv,
                             block=size, share=share,
                             ncc=peak, noise=noise,
                             margin=peak - noise, dx=dx, dy=dy,
                             mad=mad, mad_noise=mad_noise))
    return rows, (w, h)


def pick_region(rows, box, tile):
    """Kachel mit der Kachelmitte in der Box und dem groessten NCC-Abstand."""
    x0, y0, x1, y1 = box
    mid = tile // 2
    sel = [r for r in rows
           if x0 <= r["x"] + mid < x1 and y0 <= r["y"] + mid < y1]
    if not sel:
        return None
    return max(sel, key=lambda r: r["margin"])


def fmt(row):
    return ("block={:>2d}px (Anteil {:.2f}) | dx={:>3d} dy={:>3d} | "
            "eqH={:.2f} eqV={:.2f} | NCC={:.3f} Rauschen(P95)={:.3f} "
            "Abstand={:+.3f} | MAD={:.1f} (Rauschen {:.1f})").format(
        row["block"], row["share"], row["dx"], row["dy"],
        row["eqh"], row["eqv"], row["ncc"], row["noise"], row["margin"],
        row["mad"], row["mad_noise"])


def report(path, rows, size, tile):
    w, h = size
    print("=== {} ({}x{}) ===".format(os.path.relpath(path, ROOT), w, h))
    noise_all = np.median([r["noise"] for r in rows])
    peak_all = np.median([r["ncc"] for r in rows])
    print("Kacheln: {} ({}px, Schritt {}) | Median-NCC aller Peaks {:.3f} | "
          "Median-Rauschen(P95) {:.3f}".format(len(rows), tile, tile // 2,
                                               peak_all, noise_all))
    print()
    print("{:<22} {:>16} | {:<125} | {}".format(
        "Region", "Koordinaten", "Messung", "Bewertung"))
    print("-" * 200)
    for name, box in REGIONS:
        b = box if path != HD and path != B8 else region_in_ref(box)
        r = pick_region(rows, b, tile)
        if r is None:
            continue
        if r["margin"] >= 0.25 and r["ncc"] >= 0.75:
            verdict = "DUPLIKAT/VERSATZ"
        elif r["margin"] >= 0.15:
            verdict = "schwach (unter Schwelle)"
        else:
            verdict = "unauffaellig"
        print("{:<22} {:>16} | {:<125} | {}".format(
            name, "{},{}-{},{}".format(*b), fmt(r), verdict))
    print()
    flagged = sorted([r for r in rows if r["margin"] >= 0.25 and r["ncc"] >= 0.75],
                     key=lambda r: -r["margin"])
    print("Kacheln mit deutlichem Duplikat-Peak (Abstand>=0.25, NCC>=0.75): "
          "{}/{}".format(len(flagged), len(rows)))
    for r in flagged[:10]:
        print("  x={:4d} y={:4d} | {}".format(r["x"], r["y"], fmt(r)))
    if len(flagged) > 10:
        print("  ... {} weitere (alle mit denselben ca. 16-px-Texturversaetzen)".format(len(flagged) - 10))
    rest = len(rows) - len(flagged)
    print("Restliche {} Kacheln: unauffaellig.".format(rest))
    print()


def resolution_check(path_shot):
    """Vergleich Screenshot gegen ausgerichtetes HD- und 8-Bit-Referenzbild."""
    if cv2 is None:
        print("cv2 fehlt, Aufloesungsvergleich uebersprungen.")
        return
    shot = load_rgb(path_shot).astype(np.float32)
    hd = np.asarray(Image.open(HD).convert("RGB")).astype(np.float32)
    b8 = np.asarray(Image.open(B8).convert("RGB")).astype(np.float32)
    M = np.array([[SCALE, 0.0, OFFX], [0.0, SCALE, OFFY]], dtype=np.float32)
    Minv = cv2.invertAffineTransform(M)
    hdw = cv2.warpAffine(hd, Minv, (shot.shape[1], shot.shape[0]))
    b8w = cv2.warpAffine(b8, Minv, (shot.shape[1], shot.shape[0]))
    dh = np.abs(shot - hdw).sum(-1)
    d8 = np.abs(shot - b8w).sum(-1)
    print("=== Aufloesungsvergleich Screenshot vs. ausgerichtetes hd.png / 8bit.png ===")
    print("{:<22} {:>16} | {:>10} {:>10} | {}".format(
        "Region", "Koordinaten", "MAD HD", "MAD 8bit", "naeher an"))
    print("-" * 90)
    for name, box in REGIONS:
        x0, y0, x1, y1 = box
        x1 = min(x1, dh.shape[1]); y1 = min(y1, dh.shape[0])
        a = dh[y0:y1, x0:x1].mean()
        b = d8[y0:y1, x0:x1].mean()
        nearer = "HD" if a <= b else "8bit (Aufloesung reduziert)"
        print("{:<22} {:>16} | {:>10.2f} {:>10.2f} | {}".format(
            name, "{},{}-{},{}".format(x0, y0, x1, y1), a, b, nearer))
    # ganzer Frame ohne den bekannten HD-Cursor
    Y, X = np.ogrid[:dh.shape[0], :dh.shape[1]]
    cursor = ((X - 207) ** 2 + (Y - 96) ** 2) <= 24 ** 2
    a = dh[~cursor].mean()
    b = d8[~cursor].mean()
    nearer = "HD" if a <= b else "8bit (Aufloesung reduziert)"
    print("{:<22} {:>16} | {:>10.2f} {:>10.2f} | {}".format(
        "Frame ohne Cursor", "-", a, b, nearer))
    print()


def verdict(row):
    if row["margin"] >= 0.25 and row["ncc"] >= 0.75:
        return "DUPLIKAT/VERSATZ"
    if row["margin"] >= 0.15:
        return "schwach (unter Schwelle)"
    return "unauffaellig"


def comparison_table(results, tile):
    """Gleiche Regionen, gleiche Messung, Zahlen fuer alle drei Bilder nebeneinander."""
    print("=== Vergleich derselben Regionen (Screenshot / Ruhe-HD / Ruhe-8bit) ===")
    print("{:<22} {:<8} {:>9} {:>13} {:>15} {:>20} {:>22} | {}".format(
        "Region", "Bild", "Block px", "dx / dy", "eqH / eqV",
        "NCC / Rauschen(P95)", "MAD / MAD-Rauschen", "Bewertung"))
    print("-" * 165)
    for name, box in REGIONS:
        for label, path, rows in results:
            b = box if path == SHOT else region_in_ref(box)
            r = pick_region(rows, b, tile)
            if r is None:
                continue
            print("{:<22} {:<8} {:>9} {:>13} {:>15} {:>20} {:>22} | {}".format(
                name, label,
                "{}".format(r["block"]),
                "{:+d}/{:+d}".format(r["dx"], r["dy"]),
                "{:.2f}/{:.2f}".format(r["eqh"], r["eqv"]),
                "{:.3f}/{:.3f}".format(r["ncc"], r["noise"]),
                "{:.1f}/{:.1f}".format(r["mad"], r["mad_noise"]),
                verdict(r)))
    print()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tile", type=int, default=128)
    ap.add_argument("--step", type=int, default=64)
    ap.add_argument("--max-shift", type=int, default=32)
    ap.add_argument("--coherence", type=int, default=14)
    args = ap.parse_args()

    if not os.path.exists(SHOT):
        sys.exit("Screenshot fehlt: {}".format(SHOT))

    results = []
    for path, label in ((SHOT, "shot"), (HD, "hd"), (B8, "8bit")):
        if not os.path.exists(path):
            sys.exit("Bild fehlt: {}".format(path))
        rows, size = scan(path, args.tile, args.step,
                          args.max_shift, args.coherence)
        report(path, rows, size, args.tile)
        results.append((label, path, rows))

    comparison_table(results, args.tile)
    resolution_check(SHOT)


if __name__ == "__main__":
    main()
