#!/usr/bin/env python3
"""Issue #55g: Pixelvergleich Coin (vor Brett) gegen Coin+Brett (nach Brett).

Liest die mit HD_DUMP_STEPS/HD_DUMP_FULL erzeugten Zwischenstaende 5_vor_brett
(nach Step 2.6/2.6b, vor Step 2.6c) und 6_nach_brett (nach Step 2.6c/2.6d) des
identischen Frames F=750 sowie die 8-Bit-Referenzbilder mit/ohne Coin.
"""
import numpy as np
from PIL import Image
import os
import json

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = HERE


def load(name):
    img = Image.open(os.path.join(HERE, name)).convert("RGB")
    return np.asarray(img)


def diff_stats(a, b, box=None):
    d = np.any(a != b, axis=2)
    if box:
        x0, y0, x1, y1 = box
        sub = d[y0:y1, x0:x1]
        n = int(sub.sum())
        return n, (x1 - x0) * (y1 - y0)
    ys, xs = np.nonzero(d)
    if len(xs) == 0:
        return 0, None
    return int(len(xs)), (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)


def save_crop(src, box, name, zoom=1):
    x0, y0, x1, y1 = box
    crop = src.crop((x0, y0, x1, y1))
    if zoom != 1:
        crop = crop.resize((crop.width * zoom, crop.height * zoom), Image.NEAREST)
    crop.save(os.path.join(HERE, name))


def main():
    s5 = load("step_5_vor_brett_F750.ppm")
    s6 = load("step_6_nach_brett_F750.ppm")
    s3 = load("step_3_objekte_F750.ppm")

    # Coin-Hauptflaeche aus dem F750-Log: actor=50 costume=1 cel=63 hd=(1520,276) 464x472.
    coin_box = (1520, 276, 1520 + 464, 276 + 472)
    # Erweiterte Huelle inkl. der zweiten Limb-Zeichnung (bis x=2070, y~938).
    coin_union = (1520, 276, 2070, 938)

    res = {}
    n, bbox = diff_stats(s5, s6)
    res["step5_vs_step6_total"] = n
    res["step5_vs_step6_bbox"] = bbox
    res["step5_vs_step6_coinbox"] = diff_stats(s5, s6, coin_box)
    res["step5_vs_step6_coinunion"] = diff_stats(s5, s6, coin_union)

    # Coin-Nachweis in Step 5: Kostuem (Step 2.6) gegen Objekte (Step 3_objekte).
    res["step3_vs_step5_coinbox"] = diff_stats(s3, s5, coin_box)
    res["step3_vs_step5_total"] = diff_stats(s3, s5)[0]
    # Nach Brett: gleicher Vergleich; Coin darf dort nicht mehr auftauchen.
    res["step3_vs_step6_coinbox"] = diff_stats(s3, s6, coin_box)
    res["step3_vs_step6_total"] = diff_stats(s3, s6)[0]

    # 8-Bit-Gegenprobe: Coin+Brett gegen Brett ohne Coin, gleicher Frame F=750.
    b8coin = load("hd_ref_coinboard_F750.ppm")
    b8board = load("hd_ref_boardonly_F750.ppm")
    # Spielkoordinaten = HD/4.
    cbox8 = tuple(v // 4 for v in coin_box)
    cunion8 = tuple(v // 4 for v in coin_union)
    res["8bit_coin_vs_boardonly_total"] = diff_stats(b8coin, b8board)[0]
    res["8bit_coin_vs_boardonly_bbox"] = diff_stats(b8coin, b8board)[1]
    res["8bit_coin_vs_boardonly_coinbox"] = diff_stats(b8coin, b8board, cbox8)
    res["8bit_coin_vs_boardonly_coinunion"] = diff_stats(b8coin, b8board, cunion8)

    # Crops (VORHER = vor Brett, NACHHER = nach Brett), NEAREST 2x.
    box = (coin_union[0] - 40, coin_union[1] - 40, coin_union[2] + 40, coin_union[3] + 40)
    box = (max(0, box[0]), max(0, box[1]), min(s5.shape[1], box[2]), min(s5.shape[0], box[3]))
    save_crop(Image.fromarray(s5), box, "crop_coin_vor_brett_F750.png", 1)
    save_crop(Image.fromarray(s6), box, "crop_coin_nach_brett_F750.png", 1)
    save_crop(Image.fromarray(s3), box, "crop_coin_objekte_vor_kostuem_F750.png", 1)
    save_crop(Image.fromarray(b8coin), cunion8, "crop_8bit_coinboard_F750.png", 8)
    save_crop(Image.fromarray(b8board), cunion8, "crop_8bit_boardonly_F750.png", 8)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
