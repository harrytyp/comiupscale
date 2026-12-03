#!/usr/bin/env python3
"""Pack step: fill colour below alpha 0 before the 4x upscale (alpha bleed).

The 1x RGB cel keeps the mask colour below transparent pixels.  This step
replaces that colour with the nearest visible border colour, leaves the alpha
untouched, upscales the filled RGB and carries the alpha separately (nearest or
bilinear plus a hard 50 percent cut).  Only files in --output are written.

Alpha basis is the shipped 4x alpha downsampled to 1x with NEAREST.  That keeps
the existing mask shape (including the alpha hole fixes from issue 34) and makes
the bleed the only changed variable.
"""
import argparse
import multiprocessing as mp
import os
import sys
import time

import cv2
import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import upscale_esrgan as esrgan  # noqa: E402  loads the model once, shared by fork

DEFAULT_SOURCE = os.path.join(ROOT, ".variants", "extract", "COMI", "IMAGES", "objects")
DEFAULT_HD = os.path.join(ROOT, "hd", "objects")
DEFAULT_OUT = os.path.join(ROOT, "hd_candidate43", "objects")

MODEL = None


def flood_fill_border(rgb, holes):
    """Colour of the nearest visible pixel in every transparent pixel."""
    if not holes.any() or holes.all():
        return rgb.copy()
    dist, labels = cv2.distanceTransformWithLabels(
        (holes * 255).astype(np.uint8), cv2.DIST_L2, 3, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(~holes)
    lookup = np.zeros(int(labels.max()) + 1, dtype=np.int64)
    lookup[labels[ys, xs]] = np.arange(len(ys))
    out = rgb.copy()
    my, mx = np.nonzero(holes)
    src = lookup[labels[my, mx]]
    out[my, mx] = rgb[ys[src], xs[src]]
    return out


def alpha_up(alpha, out_w, out_h, mode):
    if mode == "nearest":
        soft = cv2.resize(alpha, (out_w, out_h), interpolation=cv2.INTER_NEAREST)
    else:
        soft = cv2.resize(alpha, (out_w, out_h), interpolation=cv2.INTER_LINEAR)
    return np.where(soft >= 128, 255, 0).astype(np.uint8)


def process_one(name):
    src_path = os.path.join(SOURCE, name)
    hd_path = os.path.join(REFERENCE, name)
    out_path = os.path.join(OUTPUT, name)
    if os.path.exists(out_path):
        return name, "skip", 0, 0

    rgb = np.array(Image.open(src_path).convert("RGB"))
    h, w = rgb.shape[:2]
    ref = np.array(Image.open(hd_path).convert("RGBA"))
    oh, ow = ref.shape[:2]
    down = cv2.INTER_NEAREST if ALPHA_MODE == "nearest" else cv2.INTER_AREA
    src_alpha = cv2.resize(ref[:, :, 3], (w, h), interpolation=down)
    holes = src_alpha < 128

    filled = flood_fill_border(rgb, holes)
    out_rgb = np.clip(esrgan.upscale_bgr(filled[:, :, ::-1].copy()), 0, 255).astype(np.uint8)
    out_rgb = out_rgb[:, :, ::-1]
    out_alpha = alpha_up(src_alpha, ow, oh, ALPHA_MODE)
    rgba = np.dstack([out_rgb, out_alpha]).astype(np.uint8)
    Image.fromarray(rgba, "RGBA").save(out_path, optimize=True)
    return name, "ok", int((out_alpha != ref[:, :, 3]).sum()), int(holes.sum())


def init_worker(source, reference, output, alpha_mode):
    global SOURCE, REFERENCE, OUTPUT, ALPHA_MODE, MODEL
    SOURCE, REFERENCE, OUTPUT, ALPHA_MODE = source, reference, output, alpha_mode
    MODEL = esrgan.model
    try:
        import torch
        torch.set_num_threads(1)
    except Exception:
        pass


def main():
    global SOURCE, REFERENCE, OUTPUT, ALPHA_MODE
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default=DEFAULT_SOURCE, help="1x object cels (palette PNG)")
    ap.add_argument("--reference-hd", default=DEFAULT_HD, help="shipped 4x alpha basis")
    ap.add_argument("--output", default=DEFAULT_OUT)
    ap.add_argument("--alpha-interp", choices=("nearest", "bilinear"), default="bilinear")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    SOURCE, REFERENCE, OUTPUT, ALPHA_MODE = (
        args.source, args.reference_hd, args.output, args.alpha_interp)
    os.makedirs(OUTPUT, exist_ok=True)

    names = sorted(n for n in os.listdir(SOURCE) if n.endswith(".png"))
    if args.limit:
        names = names[:args.limit]
    print("source", SOURCE)
    print("reference", REFERENCE)
    print("output", OUTPUT)
    print("files", len(names), "alpha", ALPHA_MODE, "workers", args.workers, flush=True)

    t0 = time.time()
    done = changed = filled_total = 0
    alpha_diff = 0
    with mp.Pool(args.workers, initializer=init_worker,
                 initargs=(SOURCE, REFERENCE, OUTPUT, ALPHA_MODE)) as pool:
        for i, (name, status, adiff, nfill) in enumerate(
                pool.imap_unordered(process_one, names, chunksize=1), 1):
            if status == "ok":
                done += 1
                changed += 1
                alpha_diff += adiff
                filled_total += nfill
            if i % 25 == 0 or i == len(names):
                el = time.time() - t0
                print("%4d/%4d  %5.1f s  ETA %5.1f min  %s" %
                      (i, len(names), el, (el / i) * (len(names) - i) / 60.0, name), flush=True)
    print("written %d, alpha pixels differing from shipped: %d, filled 1x pixels: %d, %.1f s" %
          (done, alpha_diff, filled_total, time.time() - t0))


if __name__ == "__main__":
    main()
