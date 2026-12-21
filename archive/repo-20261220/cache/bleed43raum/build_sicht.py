#!/usr/bin/env python3
"""Sicht-HTML Raum 9: je Objekt Pack (aus) vs Bleed (an) auf Schwarz,
Originalgroesse, plus Kantenausschnitt 4x NEAREST (Ramrod/Tuer).
Vorlage: cache/scratch/bleed43c/build_sicht_html.py (autopilot/sicht_html.py
existiert im Repo nicht, s. Bericht). Bilder base64 eingebettet.
"""
import base64
import io
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
BLEED = ROOT / "cache/scratch/bleed43raum/raum/assets/upscaled/objects_bleed"
OUT = ROOT / "reports/konform/bleed43/sicht_raum9.html"
NAMES = [
    "0009_ramrod-object_0000.png",
    "0009_cannon-treasure-door_0000.png",
    "0009_hook-object_0000.png",
    "0009_cannon-door-keyhole_0000.png",
]
ZOOM = 4
CROP_W, CROP_H = 96, 72


def b64(img):
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


def on_black(path):
    rgba = np.array(Image.open(path).convert("RGBA"))
    a = rgba[:, :, 3:4].astype(np.float32) / 255.0
    return Image.fromarray((rgba[:, :, :3].astype(np.float32) * a).astype(np.uint8)), rgba


def edge_crop(rgb, alpha):
    rgb = np.array(rgb)
    rgb_a = rgb.astype(int)
    dist = np.sqrt(((rgb_a - np.array([107, 199, 27])) ** 2).sum(2))
    edge = np.zeros(alpha.shape, bool)
    vis = alpha >= 128
    edge[1:-1, 1:-1] = vis[1:-1, 1:-1] & (~vis[:-2, 1:-1] | ~vis[2:, 1:-1]
                                          | ~vis[1:-1, :-2] | ~vis[1:-1, 2:])
    ys, xs = np.nonzero(edge & (dist <= 80))
    if len(xs) == 0:
        ys, xs = np.nonzero(edge)
    cx, cy = int(np.median(xs)), int(np.median(ys))
    x0 = max(0, min(rgb.shape[1] - CROP_W, cx - CROP_W // 2))
    y0 = max(0, min(rgb.shape[0] - CROP_H, cy - CROP_H // 2))
    crop = Image.fromarray(rgb[y0:y0 + CROP_H, x0:x0 + CROP_W])
    return crop.resize((CROP_W * ZOOM, CROP_H * ZOOM), Image.NEAREST)


parts = ["<!DOCTYPE html><html><head><meta charset='utf-8'>"
         "<title>#43 Raum 9 edge=bleed</title><style>"
         "body{background:#111;color:#ddd;font-family:sans-serif}"
         "h1{font-size:20px}h2{font-size:16px}.pair{display:flex;gap:12px;flex-wrap:wrap}"
         "figure{margin:0}figcaption{font-size:13px;margin:4px 0}</style></head><body>",
         "<h1>#43 Raum 9: Pack (aus) vs edge=bleed (an), auf Schwarz</h1>"]
for name in NAMES:
    pack_rgb, pack_rgba = on_black(ROOT / "hd/objects" / name)
    bleed_rgb, _ = on_black(BLEED / name)
    parts.append(f"<h2>{name}</h2><div class='pair'>"
                 f"<figure><figcaption>aus (Pack hd/objects)</figcaption>"
                 f"<img src='data:image/png;base64,{b64(pack_rgb)}'></figure>"
                 f"<figure><figcaption>an (edge=bleed)</figcaption>"
                 f"<img src='data:image/png;base64,{b64(bleed_rgb)}'></figure></div>")
    if name in ("0009_ramrod-object_0000.png", "0009_cannon-treasure-door_0000.png"):
        parts.append("<div class='pair'>"
                     f"<figure><figcaption>Kante aus, 4x NEAREST</figcaption>"
                     f"<img src='data:image/png;base64,{b64(edge_crop(pack_rgb, pack_rgba[:, :, 3]))}'></figure>"
                     f"<figure><figcaption>Kante an, 4x NEAREST</figcaption>"
                     f"<img src='data:image/png;base64,{b64(edge_crop(bleed_rgb, pack_rgba[:, :, 3]))}'></figure></div>")
parts.append("</body></html>")
OUT.write_text("\n".join(parts))
print("WROTE", OUT, OUT.stat().st_size, "bytes")
