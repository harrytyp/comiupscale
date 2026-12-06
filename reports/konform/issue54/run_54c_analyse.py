#!/usr/bin/env python3
"""Issue #54: Fass (keg) in Raum 22 vor/nach dem Inventar vergleichen.

Objekt aus hd_state.log: obj=587 name=clring-a-keg-gone, ROOM OBJ pos=(472,176)
sz=(160x96); DRAW raumobj 8bit=(210,176) sz=160x96, hd=(840,704) sz=640x384.
Kamera sdX=262, sdTop=0 (dumps/cam.txt, gleiche fuer pre=65 und post=80).
Hintergrund ohne Objekt: HD bg_0022.png; 8 Bit hd_clean_full.ppm (Raum 22,
xstart=262, wurde in diesem Lauf per HD_DUMP_CLEAN neu abgelegt).
Aufruf: python3 run_54c_analyse.py [PRE POST]
"""
import os
import sys

import numpy as np
from PIL import Image

RUN = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(RUN, "run_54c", "dumps")
ASSET = "/opt/data/local/comi-hd-repo/release/linux/hd/backgrounds/bg_0022.png"
CLEAN = "/opt/data/projects/comi-hd/work/dumps/hd_clean_full.ppm"
CLEAN_XSTART = 262

# Objekt-Rechteck in Raumkoordinaten, aus ROOM OBJ / DRAW raumobj.
ROOM_X, ROOM_Y, ROOM_W, ROOM_H = 472, 176, 160, 96
SDX, SDTOP = 262, 0
SCALE = 4


def arr(path):
    return np.asarray(Image.open(path).convert("RGB")).astype(np.int16)


def diff(a, b):
    d = np.abs(a.astype(float) - b.astype(float))
    return float(d.mean()), float(100.0 * (d.max(axis=2) > 40).mean())


def mask(a, b, thr=40):
    return np.abs(a - b).max(axis=2) > thr


def main():
    pre = int(sys.argv[1]) if len(sys.argv) > 1 else 65
    post = int(sys.argv[2]) if len(sys.argv) > 2 else 80

    hpre = arr(os.path.join(D, "h%05d.ppm" % pre))
    hpost = arr(os.path.join(D, "h%05d.ppm" % post))
    rpre = arr(os.path.join(D, "r%05d.ppm" % pre))
    rpost = arr(os.path.join(D, "r%05d.ppm" % post))

    hx, hy = 2 * (ROOM_X - SDX), 2 * (ROOM_Y - SDTOP)
    hw, hh = 2 * ROOM_W, 2 * ROOM_H
    Hpre = hpre[hy:hy + hh, hx:hx + hw]
    Hpost = hpost[hy:hy + hh, hx:hx + hw]

    rx, ry = ROOM_X - SDX, ROOM_Y - SDTOP
    rw, rh = ROOM_W, ROOM_H
    Rpre = rpre[ry:ry + rh, rx:rx + rw]
    Rpost = rpost[ry:ry + rh, rx:rx + rw]

    camX = SDX * SCALE
    bg = Image.open(ASSET).convert("RGB")
    Hbg = np.asarray(bg.crop((camX + 2 * hx, 2 * hy,
                              camX + 2 * hx + 2 * hw, 2 * hy + 2 * hh))
                     .resize((hw, hh), Image.BILINEAR)).astype(np.int16)

    clean = arr(CLEAN)
    cx = ROOM_X - CLEAN_XSTART
    Rbg = clean[ry:ry + rh, cx:cx + rw]

    print("Objekt obj=587 clring-a-keg-gone pos=(%d,%d) sz=(%dx%d), Kamera sdX=%d sdTop=%d"
          % (ROOM_X, ROOM_Y, ROOM_W, ROOM_H, SDX, SDTOP))
    print("pre idx=%d post idx=%d" % (pre, post))
    print()
    print("Flaeche               mean_abs  pct>40")
    for name, a, b in (
            ("HD  vor-vs-nach", Hpre, Hpost),
            ("HD  nach-vs-Hintergrund", Hpost, Hbg),
            ("HD  vor-vs-Hintergrund", Hpre, Hbg),
            ("8bit vor-vs-nach", Rpre, Rpost),
            ("8bit nach-vs-Hintergrund", Rpost, Rbg),
            ("8bit vor-vs-Hintergrund", Rpre, Rbg)):
        m, p = diff(a, b)
        print("%-24s %7.2f  %6.2f" % (name, m, p))

    print()
    for lay, preA, postA, bgA in (("HD", Hpre, Hpost, Hbg), ("8bit", Rpre, Rpost, Rbg)):
        obj = mask(preA, bgA)
        changed = mask(preA, postA)
        stillbg = mask(postA, bgA)
        print("%-4s Rechteck %d px, Objektpixel vor-vs-Bg>40=%d, davon nach-vs-vor>40=%d, "
              "Objektpixel die nach noch Bg sind=%d, Rechteck nach-vs-Bg>40=%d"
              % (lay, obj.size, int(obj.sum()), int((obj & changed).sum()),
                 int((obj & ~stillbg).sum()), int(stillbg.sum())))

    objh = mask(Hpre, Hbg).reshape(rh, 2, rw, 2).any(axis=(1, 3))
    objr = mask(Rpre, Rbg)
    chh = mask(Hpre, Hpost).reshape(rh, 2, rw, 2).any(axis=(1, 3))
    chr_ = mask(Rpre, Rpost)
    both = objh & objr
    print()
    print("Objektpixel in beiden Ebenen=%d, davon nach-vor>40 in HD=%d, in 8bit=%d, in beiden=%d"
          % (int(both.sum()), int((both & chh).sum()), int((both & chr_).sum()),
             int((both & chh & chr_).sum())))

    print()
    print("Mittlere Kanalwerte Fass-Rechteck (RGB):")
    print("HD  vor  %s" % np.round(Hpre.reshape(-1, 3).mean(axis=0), 1))
    print("HD  nach %s" % np.round(Hpost.reshape(-1, 3).mean(axis=0), 1))
    print("HD  bg   %s" % np.round(Hbg.reshape(-1, 3).mean(axis=0), 1))
    print("8bit vor  %s" % np.round(Rpre.reshape(-1, 3).mean(axis=0), 1))
    print("8bit nach %s" % np.round(Rpost.reshape(-1, 3).mean(axis=0), 1))
    print("8bit bg   %s" % np.round(Rbg.reshape(-1, 3).mean(axis=0), 1))


if __name__ == "__main__":
    main()
