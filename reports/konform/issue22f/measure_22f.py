#!/usr/bin/env python3
"""Issue #22f: measure RGB means for skin, clothing, background and magenta pixels.

Input pair: room 9 frame 95 (h00010/r00010) from a save-run with actors.
Background reference: room 9 frame without actors from the boot-param run
(reports/sicht/22f/hd.png and 8bit_nativ.png).
"""
import json
import os

import numpy as np
from PIL import Image

BASE = "/opt/data/worktrees/comi-c"
OUT = os.path.join(BASE, "reports/konform/issue22f")
HDP = os.path.join(OUT, "raum9_h00010_hd.ppm")
R8P = os.path.join(OUT, "raum9_h00010_8bit.ppm")
HBG = os.path.join(BASE, "reports/sicht/22f/hd.png")
RBG = os.path.join(BASE, "reports/sicht/22f/8bit_nativ.png")


def rgb(path):
    return np.asarray(Image.open(path).convert("RGB")).astype(np.int32)


def mean(a, m):
    if not m.any():
        return [0.0, 0.0, 0.0], 0
    v = a[m].mean(0)
    return [round(float(x), 3) for x in v], int(m.sum())


def magenta(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return int(((r > 200) & (b > 200) & (g < 100)).sum())


def magenta_wide(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return int(((r > 150) & (b > 150) & (g < 100)).sum())


def main():
    hd = rgb(HDP)
    r8 = rgb(R8P)
    hd_bg = rgb(HBG)
    r8_bg = rgb(RBG)

    fig = np.abs(r8 - r8_bg).max(2) > 25
    r, g, b = r8[..., 0], r8[..., 1], r8[..., 2]
    skin = fig & (r >= 170) & (g >= 90) & (b >= 40) & (r > g) & (g > b) & ((r - b) >= 55)
    cloth = fig & ~skin
    bg = ~fig

    # Native 8-bit masks to the 1280x960 HD frame, nearest so no new colours appear.
    def up(m):
        return np.asarray(Image.fromarray(m.astype(np.uint8) * 255).resize(
            (hd.shape[1], hd.shape[0]), Image.NEAREST)) > 127

    masks = {"haut": up(skin), "kleidung": up(cloth), "hintergrund": up(bg)}
    out = {"frame": "h00010/r00010 (F=95, Raum 9)", "regions": {}, "magenta": {}}
    for name, m in masks.items():
        hm, hn = mean(hd, m)
        rm, rn = mean(r8, up(m) if False else np.asarray(
            Image.fromarray(m.astype(np.uint8) * 255).resize(
                (r8.shape[1], r8.shape[0]), Image.NEAREST)) > 127)
        ratio = [round(hm[i] / rm[i], 4) if rm[i] else None for i in range(3)]
        out["regions"][name] = {"hd": hm, "r8": rm, "ratio_hd_r8": ratio,
                                "hd_pixels": hn, "r8_pixels": rn}

    out["magenta"]["hd_with_figures"] = magenta(hd)
    out["magenta"]["r8_with_figures"] = magenta(r8)
    out["magenta"]["hd_with_figures_wide"] = magenta_wide(hd)
    out["magenta"]["r8_with_figures_wide"] = magenta_wide(r8)
    out["magenta"]["hd_without_figures"] = magenta(hd_bg)
    out["magenta"]["r8_without_figures"] = magenta(r8_bg)
    out["magenta"]["hd_without_figures_wide"] = magenta_wide(hd_bg)
    out["magenta"]["r8_without_figures_wide"] = magenta_wide(r8_bg)
    out["magenta"]["figure_pixels_8bit"] = int(fig.sum())

    # Per-actor boxes from hd_state F=90 (HD coordinates / 2 for the 1280x960 composite).
    boxes = [
        ("actor12", 16, 876, 1168, 644),
        ("actor3", 92, 1240, 648, 336),
        ("actor11", 920, 912, 60, 380),
        ("actor2", 1092, 1156, 392, 472),
        ("actor1", 1856, 920, 332, 856),
        ("actor1b", 1944, 692, 152, 260),
    ]
    actors = {}
    for name, x, y, w, h in boxes:
        x0, y0, x1, y1 = x // 2, y // 2, (x + w) // 2, (y + h) // 2
        x0, y0 = max(0, x0), max(0, y0)
        x1, y1 = min(hd.shape[1], x1), min(hd.shape[0], y1)
        box = np.zeros(fig.shape, bool)
        box[y0 // 2:y1 // 2, x0 // 2:x1 // 2] = True
        for part, pm in (("haut", skin), ("kleidung", cloth)):
            m8 = box & pm
            if not m8.any():
                continue
            hm, hn = mean(hd, up(m8))
            rm, rn = mean(r8, m8)
            actors.setdefault(name, {})[part] = {
                "hd": hm, "r8": rm,
                "ratio_hd_r8": [round(hm[i] / rm[i], 4) if rm[i] else None for i in range(3)],
                "r8_pixels": rn,
            }
    out["actors"] = actors

    with open(os.path.join(OUT, "messung_22f.json"), "w") as fh:
        json.dump(out, fh, indent=2, ensure_ascii=False)

    with open(os.path.join(OUT, "messung_22f.csv"), "w") as fh:
        fh.write("region,hd_r,hd_g,hd_b,r8_r,r8_g,r8_b,ratio_r,ratio_g,ratio_b,hd_pixels,r8_pixels\n")
        for name in ("haut", "kleidung", "hintergrund"):
            v = out["regions"][name]
            fh.write("%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%d,%d\n" % (
                name, *v["hd"], *v["r8"], *v["ratio_hd_r8"], v["hd_pixels"], v["r8_pixels"]))

    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
