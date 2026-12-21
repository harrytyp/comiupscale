#!/usr/bin/env python3
"""Bleed43 A/B: same 1x source, bleed output (from run_bleed.py) vs filter.

Filter side mirrors the existing alpha-fixup path (step_alpha /
scripts/add_object_alpha_v5.py): plain ESRGAN upscale of the raw 1x RGB
(no flood fill, no keyfill) with a BILINEAR-resized 1x alpha mask.
Bleed side is the fresh step_alpha_bleed output (flood-filled RGB,
alpha carried from the HD reference, hard binary).
Metrics per file:
  semi            pixels with 0 < a < 255
  colour_a0       pixels with a == 0 and any RGB > 0
  keycolour_a0    subset of colour_a0 within distance 20 of the key
                  colour (107,199,27) -- the green the bleed removes
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
SCRATCH = ROOT / "cache" / "scratch" / "bleed43"
REPORT = ROOT / "reports" / "konform" / "bleed43"
NAME = "0015_town-pitcher-object_0000.png"
MODEL = "/opt/data/local/comi-hd-repo/models/RealESRGAN_x4plus_anime_6B.pth"
KEY = np.array([107, 199, 27], dtype=int)

os.environ["COMI_MODEL_PATH"] = MODEL
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

REPORT.mkdir(parents=True, exist_ok=True)

bleed_path = SCRATCH / "assets" / "upscaled" / "objects_bleed" / NAME
assert bleed_path.is_file(), bleed_path

# ---- filter side ----
from setup_wizard import alpha_bleed

esrgan = alpha_bleed._load_esrgan()
src_im = Image.open(SCRATCH / "assets" / "extracted" / "COMI" / "IMAGES" / "objects" / NAME)
rgb1x = np.array(src_im.convert("RGB"))
ref = np.array(Image.open(ROOT / "hd" / "objects" / NAME).convert("RGBA"))
oh, ow = ref.shape[:2]

rgb4 = np.clip(esrgan.upscale_bgr(rgb1x[:, :, ::-1].copy()), 0, 255).astype(np.uint8)
assert rgb4.shape[:2] == (oh, ow), (rgb4.shape, (oh, ow))

mask1x = alpha_bleed.key_alpha(src_im)  # 255 visible / 0 transparent
alpha_filter = np.array(
    Image.fromarray(mask1x).resize((ow, oh), Image.BILINEAR))
rgba_filter = np.dstack([rgb4, alpha_filter]).astype(np.uint8)

filter_dir = SCRATCH / "filter"
filter_dir.mkdir(parents=True, exist_ok=True)
filter_path = filter_dir / NAME
Image.fromarray(rgba_filter, "RGBA").save(filter_path, optimize=True)
print("filter written:", filter_path)

def metrics(path):
    a = np.array(Image.open(path).convert("RGBA"))
    alpha = a[:, :, 3]
    rgb = a[:, :, :3].astype(int)
    semi = int(((alpha > 0) & (alpha < 255)).sum())
    a0 = alpha == 0
    colour_a0 = int((a0 & (rgb.any(axis=2))).sum())
    dist = np.sqrt(((rgb - KEY) ** 2).sum(axis=2))
    key_a0 = int((a0 & (dist <= 20)).sum())
    green_a0 = int((a0 & (rgb[:, :, 1] > rgb[:, :, 0] + 40)
                    & (rgb[:, :, 1] > rgb[:, :, 2] + 40)).sum())
    return {"file": str(path), "size": list(a.shape[1::-1]),
            "semi_0_lt_a_lt_255": semi, "colour_under_a0_nonblack": colour_a0,
            "keycolour_under_a0_dist20": key_a0,
            "green_dominant_under_a0": green_a0,
            "alpha0_total": int(a0.sum()), "alpha255_total": int((alpha == 255).sum())}

m_bleed = metrics(bleed_path)
m_filter = metrics(filter_path)
payload = {"object": NAME, "key_colour_rgb": KEY.tolist(),
           "bleed": m_bleed, "filter": m_filter}
(SCRATCH / "ab_metrics.json").write_text(json.dumps(payload, indent=2))
print(json.dumps(payload, indent=2))

# ---- crops on mid-grey so transparent edge is visible ----
def composite(path):
    rgba = Image.open(path).convert("RGBA")
    bg = Image.new("RGBA", rgba.size, (128, 128, 128, 255))
    return Image.alpha_composite(bg, rgba).convert("RGB")

for label, path in (("bleed", bleed_path), ("filter", filter_path)):
    comp = composite(path)
    rgba = np.array(Image.open(path).convert("RGBA"))
    ys, xs = np.nonzero(rgba[:, :, 3] >= 128)
    x0 = max(0, int(xs.min()) - 16); y0 = max(0, int(ys.min()) - 16)
    crop = comp.crop((x0, y0, min(ow, x0 + 80), min(oh, y0 + 80)))
    crop = crop.resize((crop.width * 4, crop.height * 4), Image.NEAREST)
    out = REPORT / ("crop_%s.png" % label)
    crop.save(out)
    print("crop:", out, "box=", (x0, y0, x0 + 80, y0 + 80))
    # full-size composited copies for inspection
    full = REPORT / ("full_%s.png" % label)
    comp.save(full)
print("AB_OK")
