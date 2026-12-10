#!/usr/bin/env python3
"""Issue 51o: Batch-Kandidatenkette aus issue51i/build_candidate.py fuer eine Frameliste.

Je Frame (entspricht exakt dem 51i-Weg):
  1. Maskenbewusster RealESRGAN-Upscale der frischen SD-Extraktion
     (scripts/upscale_esrgan.py, read_with_mask + inpaint_mask_colour)
     -> work/up<cel>.png + Manifest.
  2. nearest_fill des RGB ueber die nicht-deckenden Flaechen (Code aus
     issue51i/build_candidate.py), Alpha-Silhouette unveraendert aus der
     Produktion (hd/costumes/), RGB bei Alpha==0 auf 0.
  -> kandidat/LFLF_0013_AKOS_0063_aframe_<cel>.png
Laufzeit je Frame wird nach progress.csv geschrieben (cel,dauer_s,ok).
hd/ wird nur gelesen, nie beschrieben.

Aufruf:
  /opt/data/local/comi-hd-repo/venv/bin/python \
    reports/konform/issue51o/batch_kandidat.py --frames 67 57 \
    --sd-dir /opt/data/cache/scratch/opencode/issue51o_fresh0063
"""
import argparse
import csv
import os
import subprocess
import time

import numpy as np
import cv2
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(BASE, "..", "..", ".."))
FRAME = "LFLF_0013_AKOS_0063_aframe_%d.png"
UPSCALE_PY = "/opt/data/local/comi-hd-repo/.venv-upscale/bin/python"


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


def build_one(cel, sd_dir, hd_dir, work_dir, kand_dir):
    name = FRAME % cel
    up_path = os.path.join(work_dir, "up%d.png" % cel)
    env = dict(os.environ)
    env["COMI_MODELS_DIR"] = "/opt/data/local/comi-hd-repo/models"
    env["COMI_UPSCALE_DEVICE"] = "cpu"
    subprocess.run(
        [UPSCALE_PY, os.path.join(REPO, "scripts", "upscale_esrgan.py"),
         "--input", os.path.join(sd_dir, name),
         "--output", up_path,
         "--manifest", os.path.join(work_dir, "manifest%d.json" % cel)],
        check=True, env=env, cwd=REPO,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    final = np.asarray(Image.open(os.path.join(hd_dir, name)).convert("RGBA"))
    up = np.asarray(Image.open(up_path).convert("RGBA"))
    if final.shape[:2] != up.shape[:2]:
        raise SystemExit("size mismatch %d: %s vs %s" % (cel, final.shape, up.shape))
    rgb = up[..., :3].astype(np.uint8)
    rgb = nearest_fill(rgb, up[..., 3] == 255)
    alpha = final[..., 3].copy()
    out = np.dstack([rgb, alpha])
    out[alpha == 0, :3] = 0
    Image.fromarray(out, "RGBA").save(os.path.join(kand_dir, name))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=int, nargs="+", required=True)
    ap.add_argument("--sd-dir", required=True)
    ap.add_argument("--hd-dir", default=os.path.join(REPO, "hd", "costumes"))
    ap.add_argument("--work-dir", default=os.path.join(BASE, "work"))
    ap.add_argument("--kand-dir", default=os.path.join(BASE, "kandidat"))
    args = ap.parse_args()
    os.makedirs(args.work_dir, exist_ok=True)
    os.makedirs(args.kand_dir, exist_ok=True)
    progress = os.path.join(BASE, "progress.csv")
    new = not os.path.exists(progress)
    with open(progress, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["cel", "dauer_s", "ok"])
        for cel in args.frames:
            t0 = time.time()
            try:
                build_one(cel, args.sd_dir, args.hd_dir, args.work_dir, args.kand_dir)
                ok = 1
            except Exception as e:
                print("frame %d FEHLER: %s" % (cel, e))
                ok = 0
            dauer = round(time.time() - t0, 2)
            w.writerow([cel, dauer, ok])
            f.flush()
            print("frame %d ok=%d dauer=%.2fs -> kandidat/%s" % (cel, ok, dauer, FRAME % cel))


if __name__ == "__main__":
    main()
