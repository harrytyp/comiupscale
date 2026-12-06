#!/usr/bin/env python3
"""Issue #53m: Rechteckvergleich des Inventarbretts (obj114, 640x472).

Aufruf: run_53m_rectcheck.py <run_dir> <pre_idx> <post_idx> [template_h.ppm]
  <run_dir>     Verzeichnis mit dumps/hXXXXX.ppm und dumps/rXXXXX.ppm
  <pre_idx>     Index der letzten Aufnahme vor der Eingabe (z. B. 00025)
  <post_idx>    Index der stabilen Aufnahme nach der Eingabe (z. B. 00036)
  [template_h]  optional: HD-Aufnahme mit bekannt geoeffnetem Brett (Slot 99)
                fuer den Abstand gegen ein Vorbild.

Brett-Rechteck: obj114 x=0 y=0 w=640 h=472 in Spielkoordinaten. HD-Dumps sind
1280x960 (Faktor 2), 8-Bit-Referenzen r*.ppm sind 640x480.
"""
import sys
import numpy as np
from PIL import Image

RUN = sys.argv[1]
PRE = sys.argv[2]
POST = sys.argv[3]
TPL = sys.argv[4] if len(sys.argv) > 4 else None


def arr(p):
    return np.asarray(Image.open(p).convert("RGB")).astype(int)


def stat(name, a, b, x0, y0, x1, y1):
    d = np.abs(a[y0:y1, x0:x1] - b[y0:y1, x0:x1])
    print("%-22s mean_abs=%6.2f  >40=%6.2f%%  ident=%6.2f%%"
          % (name, d.mean(), 100.0 * (d.max(axis=2) > 40).mean(),
             100.0 * (d.max(axis=2) == 0).mean()))


hp = arr("%s/dumps/h%s.ppm" % (RUN, PRE))
hq = arr("%s/dumps/h%s.ppm" % (RUN, POST))
sp = arr("%s/dumps/r%s.ppm" % (RUN, PRE))
sq = arr("%s/dumps/r%s.ppm" % (RUN, POST))

print("HD Brettrechteck (0,0)-(1280,944)")
stat("HD pre/post", hp, hq, 0, 0, 1280, 944)
for i in range(4):
    y0, y1 = 944 * i // 4, 944 * (i + 1) // 4
    stat("  HD Band %d y=%d..%d" % (i, y0, y1), hp, hq, 0, y0, 1280, y1)

print("8-Bit Brettrechteck (0,0)-(640,472)")
stat("SD pre/post", sp, sq, 0, 0, 640, 472)
for i in range(4):
    y0, y1 = 472 * i // 4, 472 * (i + 1) // 4
    stat("  SD Band %d y=%d..%d" % (i, y0, y1), sp, sq, 0, y0, 640, y1)


def down(a):
    im = Image.fromarray(a.astype(np.uint8)).resize((640, 480), Image.BILINEAR)
    return np.asarray(im).astype(int)


hpd, hqd = down(hp), down(hq)
print("Phasenvergleich HD (auf 640x480) gegen 8-Bit im Brettrechteck")
stat("HDpre  vs SDpre", hpd, sp, 0, 0, 640, 472)
stat("HDpre  vs SDpost", hpd, sq, 0, 0, 640, 472)
stat("HDpost vs SDpre", hqd, sp, 0, 0, 640, 472)
stat("HDpost vs SDpost", hqd, sq, 0, 0, 640, 472)

if TPL:
    t = arr(TPL)
    print("Abstand gegen bekannt offenes Brett (%s)" % TPL)
    stat("HDpre  vs Vorlage", hp, t, 0, 0, 1280, 944)
    stat("HDpost vs Vorlage", hq, t, 0, 0, 1280, 944)
