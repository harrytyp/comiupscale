#!/usr/bin/env python3
"""Reproduziert die Messwerte fuer Issue #31 (Raum 25) und die Hintergrund-Auswahl.

Aufruf (venv mit Pillow/numpy):
  /opt/data/local/comi-hd-repo/venv/bin/python \
      reports/konform/issue31/measure_issue31.py --bild reports/konform/issue31/vergleich.png

Der h-Dump ist 1280x960, also 2x Bildschirm (640x480). Ein h-Pixel entspricht
daher 2 Komposit-Pixeln und bei HD-Skalierung 4 einem 2x2-Block des HD-Bildes.
Die Kamera (sdX, sdTop) steht in cam.txt.
"""

import argparse
import hashlib
import os
import re
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
HD_SCALE = 4
DUMP_STEP = 2


def load_ppm(path):
    return np.asarray(Image.open(path).convert("RGB")).astype(np.int16)


def load_png(path):
    return np.asarray(Image.open(path).convert("RGB")).astype(np.int16)


def camera(seq_dir):
    line = open(seq_dir / "cam.txt").readline().split()
    return int(line[1]), int(line[2])


def bg_patch(bg, sd_x, sd_y, x0, x1, y0, y1):
    out = np.zeros((y1 - y0, x1 - x0, 3), dtype=float)
    for y in range(y0, y1):
        for x in range(x0, x1):
            bx = sd_x * HD_SCALE + DUMP_STEP * x
            by = sd_y * HD_SCALE + DUMP_STEP * y
            block = bg[by:by + DUMP_STEP, bx:bx + DUMP_STEP]
            out[y - y0, x - x0] = block.reshape(-1, 3).mean(axis=0)
    return out


def red_mask(img):
    return (img[:, :, 0] - np.maximum(img[:, :, 1], img[:, :, 2])) > 40


def strict_mask(img):
    return (img[:, :, 0] > 120) & (img[:, :, 1] < 70) & (img[:, :, 2] < 70)


def largest_component(mask, x0, y0):
    seen = np.zeros_like(mask, dtype=bool)
    best = None
    h, w = mask.shape
    for sy in range(h):
        for sx in range(w):
            if not mask[sy, sx] or seen[sy, sx]:
                continue
            queue = deque([(sy, sx)])
            seen[sy, sx] = True
            area = 0
            minx = maxx = sx
            miny = maxy = sy
            while queue:
                cy, cx = queue.popleft()
                area += 1
                minx, maxx = min(minx, cx), max(maxx, cx)
                miny, maxy = min(miny, cy), max(maxy, cy)
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ny, nx = cy + dy, cx + dx
                    if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        queue.append((ny, nx))
            if best is None or area > best[0]:
                best = (area, x0 + minx, x0 + maxx, y0 + miny, y0 + maxy)
    return best


def region_stats(name, region, before, after, wrong, right, sd_x, sd_y):
    x0, x1, y0, y1 = region
    print(f"\n=== {name}: h-Fenster x={x0}..{x1}, y={y0}..{y1}")
    for label, img in (("vorher ", before), ("nachher", after)):
        w = img[y0:y1, x0:x1]
        print(f"  {label}: R-max(G,B)>40 = {int(red_mask(w).sum())}, "
              f"R>120/G<70/B<70 = {int(strict_mask(w).sum())}, "
              f"Pixel = {w.shape[0] * w.shape[1]}")
        for tlabel, bg in (("0025_banjo", wrong), ("bg_0025", right)):
            p = bg_patch(bg, sd_x, sd_y, x0, x1, y0, y1)
            err = np.abs(w - p)
            print(f"    vs {tlabel:10s}: MAD={err.mean():7.2f}, "
                  f"Anteil >10 = {100 * (err.mean(axis=2) > 10).mean():6.1f}%")


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def regression(hd_dir, extract_dir):
    names = os.listdir(hd_dir)
    rows = []
    for name in names:
        match = re.match(r"^bg_(\d+)\.png$", name, re.IGNORECASE)
        if not match:
            continue
        room = int(match.group(1))
        named = [n for n in names if re.match(rf"^{room:04d}_", n)]
        if not named:
            continue
        named = named[0]
        old = named if names.index(named) > names.index(name) else name
        extract = extract_dir / f"{room:04d}_bg.png"
        mad = None
        if extract.exists():
            image = Image.open(hd_dir / name).convert("RGB")
            reference = Image.open(extract).convert("RGB")
            if image.size != reference.size:
                image = image.resize(reference.size, Image.BOX)
            mad = float(np.abs(np.asarray(image).astype(np.int16)
                               - np.asarray(reference).astype(np.int16)).mean())
        rows.append((room, old, name, sha256(hd_dir / old) == sha256(hd_dir / name), mad))
    rows.sort()
    print("\n=== Raeume mit beiden Dateimustern (readdir-Reihenfolge)")
    print("Raum  vorher (readdir)       nachher          bytegleich  MAD8")
    for room, old, new, equal, mad in rows:
        mad_text = "n/a" if mad is None else f"{mad:6.2f}"
        print(f"{room:04d}  {old:21s} {new:14s} {str(equal):5s}      {mad_text}")
    changed = [r for r in rows if r[1] != r[2]]
    differing = [r for r in rows if not r[3]]
    print(f"\nRaeume gesamt: {len(rows)}, Auswahlwechsel nach readdir: {len(changed)}, "
          f"davon inhaltlich verschieden: {len(differing)}")
    print("Auswahlwechsel:", ", ".join(f"{r[0]:04d}" for r in changed))
    print("Inhaltlich verschieden:", ", ".join(f"{r[0]:04d}" for r in differing))


def write_comparison(path, before, after, sd_x, sd_y, face):
    x0, x1, y0, y1 = 1120, 1280, 80, 320
    zoom = 3
    crop_before = Image.fromarray(before[y0:y1, x0:x1].astype(np.uint8))
    crop_after = Image.fromarray(after[y0:y1, x0:x1].astype(np.uint8))
    crop_before = crop_before.resize((crop_before.width * zoom, crop_before.height * zoom),
                                     Image.NEAREST)
    crop_after = crop_after.resize((crop_after.width * zoom, crop_after.height * zoom),
                                   Image.NEAREST)
    gap, header = 16, 46
    out = Image.new("RGB", (crop_before.width * 2 + gap * 3,
                            crop_before.height + header + gap), (245, 245, 245))
    out.paste(crop_before, (gap, header))
    out.paste(crop_after, (gap * 2 + crop_before.width, header))
    draw = ImageDraw.Draw(out)
    draw.text((gap, 6),
              f"#31 Raum 25, Bildschirm x={x0 // 2}..{x1 // 2}, y={y0 // 2}..{y1 // 2} "
              f"(h-Dump x={x0}..{x1}, y={y0}..{y1}), NEAREST {zoom}x",
              fill=(0, 0, 0))
    draw.text((gap, 24), "VORHER: 0025_banjo.png (Raum 60)", fill=(120, 0, 0))
    draw.text((gap * 2 + crop_before.width, 24), "NACHHER: bg_0025.png (Raum 25)",
              fill=(0, 80, 0))
    if face is not None:
        area, fx0, fx1, fy0, fy1 = face
        for offset in (0, gap * 2 + crop_before.width):
            draw.rectangle([offset + (fx0 - x0) * zoom, header + (fy0 - y0) * zoom,
                            offset + (fx1 - x0 + 1) * zoom, header + (fy1 - y0 + 1) * zoom],
                           outline=(255, 0, 0), width=2)
        draw.text((gap, out.height - 14),
                  f"rot umrandet: Kopftuch-Cluster h x={fx0}..{fx1}, y={fy0}..{fy1} "
                  f"({area} h-Pixel)", fill=(120, 0, 0))
    out.save(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--before", default=str(ROOT / "reports/konform/issue31/before_room25"))
    parser.add_argument("--after", default=str(ROOT / "reports/konform/issue31/after_room25"))
    parser.add_argument("--hd", default="/opt/data/local/comi-hd-repo/hd/backgrounds")
    parser.add_argument("--extract", default="/opt/data/projects/comi-hd/work/extract-full/backgrounds")
    parser.add_argument("--bild")
    args = parser.parse_args()

    before_dir = Path(args.before)
    after_dir = Path(args.after)
    before = load_ppm(before_dir / "h00000.ppm")
    after = load_ppm(after_dir / "h00000.ppm")
    sd_x, sd_y = camera(before_dir)
    hd_dir = Path(args.hd)
    wrong = load_png(hd_dir / "0025_banjo.png")
    right = load_png(hd_dir / "bg_0025.png")

    region_stats("A Literales h-Fenster aus dem Commit", (560, 640, 40, 160),
                 before, after, wrong, right, sd_x, sd_y)
    region_stats("B Richtiges Bildschirmfenster (x/2, y/2)", (1120, 1280, 80, 320),
                 before, after, wrong, right, sd_x, sd_y)

    window = before[80:320, 1120:1280]
    face = largest_component(red_mask(window), 1120, 80)
    print(f"\n=== C Groesster roter Zusammenhang im Bildschirmfenster: "
          f"h x={face[1]}..{face[2]}, y={face[3]}..{face[4]}, {face[0]} h-Pixel")
    region_stats("C Kopftuch-Bounding-Box", (face[1], face[2] + 1, face[3], face[4] + 1),
                 before, after, wrong, right, sd_x, sd_y)

    regression(hd_dir, Path(args.extract))
    if args.bild:
        write_comparison(args.bild, before, after, sd_x, sd_y, face)
        print(f"\nBild geschrieben: {args.bild}")


if __name__ == "__main__":
    main()
