#!/usr/bin/env python3
"""Issue #60: waehlt aus run_switch/dumps das Frame-Paar mit der groessten
HD-vs-8-Bit-Abweichung (nativ: r 640x480 auf h 1280x960 skaliert) und schreibt
8bit.png / hd.png / 8bit_nativ.png / diff.png nach reports/sicht/60/.
Aufruf: python3 measure_60_pair.py <dumpdir> <outdir>"""
import glob, os, sys
import numpy as np
from PIL import Image

d = sys.argv[1] if len(sys.argv) > 1 else "run_switch/dumps"
out = sys.argv[2] if len(sys.argv) > 2 else "../../sicht/60"
os.makedirs(out, exist_ok=True)

def corr(a, b):
    a = a.astype(np.float64).ravel(); b = b.astype(np.float64).ravel()
    a -= a.mean(); b -= b.mean()
    den = np.sqrt((a*a).sum() * (b*b).sum())
    return float((a*b).sum()/den) if den else 0.0

n = len(glob.glob(os.path.join(d, "h*.ppm")))
rows = []
for i in range(n):
    hp = os.path.join(d, "h%05d.ppm" % i); rp = os.path.join(d, "r%05d.ppm" % i)
    if not (os.path.exists(hp) and os.path.exists(rp)):
        continue
    hi = Image.open(hp).convert("RGB"); ri = Image.open(rp).convert("RGB")
    rs = ri.resize(hi.size, Image.LANCZOS)
    A = np.asarray(hi, dtype=np.int16); B = np.asarray(rs, dtype=np.int16)
    D = np.abs(A - B).sum(2)
    mae = float(np.abs(np.asarray(hi, dtype=np.float32) - np.asarray(rs, dtype=np.float32)).mean())
    pct = float((D > 25).mean() * 100)
    H, W = D.shape
    blk = D[:H//8*8, :W//8*8].reshape(H//8, 8, W//8, 8).mean(axis=(1, 3))
    by, bx = np.unravel_index(blk.argmax(), blk.shape)
    rows.append((i, mae, corr(np.asarray(hi), np.asarray(rs)), pct, float(blk.max()), bx*8, by*8))

max_mae = max(r[1] for r in rows)
# Plateau: alle Frames mit >= 99,5 % der Hoechstab-weichung. Innerhalb des Plateaus
# den fruehesten Frame nehmen -> das ist der erste Frame nach dem Raumwechsel (30->29),
# nicht ein beliebiger statischer Frame mitten im Raum.
plateau = [r for r in rows if r[1] >= max_mae * 0.995]
i, mae, c, pct, blkmax, bx, by = min(plateau, key=lambda r: r[0])
hp = os.path.join(d, "h%05d.ppm" % i); rp = os.path.join(d, "r%05d.ppm" % i)
hi = Image.open(hp).convert("RGB"); ri = Image.open(rp).convert("RGB")
rs = ri.resize(hi.size, Image.LANCZOS)
hi.save(os.path.join(out, "hd.png"))
rs.save(os.path.join(out, "8bit.png"))
ri.save(os.path.join(out, "8bit_nativ.png"))
D = np.abs(np.asarray(rs, dtype=np.int16) - np.asarray(hi, dtype=np.int16)).sum(2)
m = D > 25
rgb = np.zeros((*D.shape, 3), dtype=np.uint8)
rgb[m] = (255, 60, 60)
rgb[~m] = (np.asarray(hi)[~m] * 0.25).astype(np.uint8)
Image.fromarray(rgb).save(os.path.join(out, "diff.png"))
txt = ("basis=h%05d.ppm/r%05d.ppm\n"
       "wahl=groesste native HD-vs-8-Bit-Abweichung; Plateau (>=99,5%% vom Max) -> fruehester Frame (erster nach Raumwechsel)\n"
       "max_mae_plateau=%.4f\ngewaehlt_mae=%.4f\nkorrelation=%.4f\npixel_ueber_25_prozent=%.2f\n"
       "staerkster_8x8_block_summe=%.1f bei h(%d,%d) = spiel(%d,%d)\n"
       "kandidaten_anzahl=%d\n") % (i, i, max_mae, mae, c, pct, blkmax, bx, by, bx//2, by//2, len(rows))
open(os.path.join(out, "messung.txt"), "w").write(txt)
print(txt, end="")
