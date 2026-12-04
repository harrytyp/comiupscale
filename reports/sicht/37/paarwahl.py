import glob, sys
from pathlib import Path
import numpy as np
from PIL import Image

seq = Path(sys.argv[1]); out = Path(sys.argv[2])

def best_korr(hi, ri):
    skala = ri.width * hi.width / 640.0
    beste = (-1.0, 0)
    spanne = hi.width - int(ri.width * (hi.width / 640.0))
    if spanne <= 0:
        return float(np.corrcoef(np.asarray(ri.resize(hi.size, Image.LANCZOS), dtype=float).ravel(),
                                 np.asarray(hi, dtype=float).ravel())[0, 1]), 0
    for x0 in range(0, spanne + 1, 8):
        breite = int(ri.width * (hi.width / 640.0))
        hc = hi.crop((x0, 0, x0 + breite, hi.height)).resize(ri.size, Image.LANCZOS)
        k = float(np.corrcoef(np.asarray(hc, dtype=float).ravel(),
                              np.asarray(ri, dtype=float).ravel())[0, 1])
        if k > beste[0]:
            beste = (k, x0)
    return beste

hs = sorted(glob.glob(str(seq / "h*.ppm")))
rs = sorted(glob.glob(str(seq / "r*.ppm")))
beste = (-1.0, None, None, 0)
for h, r in zip(hs, rs):
    hi = Image.open(h).convert("L"); ri = Image.open(r).convert("L")
    k, x0 = best_korr(hi, ri)
    if k > beste[0]:
        beste = (k, h, r, x0)
korr, hpfad, rpfad, x0 = beste
h = Image.open(hpfad).convert("RGB"); r = Image.open(rpfad).convert("RGB")
breite = int(r.width * (h.width / 640.0))
h_a = h.crop((x0, 0, x0 + breite, h.height)) if x0 + breite <= h.width else h
r_s = r.resize(h_a.size, Image.LANCZOS)
h_a.save(out / "hd.png"); r_s.save(out / "8bit.png"); r.save(out / "8bit_nativ.png")
d = np.abs(np.asarray(r_s).astype(int) - np.asarray(h_a).astype(int)).sum(2)
m = d > 25
rgb = np.zeros((*d.shape, 3), dtype=np.uint8)
rgb[m] = (255, 60, 60); rgb[~m] = (np.asarray(h_a)[~m] * 0.25).astype(np.uint8)
Image.fromarray(rgb).save(out / "diff.png")
(out / "messung.txt").write_text(
    f"basis={Path(hpfad).name}/{Path(rpfad).name}\nkorrelation={korr:.3f}\n"
    f"abweichung_pixel={int(m.sum())}\n")
sicher = korr >= 0.75 and float(d.mean()) >= 2.0
(out / "ausrichtung.txt").write_text(
    ("sicher\n" if sicher else "unsicher\n")
    + f"gleicher Frame {Path(hpfad).name}/{Path(rpfad).name}, Korrelation {korr:.3f}, "
    + f"mittlere Differenz {float(d.mean()):.2f}\n")
print(f"{Path(hpfad).name}/{Path(rpfad).name} korr={korr:.3f} x0={x0} mean={float(d.mean()):.2f} sicher={sicher}")
