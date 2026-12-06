#!/usr/bin/env python3
"""Issue #54d: Raumobjekte (Plaque Raum 14, Fass Raum 22) vor/nach Inventar.

Liest Objektnummer/Lage/Groesse aus hd_state.log (Zeile ROOM OBJ), Kamera aus
dumps/cam.txt, vergleicht HD- und 8-Bit-Ebene getrennt gegen den Zustand vorher
und gegen den Hintergrund ohne Objekt. Fuer jede Ebene wird ausserdem der
Mittelwert im Objekt-Rechteck ausgegeben.

Hintergrund ohne Objekt:
  HD  : bg_00XX.png (4x-Asset), Ausschnitt 4*pos, Groesse 4*sz, auf 2*sz verkleinert
 8 Bit: hd_clean_roomXX.ppm (per HD_DUMP_CLEAN im Lauf je Raum abgelegt),
        Spalte = Raum-x - xstart (xstart aus "HD CLEAN: Vorlage raum=.. xstart=..").

Aufruf: python3 run_54d_analyse.py [14 22]
"""
import os
import re
import sys

import numpy as np
from PIL import Image

RUN = os.path.dirname(os.path.abspath(__file__))
RD = os.path.join(RUN, "run_54d")
D = os.path.join(RD, "dumps")
ASSETS = "/opt/data/local/comi-hd-repo/release/linux/hd/backgrounds"

ROOMS = {
    14: dict(obj=383, name="fortbase-elaine-plaque", pre=50, post=63,
             asset="bg_0014.png", clean="hd_clean_room14.ppm", xstart=340),
    22: dict(obj=587, name="clring-a-keg-gone", pre=87, post=102,
             asset="bg_0022.png", clean="hd_clean_room22.ppm", xstart=262),
}


def arr(path):
    return np.asarray(Image.open(path).convert("RGB")).astype(np.int16)


def diff(a, b):
    d = np.abs(a.astype(float) - b.astype(float))
    return float(d.mean()), float(100.0 * (d.max(axis=2) > 40).mean())


def mask(a, b, thr=40):
    return np.abs(a - b).max(axis=2) > thr


def cam():
    out = {}
    with open(os.path.join(D, "cam.txt")) as f:
        for line in f:
            p = line.split()
            if len(p) >= 3:
                out[int(p[0])] = (int(p[1]), int(p[2]))
    return out


def roomobj(obj):
    txt = open(os.path.join(RD, "hd_state.log"), errors="replace").read()
    m = re.search(r"ROOM OBJ: oi=\d+ obj=%d fl=\d+ state=\d+ pos=\((\d+),(\d+)\) "
                  r"sz=\((\d+)x(\d+)\) name=(\S+)" % obj, txt)
    if not m:
        raise SystemExit("ROOM OBJ fuer obj=%d nicht gefunden" % obj)
    return tuple(int(x) for x in m.group(1, 2, 3, 4)) + (m.group(5),)


def analyse(room):
    c = ROOMS[room]
    px, py, pw, ph, name = roomobj(c["obj"])
    cams = cam()
    sdX, sdTop = cams[c["pre"]]
    sdxp, sdtp = cams[c["post"]]
    if (sdX, sdTop) != (sdxp, sdtp):
        raise SystemExit("Kamera verschieden pre/post in Raum %d" % room)

    hpre = arr(os.path.join(D, "h%05d.ppm" % c["pre"]))
    hpost = arr(os.path.join(D, "h%05d.ppm" % c["post"]))
    rpre = arr(os.path.join(D, "r%05d.ppm" % c["pre"]))
    rpost = arr(os.path.join(D, "r%05d.ppm" % c["post"]))

    hx, hy = 2 * (px - sdX), 2 * (py - sdTop)
    hw, hh = 2 * pw, 2 * ph
    Hpre = hpre[hy:hy + hh, hx:hx + hw]
    Hpost = hpost[hy:hy + hh, hx:hx + hw]
    rx, ry = px - sdX, py - sdTop
    Rpre = rpre[ry:ry + ph, rx:rx + pw]
    Rpost = rpost[ry:ry + ph, rx:rx + pw]

    bg = Image.open(os.path.join(ASSETS, c["asset"])).convert("RGB")
    Hbg = np.asarray(bg.crop((4 * px, 4 * py, 4 * px + 4 * pw, 4 * py + 4 * ph))
                     .resize((hw, hh), Image.BILINEAR)).astype(np.int16)
    clean = arr(os.path.join(RD, c["clean"]))
    cx = px - c["xstart"]
    Rbg = clean[py:py + ph, cx:cx + pw]

    print("=" * 78)
    print("Raum %d  Objekt obj=%d %s pos=(%d,%d) sz=(%dx%d), Kamera sdX=%d sdTop=%d"
          % (room, c["obj"], name, px, py, pw, ph, sdX, sdTop))
    print("pre idx=%d post idx=%d, clean=%s xstart=%d"
          % (c["pre"], c["post"], c["clean"], c["xstart"]))
    print()
    print("Flaeche                      mean_abs  pct>40")
    for label, a, b in (
            ("HD   vor-vs-nach", Hpre, Hpost),
            ("HD   nach-vs-Hintergrund", Hpost, Hbg),
            ("HD   vor-vs-Hintergrund", Hpre, Hbg),
            ("8bit vor-vs-nach", Rpre, Rpost),
            ("8bit nach-vs-Hintergrund", Rpost, Rbg),
            ("8bit vor-vs-Hintergrund", Rpre, Rbg)):
        m, p = diff(a, b)
        print("%-27s %7.2f  %6.2f" % (label, m, p))

    print()
    for lay, preA, postA, bgA in (("HD", Hpre, Hpost, Hbg),
                                  ("8bit", Rpre, Rpost, Rbg)):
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

    print()
    print("Mittlere Kanalwerte Objekt-Rechteck (RGB):")
    for label, A in (("HD   vor ", Hpre), ("HD   nach", Hpost), ("HD   bg  ", Hbg),
                     ("8bit vor ", Rpre), ("8bit nach", Rpost), ("8bit bg  ", Rbg)):
        print("%s %s" % (label, np.round(A.reshape(-1, 3).mean(axis=0), 1)))
    print()


def main():
    rooms = [int(x) for x in sys.argv[1:]] or [14, 22]
    for r in rooms:
        analyse(r)


if __name__ == "__main__":
    main()
