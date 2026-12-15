#!/usr/bin/env python3
"""Zusatzmessung (nicht die Briefing-Primaermessung): like-for-like-Vergleich.

Die r-Frames sind nur 640-camx Spalten breit (vs-Ringende); die Naht
(Raumspalte 640) liegt am rechten r-Rand. Deshalb zusaetzlich:
A) h-Frames (HD-Komposit, volles Fenster 1280x960 = DIV2): Nahtpaar in
   h-Koordinaten (2s-1, 2s) mit s=640-camx (native Fensterspalte der Naht).
   E4-Referenz mit HD: Paar 591->592 (s=296) = 436/960 = 0,454.
B) r-Ueberlappung raumaligniert (gleiche Frame-Indizes beider Laeufe):
   Pixel mit RGB-Summen-Diff >75 im gemeinsamen Raumspaltenbereich.
C) h-Ueberlappung raumaligniert wie B.
Aufruf: measure_compare.py <lauf1_dir> <lauf2_dir>
"""
import glob
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def load(p):
    return np.asarray(Image.open(p).convert("RGB")).astype(int)


def share_pair(arr, a, b):
    j = np.abs(arr[:, b] - arr[:, a]).sum(axis=1)
    return float((j > 75).mean()), float(j.mean())


def cams(dumps):
    out = {}
    for line in (Path(dumps) / "cam.txt").read_text().splitlines():
        t = line.split()
        if len(t) >= 2 and t[0].isdigit():
            out[t[0]] = int(t[1])
    return out


def median(xs):
    xs = sorted(xs)
    n = len(xs)
    return xs[n // 2] if n % 2 else 0.5 * (xs[n // 2 - 1] + xs[n // 2])


def analyse_h(dumps):
    cm = cams(dumps)
    shares, rows = [], []
    for hp in sorted(glob.glob(str(Path(dumps) / "h*.ppm"))):
        no = Path(hp).stem[1:]
        cam = cm.get(no)
        s = 640 - cam
        a, b = 2 * s - 1, 2 * s
        arr = load(hp)
        sh, mj = share_pair(arr, a, b)
        shares.append(sh)
        rows.append({"file": Path(hp).name, "camx": cam, "seam_native": s,
                     "pair_h": [a, b], "share": round(sh, 6), "mean_jump": round(mj, 1),
                     "mean": round(float(arr.mean()), 2)})
    return {"n": len(rows), "median_share": round(median(shares), 6),
            "min_share": round(min(shares), 6), "max_share": round(max(shares), 6),
            "cams": sorted({r["camx"] for r in rows}), "frames": rows}


def overlap_stats(d1, d2, kind, scale):
    """scale=1: r (nativ), scale=2: h (DIV2). Raumaligniert ueber cam.txt."""
    cm1, cm2 = cams(d1), cams(d2)
    out = []
    for i in range(25):
        p1, p2 = Path(d1) / f"{kind}{i:05d}.ppm", Path(d2) / f"{kind}{i:05d}.ppm"
        if not p1.exists() or not p2.exists():
            continue
        a1, a2 = load(p1), load(p2)
        c1cam, c2cam = cm1[f"{i:05d}"], cm2[f"{i:05d}"]
        # Bildbreite in nativen Spalten: h = volles Fenster (640), r = 640-cam (bis Raum 640).
        w1n = 640 if kind == "h" else a1.shape[1] // scale
        w2n = 640 if kind == "h" else a2.shape[1] // scale
        lo = max(c1cam, c2cam)                      # erste gemeinsame Raumspalte
        hi = min(c1cam + w1n, c2cam + w2n)          # exklusiv
        x1 = ((lo - c1cam) * scale, (hi - c1cam) * scale)
        x2 = ((lo - c2cam) * scale, (hi - c2cam) * scale)
        c1 = a1[:, x1[0]:x1[1]]
        c2 = a2[:, x2[0]:x2[1]]
        w = min(c1.shape[1], c2.shape[1])
        d = np.abs(c1[:, :w] - c2[:, :w]).sum(axis=2)
        out.append({"idx": i, "room_cols": [lo, hi],
                    "share_gt75": round(float((d > 75).mean()), 6),
                    "mean_diff": round(float(d.mean()), 2)})
    return {"n": len(out),
            "median_share_gt75": round(median([o["share_gt75"] for o in out]), 6) if out else None,
            "min_share_gt75": min(o["share_gt75"] for o in out) if out else None,
            "frames": out}


def main():
    d1, d2 = Path(sys.argv[1]) / "dumps", Path(sys.argv[2]) / "dumps"
    res = {
        "lauf1_h_seam": analyse_h(d1),
        "lauf2_h_seam": analyse_h(d2),
        "r_overlap": overlap_stats(d1, d2, "r", 1),
        "h_overlap": overlap_stats(d1, d2, "h", 2),
    }
    print(json.dumps(res, indent=1))
    for k in ("lauf1_h_seam", "lauf2_h_seam"):
        r = res[k]
        print(f"{k}: median={r['median_share']} min={r['min_share']} max={r['max_share']} "
              f"cams={r['cams']} n={r['n']}")
    for k in ("r_overlap", "h_overlap"):
        r = res[k]
        print(f"{k}: median_share_gt75={r['median_share_gt75']} min={r['min_share_gt75']} n={r['n']}")


if __name__ == "__main__":
    main()
