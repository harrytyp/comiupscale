#!/usr/bin/env python3
"""Issue #61: 8-Bit-Rand hinter dem offenen Inventar messen.

Liest die offenen Inventar-Bilder (h/r) aus einem Lauf, vergleicht den
durchsichtigen Rand des HD-Bretts (obj 114) einmal gegen den HD-Hintergrund
und einmal gegen die 2x/4x-hochskalierte 8-Bit-Ebene.

Aufruf:
  python3 analyse_61.py <run-verzeichnis> [<run-verzeichnis> ...]
Ohne Argumente werden run26_before und run26_steps (VORHER/NACHHER) genommen.
"""
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw

RUN = os.path.dirname(os.path.abspath(__file__))
HD = "/opt/data/local/comi-hd-repo/scummvm/fork/hd"


def load_rgb(path):
    if not os.path.exists(path) and path.endswith(".ppm"):
        path = path[:-4] + ".png"
    return np.asarray(Image.open(path).convert("RGB")).astype(np.int16)


def open_index(run):
    txt = open(os.path.join(run, "summary.txt"), errors="replace").read()
    m = re.search(r"room26_open\s+idx=(\d+)", txt)
    if not m:
        raise SystemExit("room26_open idx nicht in %s/summary.txt" % run)
    return int(m.group(1))


def board_mask(hw):
    """Durchsichtiger Rand des HD-Bretts, auf die Bildgroesse hw gebracht."""
    b = np.asarray(Image.open(os.path.join(HD, "objects", "0003_inventory-bg-object_0000.png"))
                   .convert("RGBA"))
    dec = max(1, b.shape[1] // hw)
    alpha = b[::dec, ::dec, 3]
    return alpha >= 128, b[::dec, ::dec, :3].astype(np.int16), alpha.shape


def diff(x, y):
    return np.abs(x.astype(float) - y.astype(float)).max(axis=2)


REF_W, REF_H, SCALE = 1280, 960, 2


def measure(run):
    idx = open_index(run)
    hp = os.path.join(run, "dumps", "h%05d.ppm" % idx)
    if not os.path.exists(hp):
        hp = hp[:-4] + ".png"
    hi = Image.open(hp).convert("RGB")
    h = np.asarray(hi.resize((REF_W, REF_H), Image.BOX)).astype(np.int16)
    r = load_rgb(os.path.join(run, "dumps", "r%05d.ppm" % idx))
    bg = np.asarray(Image.open(os.path.join(HD, "backgrounds", "bg_0026.png"))
                    .convert("RGB").resize((REF_W, REF_H), Image.BILINEAR)).astype(np.int16)
    r2 = np.repeat(np.repeat(r, SCALE, 0), SCALE, 1)
    op, board, (H, W) = board_mask(REF_W)
    print("=== %s (h%05d, 8-Bit x%d, Rand %d px = %.2f%% des Bildes)"
          % (run, idx, SCALE, int((~op).sum()), 100.0 * (~op).sum() / (h.shape[0] * h.shape[1])))
    out = {}
    for name, m in (("Brett deckend", op), ("Brett-Rand", ~op)):
        db = diff(h[:H], bg[:H])[m]
        dr = diff(h[:H], r2[:H])[m]
        out[name] = (db.mean(), dr.mean())
        print("  %-14s n=%7d  vs_hd_bg=%6.2f  vs_8bit_x%d=%6.2f" %
              (name, int(m.sum()), db.mean(), SCALE, dr.mean()))
    m = ~op
    print("  Rand exakt wie 8-Bit (<=2): %.1f%%" % (100.0 * (diff(h, r2)[:H][m] <= 2).mean()))
    return h, r2, op, bg


def make_image(before, after, path):
    hb, _, op, _ = before
    ha, _, _, _ = after
    H = op.shape[0]
    x0, x1, y0, y1 = 0, 320, 760, 944
    zb = hb[y0:y1, x0:x1]
    za = ha[y0:y1, x0:x1]
    z = 3
    def zoom(a):
        return np.repeat(np.repeat(a, z, 0), z, 1)
    zb, za = zoom(zb), zoom(za)
    pad, label = 8, 26
    W = zb.shape[1]
    canvas = Image.new("RGB", (2 * W + 3 * pad, zb.shape[0] + label + 2 * pad), (24, 24, 24))
    canvas.paste(Image.fromarray(zb.astype(np.uint8)), (pad, label + pad))
    canvas.paste(Image.fromarray(za.astype(np.uint8)), (2 * pad + W, label + pad))
    d = ImageDraw.Draw(canvas)
    d.text((pad, 6), "VORHER: 8-Bit-Rand (unscharf)", fill=(255, 255, 255))
    d.text((2 * pad + W, 6), "NACHHER: HD-Hintergrund", fill=(255, 255, 255))
    canvas.save(path)
    print("Bild:", path)


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        args = [os.path.join(RUN, "run26_before"), os.path.join(RUN, "run26_steps")]
    res = [measure(a) for a in args]
    if len(res) >= 2:
        make_image(res[0], res[-1], os.path.join(RUN, "BILD_61_vorher_nachher.png"))
