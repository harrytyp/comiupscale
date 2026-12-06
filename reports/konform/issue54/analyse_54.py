#!/usr/bin/env python3
"""Issue #54: Objektflaeche (Plakette, Raum 14) vor/nach dem Inventar vergleichen.

Liest Objektnummer/Lage/Groesse aus hd_state.log und Kamera aus dumps/cam.txt,
vergleicht HD- und 8-Bit-Ebene getrennt gegen den Zustand vorher und gegen den
Hintergrund ohne Objekt. Aufruf: python3 analyse_54.py [PRE_IDX POST_IDX]
"""
import os
import re
import sys

import numpy as np
from PIL import Image

RUN = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(RUN, "dumps")
ASSET = "/opt/data/local/comi-hd-repo/release/linux/hd/backgrounds/bg_0014.png"
CLEAN = "/opt/data/projects/comi-hd/work/dumps/hd_clean_full.ppm"
CLEAN_XSTART = 340  # aus run.log: "HD CLEAN: Vorlage raum=14 xstart=340"


def arr(path):
    return np.asarray(Image.open(path).convert("RGB")).astype(np.int16)


def diff(a, b):
    d = np.abs(a - b).max(axis=2)
    return float(np.abs(a.astype(float) - b.astype(float)).mean()), float(100.0 * (d > 40).mean())


def mask(a, b, thr=40):
    return np.abs(a - b).max(axis=2) > thr


def cam(path):
    out = {}
    with open(os.path.join(D, "cam.txt")) as f:
        for line in f:
            p = line.split()
            if len(p) >= 3:
                out[int(p[0])] = (int(p[1]), int(p[2]))
    return out


def plaque():
    txt = open(os.path.join(RUN, "hd_state.log"), errors="replace").read()
    m = re.search(r"JEV OBJSTATE: obj=\d+ name=fortbase-elaine-plaque pos=\((\d+),(\d+)\) sz=\((\d+)x(\d+)\)", txt)
    return tuple(int(x) for x in m.groups())


def main():
    pre = int(sys.argv[1]) if len(sys.argv) > 1 else 90
    post = int(sys.argv[2]) if len(sys.argv) > 2 else 103
    px, py, pw, ph = plaque()
    cams = cam(None)
    sdX, sdTop = cams[pre]
    print("Objekt Plakette pos=(%d,%d) sz=(%dx%d), Kamera pre=%d post=%d" %
          (px, py, pw, ph, sdX, cams[post][0]))

    hpre = arr(os.path.join(D, "h%05d.ppm" % pre))
    hpost = arr(os.path.join(D, "h%05d.ppm" % post))
    rpre = arr(os.path.join(D, "r%05d.ppm" % pre))
    rpost = arr(os.path.join(D, "r%05d.ppm" % post))

    hx, hy = 2 * (px - sdX), 2 * (py - sdTop)
    hw, hh = 2 * pw, 2 * ph
    Hpre = hpre[hy:hy + hh, hx:hx + hw]
    Hpost = hpost[hy:hy + hh, hx:hx + hw]
    rx, ry = px - sdX, py - sdTop
    Rpre = rpre[ry:ry + ph, rx:rx + pw]
    Rpost = rpost[ry:ry + ph, rx:rx + pw]

    # HD-Hintergrund ohne Objekt: HD-Asset, Composite liest bei camX=sdX*_hdScale(4),
    # der h-Dump ist 2x verkleinert, also Assetpixel = camX + 2*Bildpixel.
    camX = sdX * 4
    bg = Image.open(ASSET).convert("RGB")
    Hbg = np.asarray(bg.crop((camX + 2 * hx, 2 * hy,
                              camX + 2 * hx + 2 * hw, 2 * hy + 2 * hh))
                     .resize((hw, hh), Image.BILINEAR)).astype(np.int16)
    # 8-Bit-Hintergrund ohne Objekt: saubere Vorlage, Spalte = Raum-x - xstart.
    clean = arr(CLEAN)
    Rbg = clean[py:py + ph, (px - CLEAN_XSTART):(px - CLEAN_XSTART) + pw]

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

    objh = mask(Hpre, Hbg).reshape(ph, 2, pw, 2).any(axis=(1, 3))
    objr = mask(Rpre, Rbg)
    chh = mask(Hpre, Hpost).reshape(ph, 2, pw, 2).any(axis=(1, 3))
    chr_ = mask(Rpre, Rpost)
    both = objh & objr
    print()
    print("Objektpixel in beiden Ebenen=%d, davon nach-vor>40 in HD=%d, in 8bit=%d, in beiden=%d"
          % (int(both.sum()), int((both & chh).sum()), int((both & chr_).sum()),
             int((both & chh & chr_).sum())))


if __name__ == "__main__":
    main()
