#!/usr/bin/env python3
"""Issue #43: visible key-colour pixels in the 3 px ring around the alpha edge.

Key colour per file comes from the 1x palette index whose area best matches the
transparent area of the reference image.  The ring is the set of visible pixels
(alpha > 0) at most 3 px away from the hard alpha edge.  A pixel counts when all
three channels are within 80 of the key colour (same tolerance as the prototype).
"""
import argparse
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

DEFAULT_SOURCE = "/opt/data/local/comi-hd-repo/.variants/extract/COMI/IMAGES/objects"
DEFAULT_BEFORE = "/opt/data/local/comi-hd-repo/hd/objects"
DEFAULT_AFTER = "/opt/data/local/comi-hd-repo/hd_candidate43/objects"
KEY_TOL = 80
EDGE_RADIUS = 3


def key_for(name, source, before_dir, before_alpha):
    src = Image.open(os.path.join(source, name))
    arr = np.array(src)
    pal = src.getpalette() or []
    h, w = arr.shape
    ref = cv2.resize(before_alpha, (w, h), interpolation=cv2.INTER_NEAREST)
    trans = ref < 128
    best = (-1.0, None)
    for idx in np.unique(arr):
        m = arr == idx
        inter = int((m & trans).sum())
        union = int((m | trans).sum())
        if union:
            iou = inter / union
            if iou > best[0]:
                best = (iou, int(idx))
    if best[1] is not None and best[0] >= 0.2 and len(pal) >= best[1] * 3 + 3:
        return tuple(int(v) for v in pal[best[1] * 3:best[1] * 3 + 3]), best[0]
    vis = before_alpha == 0
    if vis.any():
        rgba = np.array(Image.open(os.path.join(before_dir, name)).convert("RGBA"))
        vals, counts = np.unique(rgba[:, :, :3][vis].reshape(-1, 3), axis=0, return_counts=True)
        return tuple(int(v) for v in vals[int(np.argmax(counts))]), best[0]
    return None, best[0]


def edge_mask(alpha):
    solid = (alpha >= 128).astype(np.uint8)
    er = cv2.erode(solid, np.ones((3, 3), np.uint8))
    return (solid & (~er.astype(bool))).astype(bool)


def count_key(rgb, alpha, key):
    edge = edge_mask(alpha)
    if not edge.any():
        return 0, 0
    dist = cv2.distanceTransform((~edge).astype(np.uint8), cv2.DIST_L2, 3)
    ring = (dist <= EDGE_RADIUS) & (alpha > 0)
    d = np.abs(rgb.astype(np.int16) - np.array(key, dtype=np.int16))
    return int((ring & (d.max(axis=2) <= KEY_TOL)).sum()), int(edge.sum())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--before", default=DEFAULT_BEFORE)
    ap.add_argument("--after", default=DEFAULT_AFTER)
    ap.add_argument("--source", default=DEFAULT_SOURCE)
    ap.add_argument("--csv", default="/opt/data/local/comi-hd-repo/reports/konform/issue43/fringe_per_file.csv")
    ap.add_argument("--json", default="/opt/data/local/comi-hd-repo/reports/konform/issue43/fringe_summary.json")
    args = ap.parse_args()

    names = sorted(n for n in os.listdir(args.before) if n.endswith(".png"))
    rows = []
    for i, name in enumerate(names, 1):
        b = np.array(Image.open(os.path.join(args.before, name)).convert("RGBA"))
        a = np.array(Image.open(os.path.join(args.after, name)).convert("RGBA"))
        if b.shape != a.shape:
            raise SystemExit("size mismatch: " + name)
        key, iou = key_for(name, args.source, args.before, b[:, :, 3])
        cb, eb = count_key(b[:, :, :3], b[:, :, 3], key) if key else (0, 0)
        ca, ea = count_key(a[:, :, :3], a[:, :, 3], key) if key else (0, 0)
        rows.append(dict(file=name, key=key, key_iou=round(float(iou), 3),
                         before=cb, after=ca, delta=ca - cb,
                         edge_before=eb, edge_after=ea))
        if i % 100 == 0:
            print("%d/%d" % (i, len(names)), flush=True)

    rows.sort(key=lambda r: (-r["before"], r["file"]))
    with open(args.csv, "w") as fh:
        fh.write("file,key_r,key_g,key_b,key_iou,before,after,delta,edge_before,edge_after\n")
        for r in rows:
            k = r["key"] or (0, 0, 0)
            fh.write("%s,%d,%d,%d,%.3f,%d,%d,%d,%d,%d\n" % (
                r["file"], k[0], k[1], k[2], r["key_iou"], r["before"], r["after"],
                r["delta"], r["edge_before"], r["edge_after"]))

    total_before = sum(r["before"] for r in rows)
    total_after = sum(r["after"] for r in rows)
    files_before = sum(1 for r in rows if r["before"] > 0)
    files_after = sum(1 for r in rows if r["after"] > 0)
    changed = sum(1 for r in rows if r["delta"] != 0)
    summary = dict(files=len(rows), total_before=total_before, total_after=total_after,
                   files_before=files_before, files_after=files_after, files_changed=changed,
                   key_tolerance=KEY_TOL, edge_radius=EDGE_RADIUS,
                   top_before=rows[:20])
    with open(args.json, "w") as fh:
        json.dump(summary, fh, indent=2)
    print("files %d" % len(rows))
    print("before %d in %d files" % (total_before, files_before))
    print("after  %d in %d files" % (total_after, files_after))
    print("files changed %d" % changed)
    print("csv", args.csv)
    print("top before:")
    for r in rows[:10]:
        print("  %-52s %6d -> %6d key=%s" % (r["file"], r["before"], r["after"], r["key"]))


if __name__ == "__main__":
    main()
