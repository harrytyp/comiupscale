#!/usr/bin/env python3
"""Issue 51n: Kandidat aller gebauten Frames gegen 8-Bit-Quelle und Produktion messen.

Messflaeche (aus BEFUND_51i fuer Cel 67 uebernommen): die echte SD-Deckflaeche,
also SD-Alpha == 255, per NEAREST auf die 4x-Groesse von Produktion/Kandidat
gebracht. Luma = 0.299R+0.587G+0.114B.

Schwellen (aus 51i/51h/51m uebernommen, nicht neu erfunden):
  AUSREISSEN = 25,0 Luma  – der in 51i/51h fuer Cel 67 belegte +25-Luma-Sprung
                           (Produktion - 8-Bit = +25,04; 51h zaehlt |Abw.|>25).
  STRICT      = 2,0 Luma  – 51h-Treuegrenze "|Abw.|<=2".
  MED20       = 20,0 Luma – 51m-Grenze fuer "zu hell" (> +20).

Das in 51k fuer das HD-Bild genannte Nebel-Rechteck (608,455)-(736,591) ist eine
Bildschirmflaeche im 1280x960-Dump. Ohne die Engine-DRAW-Position jedes der 84
Cels liegt sie nicht als Frame-Rechteck vor; die per-Frame-Entsprechung ist die
SD-Deckflaeche, auf der 51i Cel 67 gemessen hat.

Aufruf:
  python3 reports/konform/issue51n/measure_all.py
"""
import csv
import glob
import json
import os
import statistics

import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
SDL = os.path.join(BASE, "..", "issue51m", "sd")
KAND = os.path.join(BASE, "kandidat")
HD = os.path.join(BASE, "..", "..", "..", "hd", "costumes")
PATTERN = "LFLF_0013_AKOS_0063_aframe_%d.png"
OUT_CSV = os.path.join(BASE, "messung_frames.csv")
OUT_JSON = os.path.join(BASE, "messung_frames.json")

AUSREISSEN = 25.0
STRICT = 2.0
MED20 = 20.0


def luma(rgb):
    return 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]


def cel_number(path):
    return int(os.path.basename(path).split("aframe_")[-1].split(".")[0])


def footprint_on(sd_opaque, shape):
    mask = Image.fromarray((sd_opaque.astype(np.uint8) * 255))
    mask = mask.resize((shape[1], shape[0]), Image.NEAREST)
    return np.asarray(mask) == 255


def stats(rgb, mask):
    v = rgb[..., :3].astype(np.float64)
    L = luma(v)[mask]
    return {
        "luma": float(L.mean()),
        "rgb": [float(x) for x in v[mask].mean(axis=0)],
    }


def agg(values):
    a = np.asarray(values, dtype=np.float64)
    return {
        "median": float(np.median(a)),
        "max": float(a.max()),
        "max_abs": float(np.abs(a).max()),
        "min": float(a.min()),
    }


def main():
    rows = []
    missing = []
    for sd_path in sorted(glob.glob(os.path.join(SDL, PATTERN.replace("%d", "*"))),
                          key=cel_number):
        cel = cel_number(sd_path)
        cand_path = os.path.join(KAND, PATTERN % cel)
        prod_path = os.path.join(HD, PATTERN % cel)
        if not os.path.exists(cand_path):
            missing.append(cel)
            continue
        sd = np.asarray(Image.open(sd_path).convert("RGBA"))
        prod = np.asarray(Image.open(prod_path).convert("RGBA"))
        cand = np.asarray(Image.open(cand_path).convert("RGBA"))
        sd_opaque = sd[..., 3] == 255
        if not sd_opaque.any():
            missing.append(cel)
            continue
        fp = footprint_on(sd_opaque, prod.shape)
        if not fp.any():
            missing.append(cel)
            continue
        s = stats(sd, sd_opaque)
        p = stats(prod, fp)
        c = stats(cand, fp)
        rows.append({
            "cel": cel,
            "sd_luma": s["luma"],
            "prod_luma": p["luma"],
            "cand_luma": c["luma"],
            "prod_minus_sd": p["luma"] - s["luma"],
            "cand_minus_sd": c["luma"] - s["luma"],
            "sd_rgb": s["rgb"],
            "prod_rgb": p["rgb"],
            "cand_rgb": c["rgb"],
            "sd_opaque_px": int(sd_opaque.sum()),
            "footprint_px": int(fp.sum()),
            "prod_size": [int(prod.shape[1]), int(prod.shape[0])],
        })

    with open(OUT_CSV, "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["cel", "sd_luma", "prod_luma", "cand_luma",
                    "prod_minus_sd", "cand_minus_sd", "sd_opaque_px", "footprint_px"])
        for r in rows:
            w.writerow([r["cel"], "%.3f" % r["sd_luma"], "%.3f" % r["prod_luma"],
                        "%.3f" % r["cand_luma"], "%.3f" % r["prod_minus_sd"],
                        "%.3f" % r["cand_minus_sd"], r["sd_opaque_px"], r["footprint_px"]])

    prod_d = [r["prod_minus_sd"] for r in rows]
    cand_d = [r["cand_minus_sd"] for r in rows]
    summary = {
        "frames_measured": len(rows),
        "missing_cels": missing,
        "thresholds": {"ausreissen_25_luma": AUSREISSEN, "strict_2_luma": STRICT,
                       "med20_luma": MED20},
        "measurement_area": "SD-Deckflaeche (SD-Alpha==255, NEAREST auf 4x), wie BEFUND_51i",
        "fog_rect_51k_screen_1280x960": [608, 455, 736, 591],
        "production": {
            **agg(prod_d),
            "over_ausreissen": sum(1 for d in prod_d if d > AUSREISSEN),
            "over_med20": sum(1 for d in prod_d if d > MED20),
            "outside_strict": sum(1 for d in prod_d if abs(d) > STRICT),
        },
        "candidate": {
            **agg(cand_d),
            "over_ausreissen": sum(1 for d in cand_d if d > AUSREISSEN),
            "over_med20": sum(1 for d in cand_d if d > MED20),
            "outside_strict": sum(1 for d in cand_d if abs(d) > STRICT),
        },
        "rows": rows,
    }
    with open(OUT_JSON, "w") as fh:
        json.dump(summary, fh, indent=2)

    print("Frames gemessen: %d, fehlend: %d %s" % (
        len(rows), len(missing), missing[:5] + (["..."] if len(missing) > 5 else [])))
    for name, d in (("Produktion", summary["production"]),
                    ("Kandidat  ", summary["candidate"])):
        print("%s minus SD: median=%+.2f  max=%+.2f  |max|=%+.2f  min=%+.2f  "
              ">25=%d  >20=%d  |d|>2=%d"
              % (name, d["median"], d["max"], d["max_abs"], d["min"],
                 d["over_ausreissen"], d["over_med20"], d["outside_strict"]))
    worst = sorted(rows, key=lambda r: -abs(r["cand_minus_sd"]))[:5]
    print("Kandidat groesste |Abweichung|: %s" % ", ".join(
        "Cel %d %+.2f" % (r["cel"], r["cand_minus_sd"]) for r in worst))
    print("geschrieben: %s, %s" % (OUT_CSV, OUT_JSON))


if __name__ == "__main__":
    main()
