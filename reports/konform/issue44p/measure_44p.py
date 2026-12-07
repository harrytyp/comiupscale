#!/usr/bin/env python3
"""Measure candidate vs production for Issue 44p and build vergleich.png."""
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / "reports" / "konform" / "issue44p"
SRC = BASE / "work" / "LFLF_0016_AKOS_0089_aframe_2.png"
CAND = BASE / "candidate" / "LFLF_0016_AKOS_0089_aframe_2.png"
PROD = ROOT / "hd" / "costumes" / "LFLF_0016_AKOS_0089_aframe_2.png"
OUT = BASE / "vergleich.png"


def load(path):
    return np.array(Image.open(path).convert("RGBA"))


def mean_diff(a, b, mask):
    return float(np.abs(a.astype(np.int16) - b.astype(np.int16))[mask].mean())


def uniform_blocks(rgba):
    h, w = rgba.shape[:2]
    b = rgba.reshape(h // 4, 4, w // 4, 4, 4)
    return (b.max(axis=(1, 3)) == b.min(axis=(1, 3))).all(axis=2)


def checker(w, h, size=12):
    yy, xx = np.mgrid[0:h, 0:w]
    board = (((yy // size) + (xx // size)) % 2) * 40 + 175
    return np.dstack([board, board, board]).astype(np.uint8)


def panel(rgba, crop, zoom=2, label=""):
    y0, y1 = crop
    img = rgba[y0:y1]
    bg = checker(img.shape[1], img.shape[0])
    a = img[:, :, 3:4].astype(np.float32) / 255.0
    comp = (img[:, :, :3].astype(np.float32) * a + bg.astype(np.float32) * (1 - a))
    comp = np.clip(comp, 0, 255).astype(np.uint8)
    pil = Image.fromarray(comp, "RGB").resize(
        (comp.shape[1] * zoom, comp.shape[0] * zoom), Image.NEAREST
    )
    return pil, label


def main():
    src = load(SRC)
    cand = load(CAND)
    prod = load(PROD)
    h, w = src.shape[:2]
    if cand.shape != (h * 4, w * 4, 4) or prod.shape != cand.shape:
        raise SystemExit("Groessen passen nicht")

    src4 = cv2.resize(src[:, :, :3], (w * 4, h * 4), interpolation=cv2.INTER_NEAREST)
    expected_alpha = cv2.resize(src[:, :, 3], (w * 4, h * 4), interpolation=cv2.INTER_NEAREST)

    cand_opaque = cand[:, :, 3] == 255
    prod_opaque = prod[:, :, 3] == 255
    both = cand_opaque & prod_opaque

    ub_prod = uniform_blocks(prod)
    ub_cand = uniform_blocks(cand)

    metrics = {
        "source_size": [w, h],
        "candidate_size": [int(cand.shape[1]), int(cand.shape[0])],
        "alpha_bitgleich": bool(np.array_equal(cand[:, :, 3], expected_alpha)),
        "candidate_alpha_values": [int(v) for v in np.unique(cand[:, :, 3])],
        "candidate_opaque": int(cand_opaque.sum()),
        "production_opaque": int(prod_opaque.sum()),
        "source_opaque": int((src[:, :, 3] > 0).sum()),
        "production_alpha_values": int(len(np.unique(prod[:, :, 3]))),
        "mean_rgb_diff_cand_prod_opaque_both": mean_diff(cand[:, :, :3], prod[:, :, :3], both),
        "mean_rgb_diff_cand_src4_cand_opaque": mean_diff(cand[:, :, :3], src4, cand_opaque),
        "mean_rgb_diff_prod_src4_cand_opaque": mean_diff(prod[:, :, :3], src4, cand_opaque),
        "uniform_blocks_prod": int(ub_prod.sum()),
        "uniform_blocks_cand": int(ub_cand.sum()),
        "blocks_total": int(ub_prod.size),
    }
    (BASE / "work" / "metrics.json").write_text(json.dumps(metrics, indent=2))
    print(json.dumps(metrics, indent=2))

    crops = [((0, 280), "Kopf"), ((220, 480), "Bart")]  # HD-Koordinaten = 4x Quelle
    try:
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20
        )
        small = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16
        )
    except OSError:
        font = ImageFont.load_default()
        small = font

    panels = []
    for crop, title in crops:
        p_before, _ = panel(prod, crop)
        p_after, _ = panel(cand, crop)
        panels.append((title, p_before, p_after))

    margin = 20
    label_h = 56
    col_gap = 24
    width = margin * 2 + panels[0][1].width + col_gap + panels[0][2].width
    heights = [40]
    for _, b, _a in panels:
        heights.append(label_h + b.height + 18)
    height = sum(heights) + margin
    canvas = Image.new("RGB", (width, height), (245, 245, 245))
    draw = ImageDraw.Draw(canvas)
    draw.text((margin, 8), "Issue 44p: Pirat Kostuem 0089 Cel 2, 2x NEAREST", fill=(20, 20, 20), font=font)

    y = heights[0]
    for title, before, after in panels:
        draw.text((margin, y), f"{title}: Vorher Produktion (404x480)", fill=(20, 20, 20), font=small)
        draw.text((margin + before.width + col_gap, y),
                  f"{title}: Nachher RealESRGAN anime_6B (404x480)", fill=(20, 20, 20), font=small)
        canvas.paste(before, (margin, y + label_h - 12))
        canvas.paste(after, (margin + before.width + col_gap, y + label_h - 12))
        y += label_h + before.height + 18

    canvas.save(OUT)
    print("vergleich:", OUT, canvas.size)


if __name__ == "__main__":
    main()
