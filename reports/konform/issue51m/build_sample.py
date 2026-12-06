#!/usr/bin/env python3
"""Issue 51m: maskenbewusste Stichprobe (bester / mittlerer / schlechtester Frame).

Nimmt den RGB-Inhalt aus dem maskenbewussten RealESRGAN-Lauf der frischen
SD-Extraktion und behaelt die Alpha-Silhouette der Produktion bei (wie
BEFUND_51i/build_candidate.py). Schreibt die Kandidaten nach kandidat/ und
ergaenzt frames.csv fuer die drei Zeilen um die Kandidaten-Luma.

Aufruf:
  /opt/data/local/comi-hd-repo/venv/bin/python \
    reports/konform/issue51m/build_sample.py
"""
import csv
import json
import os

import cv2
import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
SDL = os.path.join(BASE, "sd")
WORK = os.path.join(BASE, "work")
KAND = os.path.join(BASE, "kandidat")
HD = os.path.join(BASE, "..", "..", "..", "hd", "costumes")
FRAME = "LFLF_0013_AKOS_0063_aframe_%d.png"

# Stichprobe: bester, mittlerer, schlechtester Frame der frames.csv-Verteilung.
SAMPLE = [
    (8, "bester"),
    (44, "mittlerer"),
    (6, "schlechtester"),
]
EIGHTBIT_51H = {67: 113.420, 57: 112.522}


def luma(rgb):
    return 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]


def nearest_fill(rgb, valid):
    holes = ~valid
    if not holes.any():
        return rgb
    dist, labels = cv2.distanceTransformWithLabels(
        (holes * 255).astype(np.uint8), cv2.DIST_L2, 3, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(valid)
    lookup = np.zeros(int(labels.max()) + 1, dtype=np.int64)
    lookup[labels[ys, xs]] = np.arange(len(ys))
    out = rgb.copy()
    my, mx = np.nonzero(holes)
    src = lookup[labels[my, mx]]
    out[my, mx] = rgb[ys[src], xs[src]]
    return out


def sd_footprint(sd, prod):
    mask = Image.fromarray((sd[..., 3] == 255).astype(np.uint8) * 255)
    mask = mask.resize((prod.shape[1], prod.shape[0]), Image.NEAREST)
    return np.asarray(mask) == 255


def main():
    os.makedirs(KAND, exist_ok=True)
    results = []
    for cel, role in SAMPLE:
        sd = np.asarray(Image.open(os.path.join(SDL, FRAME % cel)).convert("RGBA"))
        prod = np.asarray(Image.open(os.path.join(HD, FRAME % cel)).convert("RGBA"))
        up = np.asarray(Image.open(os.path.join(WORK, "up%d.png" % cel)).convert("RGBA"))
        if prod.shape[:2] != up.shape[:2]:
            raise SystemExit("Groesse passt nicht: Cel %d %s vs %s" % (cel, prod.shape, up.shape))

        rgb = up[..., :3].astype(np.uint8)
        valid = up[..., 3] == 255
        rgb = nearest_fill(rgb, valid)
        alpha = prod[..., 3].copy()
        cand = np.dstack([rgb, alpha])
        cand[alpha == 0, :3] = 0
        Image.fromarray(cand, "RGBA").save(os.path.join(KAND, FRAME % cel))

        footprint = sd_footprint(sd, prod)
        sd_opaque = sd[..., 3] == 255
        prod_opaque = prod[..., 3] == 255
        cand_opaque = cand[..., 3] == 255

        sd_l = float(luma(sd[..., :3].astype(np.float64))[sd_opaque].mean())
        prod_f = float(luma(prod[..., :3].astype(np.float64))[footprint].mean())
        cand_f = float(luma(cand[..., :3].astype(np.float64))[footprint].mean())
        prod_o = float(luma(prod[..., :3].astype(np.float64))[prod_opaque].mean())
        cand_o = float(luma(cand[..., :3].astype(np.float64))[cand_opaque].mean())

        results.append({
            "cel": cel,
            "role": role,
            "sd_luma": sd_l,
            "prod_luma_sdflaeche": prod_f,
            "kandidat_luma_sdflaeche": cand_f,
            "kandidat_minus_produktion": cand_f - prod_f,
            "kandidat_minus_sd": cand_f - sd_l,
            "prod_luma_produktionsalpha": prod_o,
            "kandidat_luma_produktionsalpha": cand_o,
            "kandidat_minus_prod_alpha": cand_o - prod_o,
            "eightbit_referenz_51h": EIGHTBIT_51H.get(cel),
            "kandidat_minus_8bit": (cand_o - EIGHTBIT_51H[cel]) if cel in EIGHTBIT_51H else None,
            "sd_opaque_px": int(sd_opaque.sum()),
            "footprint_px": int(footprint.sum()),
        })
        print(
            "Cel %3d (%s): SD %.2f  Produktion(SD-Flaeche) %.2f  Kandidat(SD-Flaeche) %.2f  "
            "Kandidat-Produktion %+.2f" % (cel, role, sd_l, prod_f, cand_f, cand_f - prod_f)
        )

    with open(os.path.join(BASE, "sample.json"), "w") as fh:
        json.dump(results, fh, indent=2)

    # frames.csv um Kandidatenspalten ergaenzen (nur die drei Zeilen gefuellt).
    path = os.path.join(BASE, "frames.csv")
    with open(path, newline="") as fh:
        rows = list(csv.DictReader(fh))
    by_cel = {r["cel"]: r for r in results}
    for row in rows:
        cel = int(row["cel"])
        if cel in by_cel:
            r = by_cel[cel]
            row["kandidat_luma"] = "%.3f" % r["kandidat_luma_sdflaeche"]
            row["kandidat_minus_prod"] = "%.3f" % r["kandidat_minus_produktion"]
            row["kandidat_minus_sd"] = "%.3f" % r["kandidat_minus_sd"]
        else:
            row["kandidat_luma"] = ""
            row["kandidat_minus_prod"] = ""
            row["kandidat_minus_sd"] = ""
    fields = ["cel", "sd_luma", "prod_luma", "delta", "weiss_px", "kanten_px",
              "kandidat_luma", "kandidat_minus_prod", "kandidat_minus_sd"]
    with open(path, "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print("geschrieben: kandidat/, sample.json, frames.csv (Kandidatenspalten)")


if __name__ == "__main__":
    main()
