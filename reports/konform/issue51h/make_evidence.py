#!/usr/bin/env python3
# Kleiner Bildbeleg zu BEFUND_51h: die alte Problemflaeche (608,455)-(736,591)
# in drei Fassungen nebeneinander. Keine Assets veraendert, keine PPMs.
import os
import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
F51F = os.path.normpath(os.path.join(BASE, "..", "issue51f"))
DUMPS = os.path.join(F51F, "dumps")
ASSET = os.path.join(F51F, "run", "hd", "costumes", "LFLF_0013_AKOS_0063_aframe_67.png")
FIX = (608, 455, 736, 591)
# Cel 67: hd=(44,548), blit=2516x1288 -> Dump-Ursprung (22,274), Faktor 2 zum Asset.
ORIG = (22, 274)


def patch_dump(idx):
    im = Image.open(os.path.join(DUMPS, "h%05d.ppm" % idx)).convert("RGB")
    a = np.asarray(im)
    x0, y0, x1, y1 = FIX
    return Image.fromarray(a[y0:y1, x0:x1])


def patch_asset():
    im = Image.open(ASSET).convert("RGBA")
    a = np.asarray(im)
    x0, y0, x1, y1 = FIX
    ax0, ay0 = (x0 - ORIG[0]) * 2, (y0 - ORIG[1]) * 2
    ax1, ay1 = (x1 - ORIG[0]) * 2, (y1 - ORIG[1]) * 2
    crop = a[ay0:ay1, ax0:ax1]          # volle HD-Aufloesung, 256x272
    # wie der Dump: 2x2-Boxmittel
    crop = crop.reshape(136, 2, 128, 2, 4).transpose(0, 2, 1, 3, 4).mean(axis=(2, 3))
    rgb = np.clip(crop[..., :3], 0, 255).astype(np.uint8)
    alpha = crop[..., 3]
    # Transparente Punkte schwarz lassen, damit die Deckung sichtbar wird.
    rgb[alpha < 1] = 0
    return Image.fromarray(rgb)


def up(im, k=2):
    return im.resize((im.width * k, im.height * k), Image.NEAREST)


p67 = up(patch_dump(5))
p19 = up(patch_dump(6))
a67 = up(patch_asset())
W = p67.width * 3 + 8
out = Image.new("RGB", (W, p67.height), (255, 255, 255))
out.paste(p67, (0, 0))
out.paste(p19, (p67.width + 4, 0))
out.paste(a67, (2 * p67.width + 8, 0))
out.save(os.path.join(BASE, "evidence_patch.png"))
print("evidence_patch.png", out.size, "(links h00005 Cel67 | mitte h00006 Cel19 | rechts Cel67-Asset, transparent=schwarz)")
