#!/usr/bin/env python3
"""Sichtpaar fuer einen festen Frame bauen (wie sicht.sh/measure_board).

Aufruf: build_pair.py <seq_dir> <hNNNNN> <out_dir> [extra messung-zeilen...]
Schreibt hd.png, 8bit.png (r LANCZOS auf h), 8bit_nativ.png, diff.png,
messung.txt (basis/korrelation/abweichung_pixel/diff_share), ausrichtung.txt.
Diff = Summe |dRGB| > 25.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

seq, frame, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
hp, rp = seq / f"{frame}.ppm", seq / ("r" + frame[1:] + ".ppm")
h = Image.open(hp).convert("RGB")
r = Image.open(rp).convert("RGB")
r_s = r.resize(h.size, Image.LANCZOS)
korr = float(np.corrcoef(np.asarray(r_s.convert("L"), float).ravel(),
                         np.asarray(h.convert("L"), float).ravel())[0, 1])
d = np.abs(np.asarray(r_s).astype(int) - np.asarray(h).astype(int)).sum(2)
m = d > 25
h.save(out / "hd.png")
r_s.save(out / "8bit.png")
r.save(out / "8bit_nativ.png")
rgb = np.zeros((*d.shape, 3), dtype=np.uint8)
rgb[m] = (255, 60, 60)
rgb[~m] = (np.asarray(h)[~m] * 0.25).astype(np.uint8)
Image.fromarray(rgb).save(out / "diff.png")
lines = [f"basis={hp.name}/{rp.name}", f"korrelation={korr:.3f}",
         f"abweichung_pixel={int(m.sum())}", f"diff_share={float(m.mean()):.6f}"]
lines += sys.argv[4:]
(out / "messung.txt").write_text("\n".join(lines) + "\n")
sicher = korr >= 0.75 and float(d.mean()) >= 2.0
(out / "ausrichtung.txt").write_text(
    ("sicher\n" if sicher else "unsicher\n")
    + f"gleicher Frame {hp.name}/{rp.name}, Korrelation {korr:.3f}, "
    + f"mittlere Differenz {float(d.mean()):.2f}\n")
print("\n".join(lines))
