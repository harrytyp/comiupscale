#!/usr/bin/env python3
"""Issue #53z Nachtrag: Brett ueber oder unter Vordergrundobjekten in Raum 14/15?

Liest die Dump-Paare aus run_53z (h/r = HD/8-Bit, gleicher Frame), dazu
cam.txt und summary.txt. Fuer jedes Objekt-Rechteck:
  - Pixelanteil, der zwischen geschlossen (pre) und offen (open) gleich bleibt
    (Kanalabstand <= 40), getrennt fuer 8 Bit und HD
  - Kantenerhalt: Anteil der Pre-Sobel-Kanten, die im Open-Bild noch Kante sind
Zusaetzlich: offener Frame 8 Bit gegen HD im selben Fenster (Lagevergleich).

Aufruf: python3 reports/konform/issue53/run_53z_analyse.py
"""
import os
import re

import numpy as np
from PIL import Image

RUN = os.path.dirname(os.path.abspath(__file__)) + "/run_53z"
D = RUN + "/dumps"

# (Raum, pre_idx, open_idx, sdX)
ROOMS = {14: (67, 83, 262), 15: (131, 147, 264)}

# Vordergrund-Rechtecke in Bildschirmkoordinaten des 8-Bit-Komposits.
# Quelle: DRAW kostuem (F=202/394) und ROOM OBJ/8BITDRAW aus hd_state.log.
RECTS = {
    14: [
        ("statue 376", 322, 264, 104, 160),
        ("plaque 383", 250, 376, 48, 40),
        ("sign? actor20", 79, 56, 234, 210),
        ("actor22", 308, 149, 41, 45),
        ("ego actor1", 293, 260, 85, 220),
    ],
    15: [
        ("pirat? actor4 A", 268, 181, 204, 220),
        ("pirat? actor4 B", 174, 224, 202, 256),
        ("ego actor1", 307, 203, 69, 200),
    ],
}


def arr(p):
    return np.asarray(Image.open(p).convert("RGB")).astype(np.int16)


def same(a, b):
    d = np.abs(a - b).max(axis=2)
    return 100.0 * (d <= 40).mean(), 100.0 * (d > 40).mean()


def gray(a):
    return (a[..., 0] * 77 + a[..., 1] * 150 + a[..., 2] * 29) >> 8


def edges(a):
    g = gray(a).astype(np.float32)
    gx = np.zeros_like(g)
    gy = np.zeros_like(g)
    gx[:, 1:-1] = g[:, 2:] - g[:, :-2]
    gy[1:-1, :] = g[2:, :] - g[:-2, :]
    return np.hypot(gx, gy) > 30


def edge_keep(pre, opn):
    e0 = edges(pre)
    e1 = edges(opn)
    if e0.sum() == 0:
        return float("nan")
    return 100.0 * (e0 & e1).sum() / e0.sum()


def frame_of(idx):
    p = D + "/frames.txt"
    for line in open(p, errors="replace"):
        pp = line.split()
        if pp and int(pp[0]) == idx:
            for kv in pp:
                if kv.startswith("frame="):
                    return kv.split("=", 1)[1]
    return "?"


def main():
    for room, (pre, opn, _sdX) in ROOMS.items():
        rp, ro = arr(f"{D}/r{pre:05d}.ppm"), arr(f"{D}/r{opn:05d}.ppm")
        hp, ho = arr(f"{D}/h{pre:05d}.ppm"), arr(f"{D}/h{opn:05d}.ppm")
        print(f"=== Raum {room}: pre=r{pre:05d}/h{pre:05d} (F={frame_of(pre)}) "
              f"open=r{opn:05d}/h{opn:05d} (F={frame_of(opn)}) 8bit-Breite={rp.shape[1]}")
        print("Objekt                8bit same% chg% kante% | HD same% chg% kante%")
        for name, x, y, w, h in RECTS[room]:
            line = f"{name:20}"
            rx0, ry0 = max(0, x), max(0, y)
            rx1, ry1 = min(rp.shape[1], x + w), min(rp.shape[0], y + h)
            if rx1 > rx0 and ry1 > ry0:
                s, c = same(rp[ry0:ry1, rx0:rx1], ro[ry0:ry1, rx0:rx1])
                k = edge_keep(rp[ry0:ry1, rx0:rx1], ro[ry0:ry1, rx0:rx1])
                line += f" {s:9.1f} {c:5.1f} {k:5.1f} |"
            else:
                line += f" {'n/a':>9} {'n/a':>5} {'n/a':>5} |"
            hx0, hy0 = max(0, 2 * x), max(0, 2 * y)
            hx1, hy1 = min(hp.shape[1], 2 * (x + w)), min(hp.shape[0], 2 * (y + h))
            if hx1 > hx0 and hy1 > hy0:
                s, c = same(hp[hy0:hy1, hx0:hx1], ho[hy0:hy1, hx0:hx1])
                k = edge_keep(hp[hy0:hy1, hx0:hx1], ho[hy0:hy1, hx0:hx1])
                line += f" {s:8.1f} {c:5.1f} {k:5.1f}"
            print(line)
        # Lagevergleich im offenen Bild: 8 Bit (2x) gegen HD im selben Fenster.
        ru = np.asarray(Image.fromarray(ro.astype("uint8")).resize(
            (ro.shape[1] * 2, ro.shape[0] * 2), Image.NEAREST)).astype(np.int16)
        hh = ho[:, :ru.shape[1]]
        d = np.abs(hh - ru).max(axis=2)
        print(f"  offen 8bit-vs-HD: mean_abs={float(np.abs(hh - ru).mean()):.2f} "
              f"chg>40={100.0 * (d > 40).mean():.2f}%")
        print()


if __name__ == "__main__":
    main()
