#!/usr/bin/env python3
"""Messung Raum-9-Paket wie run_ab.py (cache/scratch/bleed43):
semi 0<a<255, colour_a0, key_a0 (Dist <=20 zu RGB 107,199,27),
green_dominant_a0. Vorher = hd/-Pack, Nachher = Bleed-Output.
Plus Alpha-Diff gegen Pack (verloren/gewonnen). Schreibt messung.json/csv.
"""
import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
SCRATCH = ROOT / "cache" / "scratch" / "bleed43raum"
KEY = np.array([107, 199, 27], dtype=int)

GROUPS = [
    ("objects", ROOT / "hd" / "objects",
     SCRATCH / "raum" / "assets" / "upscaled" / "objects_bleed"),
    ("objects_layers", ROOT / "hd" / "objects_layers",
     SCRATCH / "raum" / "assets" / "upscaled" / "objects_layers_bleed"),
    ("costumes_probe", ROOT / "hd" / "costumes",
     SCRATCH / "probe" / "assets" / "upscaled" / "costumes_bleed"),
]


def metrics(path):
    a = np.array(Image.open(path).convert("RGBA"))
    alpha = a[:, :, 3]
    rgb = a[:, :, :3].astype(int)
    a0 = alpha == 0
    dist = np.sqrt(((rgb - KEY) ** 2).sum(axis=2))
    return {
        "size": [int(a.shape[1]), int(a.shape[0])],
        "semi_0_lt_a_lt_255": int(((alpha > 0) & (alpha < 255)).sum()),
        "colour_under_a0_nonblack": int((a0 & rgb.any(axis=2)).sum()),
        "keycolour_under_a0_dist20": int((a0 & (dist <= 20)).sum()),
        "green_dominant_under_a0": int((a0 & (rgb[:, :, 1] > rgb[:, :, 0] + 40)
                                        & (rgb[:, :, 1] > rgb[:, :, 2] + 40)).sum()),
        "alpha0_total": int(a0.sum()),
        "alpha255_total": int((alpha == 255).sum()),
    }, alpha


rows = []
summary = {}
for group, before_dir, after_dir in GROUPS:
    names = sorted(p.name for p in after_dir.glob("*.png"))
    tot = {"n": len(names), "semi_before": 0, "semi_after": 0,
           "key_before": 0, "key_after": 0, "colour_before": 0, "colour_after": 0,
           "green_before": 0, "green_after": 0, "alpha_lost": 0, "alpha_gained": 0}
    for name in names:
        mb, ab = metrics(before_dir / name)
        ma, aa = metrics(after_dir / name)
        assert mb["size"] == ma["size"], (name, mb["size"], ma["size"])
        lost = int(((ab == 255) & (aa == 0)).sum())
        gained = int(((ab == 0) & (aa == 255)).sum())
        row = {"group": group, "file": name, "size": ma["size"],
               "semi_before": mb["semi_0_lt_a_lt_255"], "semi_after": ma["semi_0_lt_a_lt_255"],
               "key_before": mb["keycolour_under_a0_dist20"], "key_after": ma["keycolour_under_a0_dist20"],
               "colour_before": mb["colour_under_a0_nonblack"], "colour_after": ma["colour_under_a0_nonblack"],
               "green_before": mb["green_dominant_under_a0"], "green_after": ma["green_dominant_under_a0"],
               "alpha_lost_vs_pack": lost, "alpha_gained_vs_pack": gained}
        rows.append(row)
        for k in ("semi_before", "semi_after", "key_before", "key_after",
                  "colour_before", "colour_after", "green_before", "green_after"):
            tot[k] += row[k]
        tot["alpha_lost"] += lost
        tot["alpha_gained"] += gained
        print("%-16s %-42s semi %6d->%-6d key %8d->%-8d colour %8d->%-8d alphaLost %d gained %d"
              % (group, name, row["semi_before"], row["semi_after"],
                 row["key_before"], row["key_after"], row["colour_before"],
                 row["colour_after"], lost, gained), flush=True)
    summary[group] = tot
    print("SUMME", group, json.dumps(tot), flush=True)

raum_tot = {k: sum(summary[g][k] for g in ("objects", "objects_layers"))
            for k in summary["objects"]}
summary["raum9_objects+layers"] = raum_tot
print("SUMME raum9 (objects+layers):", json.dumps(raum_tot), flush=True)

payload = {"key_colour_rgb": KEY.tolist(), "summary": summary, "rows": rows}
(SCRATCH / "messung_raum9.json").write_text(json.dumps(payload, indent=2))
with open(SCRATCH / "messung_raum9.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
print("WROTE", SCRATCH / "messung_raum9.json")
ok = all(r["semi_after"] == 0 and r["key_after"] == 0 for r in rows)
print("ALL_ZERO_SEMI_AND_KEY_AFTER:", ok)
