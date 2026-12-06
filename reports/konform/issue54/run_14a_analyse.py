#!/usr/bin/env python3
"""Issue #54a: Raum 14 Plaque aus vorhandenen #53af-Dumps, ohne neuen Spielstart.

Vergleicht das Plaque-Rechteck (512,376) 48x40:
  8 Bit: r00069 (geschlossen) vs r00084 (offen)
  HD   : h00069 (geschlossen) vs h00084 (offen), h00084/h00069 vs bg_0014.png
Kamera sdX=262, sdTop=0 aus #53af/before/dumps/cam.txt.
"""
import numpy as np
import os
from PIL import Image

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                    "..", "issue53", "af", "before")
D = os.path.join(BASE, "dumps")
ASSET = "/opt/data/local/comi-hd-repo/release/linux/hd/backgrounds/bg_0014.png"
PX, PY, PW, PH = 512, 376, 48, 40
SDX, SDTOP = 262, 0


def arr(p):
    return np.asarray(Image.open(p).convert("RGB")).astype(np.int16)


def diff(a, b):
    d = np.abs(a.astype(float) - b.astype(float))
    return float(d.mean()), float(100.0 * (d.max(axis=2) > 40).mean())


def mask(a, b, thr=40):
    return np.abs(a - b).max(axis=2) > thr


def main():
    hpre = arr(os.path.join(D, "h00069.ppm"))
    hpost = arr(os.path.join(D, "h00084.ppm"))
    rpre = arr(os.path.join(D, "r00069.ppm"))
    rpost = arr(os.path.join(D, "r00084.ppm"))

    hx, hy = 2 * (PX - SDX), 2 * (PY - SDTOP)
    hw, hh = 2 * PW, 2 * PH
    Hpre = hpre[hy:hy + hh, hx:hx + hw]
    Hpost = hpost[hy:hy + hh, hx:hx + hw]
    rx, ry = PX - SDX, PY - SDTOP
    Rpre = rpre[ry:ry + PH, rx:rx + PW]
    Rpost = rpost[ry:ry + PH, rx:rx + PW]

    camX = SDX * 4
    bg = Image.open(ASSET).convert("RGB")
    Hbg = np.asarray(bg.crop((camX + 2 * hx, 2 * hy,
                              camX + 2 * hx + 2 * hw, 2 * hy + 2 * hh))
                     .resize((hw, hh), Image.BILINEAR)).astype(np.int16)

    print("Raum 14 Plaque pos=(%d,%d) sz=(%dx%d), Kamera sdX=%d sdTop=%d"
          % (PX, PY, PW, PH, SDX, SDTOP))
    print("pre dumps=h00069/r00069, open dumps=h00084/r00084 (#53af)")
    print()
    print("Flaeche                       mean_abs  pct>40")
    for name, a, b in (
            ("HD   vor-vs-nach", Hpre, Hpost),
            ("HD   nach-vs-Hintergrund", Hpost, Hbg),
            ("HD   vor-vs-Hintergrund", Hpre, Hbg),
            ("8bit vor-vs-nach", Rpre, Rpost)):
        m, p = diff(a, b)
        print("%-29s %7.2f  %6.2f" % (name, m, p))

    print()
    for lay, preA, postA, bgA in (("HD", Hpre, Hpost, Hbg),):
        obj = mask(preA, bgA)
        changed = mask(preA, postA)
        stillbg = mask(postA, bgA)
        print("%-4s Rechteck %d px, Objektpixel vor-vs-Bg>40=%d, davon nach-vs-vor>40=%d, "
              "Objektpixel die nach noch Bg sind=%d, Rechteck nach-vs-Bg>40=%d"
              % (lay, obj.size, int(obj.sum()), int((obj & changed).sum()),
                 int((obj & ~stillbg).sum()), int(stillbg.sum())))
    print("8bit Rechteck %d px, nach-vs-vor>40=%d, vor-vs-nach identisch=%d"
          % (Rpre.size, int(mask(Rpre, Rpost).sum()), int((Rpre == Rpost).all(axis=2).sum())))

    print()
    print("Mittlere RGB im Rechteck:")
    for lay, preA, postA in (("HD", Hpre, Hpost), ("8bit", Rpre, Rpost)):
        print("  %-4s vor  %s" % (lay, np.round(preA.reshape(-1, 3).mean(axis=0), 1)))
        print("  %-4s nach %s" % (lay, np.round(postA.reshape(-1, 3).mean(axis=0), 1)))
    print("  HD   bg   %s" % np.round(Hbg.reshape(-1, 3).mean(axis=0), 1))


if __name__ == "__main__":
    main()
