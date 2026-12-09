#!/usr/bin/env python3
"""Issue #64: findet den HD->8-Bit-Rueckfall im Melder-Video.

Kriterium: Ein 8-Bit-Rueckfall ist ein Bild, das sich als Hochskalierung eines
640x480-Bildes rekonstruieren laesst. Dazu wird der Spielbereich (x=140..1539,
1400x1050 = 640x480 * 2.1875) auf 640x480 verkleinert und mit NEAREST wieder
auf 1400x1050 vergroessert; die mittlere absolute Abweichung (MAE) sinkt, wenn
das Bild aus 640x480 stammt. Zusaetzlich wird die kontrastnormierte Schaerfe
(mittlerer |Gradient| / Standardabweichung je 175x175-Kachel, Median) gemessen.
"""
import glob, os, sys
import numpy as np
from PIL import Image

FRAMES = "reports/konform/issue64/video_frames"

def metrics(path):
    im = Image.open(path).convert("L").crop((140, 0, 1540, 1050))
    a = np.asarray(im, dtype=np.float32)
    small = im.resize((640, 480), Image.BILINEAR)
    up = np.asarray(small.resize((1400, 1050), Image.NEAREST), dtype=np.float32)
    recon = float(np.abs(up - a).mean())
    vals = []
    for y in range(0, a.shape[0], 175):
        for x in range(0, a.shape[1], 175):
            t = a[y:y+175, x:x+175]
            vals.append(float(np.abs(np.diff(t, axis=1)).mean()) / (float(t.std()) + 1e-6))
    return recon, float(np.median(vals))

def main():
    files = sorted(glob.glob(os.path.join(FRAMES, "f*.png")))
    prev = None
    for f in files:
        n = int(os.path.basename(f)[1:5])
        recon, sharp = metrics(f)
        if prev is not None:
            drec = recon - prev[0]
            dsharp = sharp - prev[1]
            if abs(drec) > 0.5 or abs(dsharp) > 0.004:
                print(f"f{n:04d} recon={recon:.2f} d_recon={drec:+.2f} "
                      f"normsharp={sharp:.4f} d_sharp={dsharp:+.4f}")
        prev = (recon, sharp)

if __name__ == "__main__":
    main()
