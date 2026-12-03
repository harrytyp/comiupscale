#!/usr/bin/env python3
"""Run the same object cels locally and on Kaggle and compare the results.

This is the end-to-end check for the configurable upscale backend. It needs the
torch/opencv stack, the model weights, and KAGGLE_KEY in the environment.

  python3 tests/compare_upscale_backends.py \
      --src assets/extracted/COMI/IMAGES/objects --reference hd/objects \
      --model models/RealESRGAN_x4plus_anime_6B.pth --limit 5 \
      --dataset-slug owner/comi-upscale-input \
      --kernel-slug owner/comi-upscale-kernel \
      --work .pipeline/backend-check
"""

import argparse
import json
import os
import shutil
import sys
import time

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from setup_wizard import upscale_backend  # noqa: E402


def compare_dirs(local_dir, kaggle_dir):
    names = sorted(n for n in os.listdir(local_dir) if n.endswith(".png"))
    remote = sorted(n for n in os.listdir(kaggle_dir) if n.endswith(".png"))
    rows = []
    total_pixels = 0
    total_abs = 0.0
    total_euclid = 0.0
    exact = 0
    alpha_diff = 0
    max_abs = 0
    for name in names:
        if name not in remote:
            continue
        a = np.array(Image.open(os.path.join(local_dir, name)).convert("RGBA"))
        b = np.array(Image.open(os.path.join(kaggle_dir, name)).convert("RGBA"))
        if a.shape != b.shape:
            rows.append({"file": name, "error": "shape %s vs %s" % (a.shape, b.shape)})
            continue
        opaque = (a[:, :, 3] >= 128) & (b[:, :, 3] >= 128)
        diff = np.abs(a[:, :, :3].astype(np.int16) - b[:, :, :3].astype(np.int16))
        pixels = int(opaque.sum())
        if pixels:
            d = diff[opaque]
            mean_abs = float(d.mean())
            mean_euclid = float(np.sqrt((d.astype(np.float64) ** 2).sum(axis=1)).mean())
            file_max = int(d.max())
            file_exact = int((d.sum(axis=1) == 0).sum())
            total_pixels += pixels
            total_abs += mean_abs * pixels
            total_euclid += mean_euclid * pixels
            exact += file_exact
            max_abs = max(max_abs, file_max)
        else:
            mean_abs = mean_euclid = 0.0
            file_max = file_exact = 0
        adiff = int((a[:, :, 3] != b[:, :, 3]).sum())
        alpha_diff += adiff
        rows.append({
            "file": name,
            "opaque_pixels": pixels,
            "mean_abs_rgb": mean_abs,
            "mean_rgb_euclid": mean_euclid,
            "max_abs_channel": file_max,
            "exactly_equal_pixels": file_exact,
            "alpha_diff_pixels": adiff,
        })
    summary = {
        "local_files": len(names),
        "kaggle_files": len(remote),
        "compared_files": len(rows),
        "missing_on_kaggle": sorted(set(names) - set(remote)),
        "alpha_identical": alpha_diff == 0,
        "alpha_diff_pixels": alpha_diff,
        "opaque_pixels": total_pixels,
        "mean_abs_rgb": (total_abs / total_pixels) if total_pixels else None,
        "mean_rgb_euclid": (total_euclid / total_pixels) if total_pixels else None,
        "max_abs_channel": max_abs,
        "exactly_equal_pixels": exact,
        "exact_equal_fraction": (exact / total_pixels) if total_pixels else None,
    }
    return summary, rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--reference", default="")
    ap.add_argument("--model", default=upscale_backend.default_model_path())
    ap.add_argument("--limit", type=int, default=5)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--dataset-slug", required=True)
    ap.add_argument("--kernel-slug", required=True)
    ap.add_argument("--accelerator", default="NvidiaTeslaT4")
    ap.add_argument("--timeout-min", type=int, default=60)
    ap.add_argument("--work", default=os.path.join(ROOT, ".pipeline", "backend-check"))
    args = ap.parse_args()

    local_dir = os.path.join(args.work, "local")
    kaggle_dir = os.path.join(args.work, "kaggle")
    src_dir = os.path.join(args.work, "src")
    ref_dir = os.path.join(args.work, "reference")
    os.makedirs(local_dir, exist_ok=True)
    os.makedirs(kaggle_dir, exist_ok=True)
    os.makedirs(src_dir, exist_ok=True)
    if args.reference:
        os.makedirs(ref_dir, exist_ok=True)

    names = sorted(n for n in os.listdir(args.src) if n.endswith(".png"))
    names = names[:args.limit]
    for name in names:
        shutil.copy2(os.path.join(args.src, name), os.path.join(src_dir, name))
        if args.reference:
            shutil.copy2(os.path.join(args.reference, name),
                         os.path.join(ref_dir, name))

    kaggle = {
        "dataset_slug": args.dataset_slug,
        "kernel_slug": args.kernel_slug,
        "accelerator": args.accelerator,
        "timeout_min": args.timeout_min,
    }
    reference = ref_dir if args.reference else None

    print("local upscale")
    t0 = time.time()
    local_stats = upscale_backend.upscale_dir(
        src_dir, local_dir, args.model, workers=args.workers,
        reference_dir=reference, backend="local")
    local_seconds = time.time() - t0

    print("kaggle upscale")
    t1 = time.time()
    kaggle_stats = upscale_backend.upscale_dir(
        src_dir, kaggle_dir, args.model, workers=args.workers,
        reference_dir=reference, backend="kaggle", kaggle=kaggle)
    kaggle_seconds = time.time() - t1

    summary, rows = compare_dirs(local_dir, kaggle_dir)
    report = {
        "input_limit": args.limit,
        "local": {"seconds": local_seconds, "stats": local_stats},
        "kaggle": {"seconds": kaggle_seconds, "stats": kaggle_stats},
        "comparison": summary,
        "files": rows,
    }
    path = os.path.join(args.work, "report.json")
    with open(path, "w") as fh:
        json.dump(report, fh, indent=2)
    print(json.dumps(summary, indent=2))
    print("report: " + path)


if __name__ == "__main__":
    main()
