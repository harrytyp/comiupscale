#!/usr/bin/env python3
"""Issue 8 Runde 5: Schatten einmal anwenden, nicht auf den 8-Bit-Schatten blenden.

Misst Raum 28 (Sand, 1976 Familienpixel unter Guybrush) und Raum 40 (Wasser).
Aufruf aus dem Lane-Wurzelverzeichnis (oder absolut, Pfade sind skriptrelativ):

  /opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue8/mess_schatten_r5.py

Fenster und 8-Bit-Boden sind die aus Runde 3/4:
  HD-Schatten  x 969..1055, y 650..726   (1976 Familienpixel, Skala 2 zur 8-Bit-Ebene)
  8-Bit-Schatten x 484..527, y 325..362
  8-Bit-Boden    x 484..527, y 323..361  (Referenzstreifen aus Runde 4, Luma 186,4)
Die 8-Bit-Boden-Zeilen sind die in Runde 4 verwendete Referenz; der Wert 186,4
laesst sich damit exakt nachrechnen.
"""
from pathlib import Path
import hashlib
import sys

import numpy as np
from PIL import Image

BASE = Path(__file__).resolve().parent
FAMILY = lambda h: ((h[:, :, 0] >= 140) & (h[:, :, 0] <= 205) &
                    (h[:, :, 1] >= 30) & (h[:, :, 1] <= 80) &
                    (h[:, :, 2] <= 15) & (h[:, :, 0] > h[:, :, 1] + 60))
W = (slice(650, 727), slice(969, 1056))
R_X = (484, 528)
R_SHADOW_Y = (325, 363)
R_GROUND_Y = (323, 362)


def load(p):
    return np.asarray(Image.open(p).convert("RGB"), dtype=float)


def luma(a):
    return 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]


def main():
    before = BASE / "run28_r5_before/dumps"
    after = BASE / "run28_r5_after/dumps"
    b = load(before / "h00000.ppm")
    fam = FAMILY(b)[W]
    n = int(fam.sum())
    yy, xx = np.where(fam)
    gy, gx = (yy + 650) // 2, (xx + 969) // 2
    r = load(before / "r00000.ppm")
    ground8 = luma(r[R_GROUND_Y[0]:R_GROUND_Y[1], R_X[0]:R_X[1]]).mean()
    shadow8 = luma(r[gy, gx]).mean()

    print(f"Raum 28: feste Familienmaske aus Vorher-Frame, n={n}")
    print(f"  8-Bit-Schatten an den Familienpixeln {shadow8:.1f} Luma")
    print(f"  8-Bit-Boden (Runde-4-Referenz)       {ground8:.1f} Luma  "
          f"8bit-Schatten/Boden {shadow8/ground8:.3f}")
    for nfr in (0, 46):
        hb = load(before / f"h{nfr:05d}.ppm")
        ha = load(after / f"h{nfr:05d}.ppm")
        lb = luma(hb[W])[fam].mean()
        la = luma(ha[W])[fam].mean()
        print(f"  Frame {nfr}: Vorher {lb:.1f} ({lb/ground8:.3f})  "
              f"Nachher {la:.1f} ({la/ground8:.3f})")

    b = load(before / "h00000.ppm")
    a = load(after / "h00000.ppm")
    fam = FAMILY(b)
    ctrl = np.zeros(fam.shape, bool)
    ctrl[:, :350] = True
    ctrl[:550, 1100:] = True
    d = np.abs(a - b).sum(2) > 0
    print(f"Kontrollflaeche {int(ctrl.sum())} px: geaendert {int((d & ctrl).sum())}, "
          f"sha256 vorher {hashlib.sha256(b[ctrl].tobytes()).hexdigest()[:16]} "
          f"nachher {hashlib.sha256(a[ctrl].tobytes()).hexdigest()[:16]}")
    print(f"Gesamt geaendert {int(d.sum())} von {d.size}; "
          f"Schattenfamilie vorher {int(FAMILY(b).sum())} nachher {int(FAMILY(a).sum())}")

    rb = BASE / "run40_r5_before/dumps"
    ra = BASE / "run40_r5_after_inv/dumps"
    if rb.is_dir() and ra.is_dir():
        wb = load(rb / "h00000.ppm")
        wa = load(ra / "h00000.ppm")
        water = (slice(760, 960), slice(0, 300))
        da = np.abs(wa - wb).sum(2) > 0
        print("Raum 40 (Wasser):")
        print(f"  Wasserfenster x 0..299 y 760..959: geaendert {int(da[water].sum())} "
              f"von {int(water[0].stop - water[0].start) * (water[1].stop - water[1].start)}")
        print(f"  Luma vorher {luma(wb[water]).mean():.2f} nachher {luma(wa[water]).mean():.2f}")
        print(f"  Gesamt geaendert {int(da.sum())} von {da.size}")
        wf = FAMILY(wb)
        print(f"  Schattenfamilie vorher {int(wf.sum())} nachher {int(FAMILY(wa).sum())}")
    else:
        print("Raum 40: Vorher/Nachher-Dumps fehlen (werden nachgetragen).")


if __name__ == "__main__":
    sys.exit(main())
