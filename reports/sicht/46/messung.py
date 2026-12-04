#!/usr/bin/env python3
"""Sichtpaar Raum 25 aus einem Lauf: gleicher Index h/r aus hd_seq.

Aufruf:
  /opt/data/local/comi-hd-repo/venv/bin/python reports/sicht/46/messung.py
"""
import glob
from pathlib import Path

import numpy as np
from PIL import Image

SEQ = Path("/opt/data/projects/comi-hd/work/dumps/hd_seq")
OUT = Path(__file__).resolve().parent


def best_korr(hi, ri):
    spanne = hi.width - int(ri.width * (hi.width / 640.0))
    if spanne <= 0:
        return float(np.corrcoef(np.asarray(ri.resize(hi.size, Image.LANCZOS), dtype=float).ravel(),
                                 np.asarray(hi, dtype=float).ravel())[0, 1]), 0
    breite = int(ri.width * (hi.width / 640.0))
    beste = (-1.0, 0)
    for x0 in range(0, spanne + 1, 8):
        hc = hi.crop((x0, 0, x0 + breite, hi.height)).resize(ri.size, Image.LANCZOS)
        k = float(np.corrcoef(np.asarray(hc, dtype=float).ravel(),
                              np.asarray(ri, dtype=float).ravel())[0, 1])
        if k > beste[0]:
            beste = (k, x0)
    return beste


hs = sorted(glob.glob(str(SEQ / "h*.ppm")))
rs = sorted(glob.glob(str(SEQ / "r*.ppm")))
assert len(hs) == len(rs) and hs, (len(hs), len(rs))

beste = (-2.0, None, None, 0)
for h, r in zip(hs, rs):
    hi = Image.open(h).convert("L")
    ri = Image.open(r).convert("L")
    k, x0 = best_korr(hi, ri)
    if k > beste[0]:
        beste = (k, h, r, x0)

korr, hpfad, rpfad, x0 = beste
x0 = 0  # gleiches Fenster: r beginnt bei cam sdX, h-Komposit beginnt ebenfalls dort
h = Image.open(hpfad).convert("RGB")
r = Image.open(rpfad).convert("RGB")
breite = int(r.width * (h.width / 640.0))
h_crop = h.crop((x0, 0, x0 + breite, h.height))
korr = float(np.corrcoef(np.asarray(h_crop.convert("L"), dtype=float).ravel(),
                         np.asarray(r.convert("L").resize(h_crop.size, Image.LANCZOS), dtype=float).ravel())[0, 1])
r_s = r.resize(h_crop.size, Image.LANCZOS)

h_crop.save(OUT / "hd.png")
r_s.save(OUT / "8bit.png")
r.save(OUT / "8bit_nativ.png")

absdiff = np.abs(np.asarray(r_s).astype(int) - np.asarray(h_crop).astype(int))
d_sum = absdiff.sum(2)
d_mean_channel = float(absdiff.mean())
anteil_gt40 = float((d_sum > 40).mean())

(OUT / "messung.txt").write_text(
    f"basis={Path(hpfad).name}/{Path(rpfad).name}\n"
    f"cam_offset_x={x0}\n"
    f"korrelation={korr:.3f}\n"
    f"mittlere_rgb_differenz={d_mean_channel:.3f}\n"
    f"anteil_pixel_gt40={anteil_gt40:.4f}\n"
    f"abweichung_pixel_gt25_summe={int((d_sum > 25).sum())}\n"
    f"hd_mittel_rgb={np.asarray(h_crop).mean(axis=(0,1))[0]:.1f}/{np.asarray(h_crop).mean(axis=(0,1))[1]:.1f}/{np.asarray(h_crop).mean(axis=(0,1))[2]:.1f}\n"
    f"8bit_mittel_rgb={np.asarray(r_s).mean(axis=(0,1))[0]:.1f}/{np.asarray(r_s).mean(axis=(0,1))[1]:.1f}/{np.asarray(r_s).mean(axis=(0,1))[2]:.1f}\n"
    f"bildgroesse={h_crop.width}x{h_crop.height}\n"
)
print(f"Paar {Path(hpfad).name}/{Path(rpfad).name} Korrelation {korr:.3f} "
      f"offset={x0} mittlere_rgb={d_mean_channel:.3f} anteil>40={anteil_gt40:.4f}")
