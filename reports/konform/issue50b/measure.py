#!/usr/bin/env python3
"""Issue 50b: HD-Komposit gegen 8-Bit-Referenz fuer denselben Spielstand-Ladevorgang.
Schwelle wie sicht.sh: d = Summe |RGB_differenz|, Pixel zaehlt bei d > 25."""
import csv
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
RUNS = {"VORHER": HERE / "run_before", "NACHHER": HERE / "run_after"}
POST_FRAME = 181   # nach `load 13` (Raumwechsel 25 -> 16), gleiche Spielzeit in beiden Laeufen
PRE_FRAME = 49     # letzte Aufnahme vor dem Load (noch Raum 25)
CLEAN = HERE.parent / "issue44b" / "HD_frame00060.ppm"  # sauberer Raum-16-Load aus Issue 44b

def rgb(path):
    return np.asarray(Image.open(path).convert("RGB"))

def load_frames(run):
    m = {}
    for line in open(run / "frames.txt"):
        p = line.split()
        m[int(p[1].split("=")[1])] = int(p[0])
    return m

def metrics(run, frame):
    shots = load_frames(run)
    shot = shots[frame]
    h = rgb(run / f"h{shot:05d}.ppm")
    r = np.asarray(Image.open(run / f"r{shot:05d}.ppm").convert("RGB")
                   .resize((h.shape[1], h.shape[0]), Image.LANCZOS))
    d = np.abs(r.astype(int) - h.astype(int)).sum(2)
    luma_h = h.astype(float) @ np.array([0.299, 0.587, 0.114])
    luma_r = r.astype(float) @ np.array([0.299, 0.587, 0.114])
    return shot, h, r, {
        "mean_rgb_diff": float(d.mean()),
        "pixel_gt25_frac": float((d > 25).mean()),
        "dark_hd_frac": float((luma_h < 40).mean()),
        "dark_sd_frac": float((luma_r < 40).mean()),
    }

rows = []
for label, run in RUNS.items():
    for phase, frame in (("preload_room25", PRE_FRAME), ("loaded_room16", POST_FRAME)):
        shot, h, r, m = metrics(run, frame)
        clean = ""
        if phase == "loaded_room16" and CLEAN.exists():
            c = rgb(CLEAN)
            clean = f"{np.abs(c.astype(int)-h.astype(int)).sum(2).mean():.4f}"
        rows.append(dict(build=label, phase=phase, shot=shot, frame=frame,
                         mean_rgb_diff=f"{m['mean_rgb_diff']:.4f}",
                         pixel_gt25_frac=f"{m['pixel_gt25_frac']:.4f}",
                         dark_hd_frac=f"{m['dark_hd_frac']:.4f}",
                         dark_sd_frac=f"{m['dark_sd_frac']:.4f}",
                         diff_to_clean_hd=clean))
        if phase == "loaded_room16":
            Image.fromarray(h).save(HERE / f"{label}_hd.png")
            Image.fromarray(r).save(HERE / f"{label}_8bit.png")

with open(HERE / "messung.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)
for row in rows:
    print(row)
