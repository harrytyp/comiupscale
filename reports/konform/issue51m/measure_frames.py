#!/usr/bin/env python3
"""Issue 51m: alle 84 Frames von Kostuem 0063 gegen die Produktion messen.

Messflaeche ist die echte SD-Deckflaeche (SD-Alpha == 255), fuer die
Produktionsdatei per NEAREST auf deren Groesse (4x) gebracht. Auf dieser Flaeche:

  sd_luma    Luma 0.299R+0.587G+0.114B der SD-Extraktion (nativ)
  prod_luma  Luma derselben Flaeche in hd/costumes/..._aframe_<cel>.png
  delta      prod_luma - sd_luma
  weiss_px   Pixel in der Flaeche mit min(R,G,B) > 200 (Produktion)
  kanten_px  Randpixel der Flaeche (4-Nachbarschaft, Produktionsaufloesung)

Aufruf:
  python3 reports/konform/issue51m/measure_frames.py
"""
import csv
import glob
import json
import os
import statistics

import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
SDL = os.path.join(BASE, "sd")
HD = os.path.join(BASE, "..", "..", "..", "hd", "costumes")
PATTERN = "LFLF_0013_AKOS_0063_aframe_%d.png"
OUT_CSV = os.path.join(BASE, "frames.csv")
OUT_JSON = os.path.join(BASE, "frames_summary.json")


def luma(rgb):
    return 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]


def boundary(mask):
    """Randpixel einer binaeren Flaeche (mind. ein 4-Nachbar ausserhalb)."""
    inner = mask.copy()
    inner[1:, :] &= mask[:-1, :]
    inner[:-1, :] &= mask[1:, :]
    inner[:, 1:] &= mask[:, :-1]
    inner[:, :-1] &= mask[:, 1:]
    return mask & ~inner


def cel_number(path):
    return int(os.path.basename(path).split("aframe_")[-1].split(".")[0])


def main():
    rows = []
    for sd_path in sorted(glob.glob(os.path.join(SDL, "LFLF_0013_AKOS_0063_aframe_*.png")), key=cel_number):
        cel = cel_number(sd_path)
        prod_path = os.path.join(HD, PATTERN % cel)
        if not os.path.exists(prod_path):
            raise SystemExit("Produktionsdatei fehlt: %s" % prod_path)

        sd = np.asarray(Image.open(sd_path).convert("RGBA"))
        prod = np.asarray(Image.open(prod_path).convert("RGBA"))
        sd_opaque = sd[..., 3] == 255
        if not sd_opaque.any():
            raise SystemExit("SD-Frame ohne deckende Pixel: %s" % sd_path)

        # SD-Deckflaeche auf Produktionsgroesse (Faktor 4) abbilden.
        mask = Image.fromarray((sd_opaque.astype(np.uint8) * 255))
        mask = mask.resize((prod.shape[1], prod.shape[0]), Image.NEAREST)
        footprint = np.asarray(mask) == 255

        sd_luma = float(luma(sd[..., :3].astype(np.float64))[sd_opaque].mean())
        prod_luma = float(luma(prod[..., :3].astype(np.float64))[footprint].mean())
        white = (prod[..., :3].min(axis=2) > 200) & footprint
        edge = boundary(footprint)

        rows.append({
            "cel": cel,
            "sd_luma": sd_luma,
            "prod_luma": prod_luma,
            "delta": prod_luma - sd_luma,
            "weiss_px": int(white.sum()),
            "kanten_px": int(edge.sum()),
            "sd_opaque_px": int(sd_opaque.sum()),
            "prod_opaque_px": int((prod[..., 3] == 255).sum()),
            "footprint_px": int(footprint.sum()),
            "sd_size": [int(sd.shape[1]), int(sd.shape[0])],
            "prod_size": [int(prod.shape[1]), int(prod.shape[0])],
        })

    with open(OUT_CSV, "w", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["cel", "sd_luma", "prod_luma", "delta", "weiss_px", "kanten_px"])
        for r in rows:
            writer.writerow([
                r["cel"],
                "%.3f" % r["sd_luma"],
                "%.3f" % r["prod_luma"],
                "%.3f" % r["delta"],
                r["weiss_px"],
                r["kanten_px"],
            ])

    deltas = [r["delta"] for r in rows]
    summary = {
        "frames": len(rows),
        "delta": {
            "min": min(deltas),
            "median": statistics.median(deltas),
            "max": max(deltas),
            "over_plus20": sum(1 for d in deltas if d > 20),
            "over_plus10": sum(1 for d in deltas if d > 10),
            "below_minus5": sum(1 for d in deltas if d < -5),
        },
        "worst_overall": sorted(rows, key=lambda r: -r["delta"])[:5],
        "best_overall": sorted(rows, key=lambda r: r["delta"])[:5],
        "rows": rows,
    }
    with open(OUT_JSON, "w") as fh:
        json.dump(summary, fh, indent=2)

    print("Frames: %d" % len(rows))
    print("delta min/median/max: %.3f / %.3f / %.3f" % (
        min(deltas), statistics.median(deltas), max(deltas)))
    print("delta > +20: %d, > +10: %d, < -5: %d" % (
        summary["delta"]["over_plus20"], summary["delta"]["over_plus10"],
        summary["delta"]["below_minus5"]))
    print("schlechteste 5 (cel, delta, weiss_px, kanten_px, sd_opaque_px):")
    for r in summary["worst_overall"]:
        print("  %3d %+8.2f %7d %7d %8d" % (
            r["cel"], r["delta"], r["weiss_px"], r["kanten_px"], r["sd_opaque_px"]))
    print("beste 5:")
    for r in summary["best_overall"]:
        print("  %3d %+8.2f %7d %7d %8d" % (
            r["cel"], r["delta"], r["weiss_px"], r["kanten_px"], r["sd_opaque_px"]))
    print("geschrieben: %s, %s" % (OUT_CSV, OUT_JSON))


if __name__ == "__main__":
    main()
