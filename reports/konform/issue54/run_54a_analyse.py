#!/usr/bin/env python3
"""Issue #54a: Raum 26 (Oel 669/678) und Raum 22 (Fass 587) vor/nach Inventar.

Liest Objektlage/-groesse aus ROOM OBJ in hd_state.log, Kamera aus dumps/cam.txt,
vergleicht HD- und 8-Bit-Ebene getrennt gegen vorher und gegen den Hintergrund.
Hintergrund: HD-Asset bg_00NN.png; 8 Bit hd_clean_roomNN.ppm (Hintergrund plus
Raumobjekte) aus demselben Lauf. Aufruf: python3 run_54a_analyse.py
"""
import os
import re

import numpy as np
from PIL import Image

RUN = os.path.dirname(os.path.abspath(__file__))
RD = os.path.join(RUN, "run26")
D = os.path.join(RD, "dumps")
ASSETS = "/opt/data/local/comi-hd-repo/release/linux/hd/backgrounds"


def arr(p):
    return np.asarray(Image.open(p).convert("RGB")).astype(np.int16)


def diff(a, b):
    d = np.abs(a.astype(float) - b.astype(float))
    return float(d.mean()), float(100.0 * (d.max(axis=2) > 40).mean())


def mask(a, b, thr=40):
    return np.abs(a - b).max(axis=2) > thr


def brown(A):
    return (A[..., 0] > A[..., 1]) & (A[..., 1] > A[..., 2]) & \
           ((A[..., 0] - A[..., 2]) > 40)


def cam():
    out = {}
    with open(os.path.join(D, "cam.txt")) as f:
        for line in f:
            p = line.split()
            if len(p) >= 3:
                out[int(p[0])] = (int(p[1]), int(p[2]))
    return out


def frames():
    out = {}
    with open(os.path.join(D, "frames.txt")) as f:
        for line in f:
            p = line.split()
            if p:
                out[int(p[0])] = int(p[1].split("=")[1])
    return out


def roomobj(obj):
    txt = open(os.path.join(RD, "hd_state.log"), errors="replace").read()
    m = re.search(r"ROOM OBJ: oi=\d+ obj=%d fl=\d+ state=\d+ pos=\((\d+),(\d+)\) "
                  r"sz=\((\d+)x(\d+)\) name=(\S+)" % obj, txt)
    if not m:
        raise SystemExit("ROOM OBJ fuer obj=%d nicht gefunden" % obj)
    return tuple(int(x) for x in m.group(1, 2, 3, 4)) + (m.group(5),)


def measure(room, obj, pre, post, asset, clean, clean_xstart, cams, fr):
    px, py, pw, ph, name = roomobj(obj)
    sdX, sdTop = cams[pre]
    if cams[post] != (sdX, sdTop):
        raise SystemExit("Kamera verschieden pre/post: %s %s" % (cams[pre], cams[post]))
    hpre = arr(os.path.join(D, "h%05d.ppm" % pre))
    hpost = arr(os.path.join(D, "h%05d.ppm" % post))
    rpre = arr(os.path.join(D, "r%05d.ppm" % pre))
    rpost = arr(os.path.join(D, "r%05d.ppm" % post))
    hx, hy = 2 * (px - sdX), 2 * (py - sdTop)
    hw, hh = 2 * pw, 2 * ph
    Hpre, Hpost = hpre[hy:hy + hh, hx:hx + hw], hpost[hy:hy + hh, hx:hx + hw]
    rx, ry = px - sdX, py - sdTop
    Rpre, Rpost = rpre[ry:ry + ph, rx:rx + pw], rpost[ry:ry + ph, rx:rx + pw]
    bg = Image.open(os.path.join(ASSETS, asset)).convert("RGB")
    Hbg = np.asarray(bg.crop((sdX * 4 + 2 * hx, 2 * hy,
                              sdX * 4 + 2 * hx + 2 * hw, 2 * hy + 2 * hh))
                     .resize((hw, hh), Image.BILINEAR)).astype(np.int16)
    cl = arr(os.path.join(RD, clean))
    Rbg = cl[py:py + ph, (px - clean_xstart):(px - clean_xstart) + pw]

    print("=" * 78)
    print("Raum %d  obj=%d %s pos=(%d,%d) sz=(%dx%d), Kamera sdX=%d sdTop=%d"
          % (room, obj, name, px, py, pw, ph, sdX, sdTop))
    print("pre idx=%d Frame=%d, open idx=%d Frame=%d, clean=%s xstart=%d"
          % (pre, fr[pre], post, fr[post], clean, clean_xstart))
    print()
    print("Flaeche                       mean_abs  pct>40")
    for label, a, b in (
            ("HD   vor-vs-offen", Hpre, Hpost),
            ("HD   offen-vs-Hintergrund", Hpost, Hbg),
            ("HD   vor-vs-Hintergrund", Hpre, Hbg),
            ("8bit vor-vs-offen", Rpre, Rpost),
            ("8bit offen-vs-Hintergrund", Rpost, Rbg),
            ("8bit vor-vs-Hintergrund", Rpre, Rbg)):
        m, p = diff(a, b)
        print("%-29s %7.2f  %6.2f" % (label, m, p))
    print()
    for lay, preA, postA, bgA in (("HD", Hpre, Hpost, Hbg), ("8bit", Rpre, Rpost, Rbg)):
        objm = mask(preA, bgA)
        changed = mask(preA, postA)
        stillbg = mask(postA, bgA)
        print("%-4s Rechteck %d px | Objektpixel vor-vs-Bg>40=%d | davon offen-vs-vor>40=%d | "
              "nach noch Bg=%d | Rechteck offen-vs-Bg>40=%d | Brett vor=%.1f%% offen=%.1f%%"
              % (lay, preA.shape[0] * preA.shape[1], int(objm.sum()),
                 int((objm & changed).sum()), int((objm & ~stillbg).sum()),
                 int(stillbg.sum()), 100.0 * brown(preA).mean(),
                 100.0 * brown(postA).mean()))
    print("Mittlere RGB HD   vor %s offen %s bg %s"
          % (np.round(Hpre.reshape(-1, 3).mean(0), 1),
             np.round(Hpost.reshape(-1, 3).mean(0), 1),
             np.round(Hbg.reshape(-1, 3).mean(0), 1)))
    print("Mittlere RGB 8bit vor %s offen %s bg %s"
          % (np.round(Rpre.reshape(-1, 3).mean(0), 1),
             np.round(Rpost.reshape(-1, 3).mean(0), 1),
             np.round(Rbg.reshape(-1, 3).mean(0), 1)))
    print()


def main():
    cams, fr = cam(), frames()
    for obj in (669, 678):
        measure(26, obj, 39, 51, "bg_0026.png", "hd_clean_room26.ppm", 0, cams, fr)
    measure(22, 587, 79, 91, "bg_0022.png", "hd_clean_room22.ppm", 0, cams, fr)


if __name__ == "__main__":
    main()
