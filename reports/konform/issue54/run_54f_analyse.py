#!/usr/bin/env python3
"""Issue #54f: Koch-/Gerbe-Oel (tanning-oil-object) Raum 26 vor/nach Oeffnen
und nach dem Schliessen des Inventars.

Liest Objektnummer/Lage/Groesse aus hd_state.log (Zeile ROOM OBJ), die drei
Dump-Indizes aus summary.txt und die Kamera aus dumps/cam.txt. Vergleicht HD-
und 8-Bit-Ebene getrennt fuer die drei Zeitpunkte:
  pre   = Inventar geschlossen (inv=0)
  open  = Inventar offen (inv=1)
  close = Inventar wieder geschlossen (inv=0)
Gemessen wird mean_abs, Anteil Pixel mit Kanalabstand > 40 und Anteil
Brettfarbe (Braunton R>G>B und R-B>40) im Objekt-Rechteck.

HD-Rechteck: pos/sz sind in 640x480; HD-Dump ist 2x => (2*pos, 2*sz).
Hintergrund ohne Objekt:
  HD  : bg_0026.png (4x-Asset), Ausschnitt 4*pos, Groesse 4*sz, auf 2*sz verkleinert
  8 Bit: hd_clean_room26.ppm (per HD_DUMP_CLEAN im Lauf abgelegt), xstart=0
Aufruf: python3 run_54f_analyse.py
"""
import os
import re

import numpy as np
from PIL import Image

RUN = os.path.dirname(os.path.abspath(__file__))
RD = os.path.join(RUN, "run_54f")
D = os.path.join(RD, "dumps")
ASSETS = "/opt/data/local/comi-hd-repo/release/linux/hd/backgrounds"

ROOM = dict(obj=669, name="tanning-oil-object",
            asset="bg_0026.png", clean="hd_clean_room26.ppm", xstart=0)


def arr(path):
    return np.asarray(Image.open(path).convert("RGB")).astype(np.int16)


def diff(a, b):
    d = np.abs(a.astype(float) - b.astype(float))
    return float(d.mean()), float(100.0 * (d.max(axis=2) > 40).mean())


def mask(a, b, thr=40):
    return np.abs(a - b).max(axis=2) > thr


def brown(A):
    return (A[..., 0] > A[..., 1]) & (A[..., 1] > A[..., 2]) & \
           ((A[..., 0] - A[..., 2]) > 40)


def summary():
    out = {}
    with open(os.path.join(RD, "summary.txt")) as f:
        for line in f:
            if line.startswith("room=26 "):
                for kv in line.split():
                    if "=" in kv:
                        k, v = kv.split("=", 1)
                        out[k] = v
    for k in ("pre_idx", "open_idx", "close_idx"):
        out[k] = int(out[k])
    return out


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


def frac(A):
    b = brown(A)
    return 100.0 * b.mean()


def main():
    c = ROOM
    s = summary()
    px, py, pw, ph, name = roomobj(c["obj"])
    cams = cam()
    transp = {}
    for label, key in (("pre", "pre_idx"), ("open", "open_idx"), ("close", "close_idx")):
        transp[label] = cams[s[key]]
    if len(set(transp.values())) != 1:
        raise SystemExit("Kamera verschieden: %r" % (transp,))
    sdX, sdTop = transp["pre"]

    imgs = {}
    for label, key in (("pre", "pre_idx"), ("open", "open_idx"), ("close", "close_idx")):
        idx = s[key]
        imgs[label] = dict(
            h=arr(os.path.join(D, "h%05d.ppm" % idx)),
            r=arr(os.path.join(D, "r%05d.ppm" % idx)),
            idx=idx,
        )

    hx, hy = 2 * (px - sdX), 2 * (py - sdTop)
    hw, hh = 2 * pw, 2 * ph
    rx, ry = px - sdX, py - sdTop

    H = {k: v["h"][hy:hy + hh, hx:hx + hw] for k, v in imgs.items()}
    R = {k: v["r"][ry:ry + ph, rx:rx + pw] for k, v in imgs.items()}

    bg = Image.open(os.path.join(ASSETS, c["asset"])).convert("RGB")
    Hbg = np.asarray(bg.crop((4 * px, 4 * py, 4 * px + 4 * pw, 4 * py + 4 * ph))
                     .resize((hw, hh), Image.BILINEAR)).astype(np.int16)
    clean = arr(os.path.join(RD, c["clean"]))
    cx = px - c["xstart"]
    Rbg = clean[py:py + ph, cx:cx + pw]

    print("=" * 80)
    print("Raum 26  Objekt obj=%d %s pos=(%d,%d) sz=(%dx%d), Kamera sdX=%d sdTop=%d"
          % (c["obj"], name, px, py, pw, ph, sdX, sdTop))
    print("HD-Rechteck im 1280x960-Dump: x=%d..%d y=%d..%d (%dx%d px)"
          % (hx, hx + hw, hy, hy + hh, hw, hh))
    print("8bit-Rechteck: x=%d..%d y=%d..%d (%dx%d px)"
          % (rx, rx + pw, ry, ry + ph, pw, ph))
    print("Dump-Indizes: pre=%d open=%d close=%d (inv pre=%s open=%s close=%s, close via %s)"
          % (s["pre_idx"], s["open_idx"], s["close_idx"],
             s["pre_inv"], s["open_inv"], s["close_inv"], s.get("close_method", "?")))
    print("Frames: pre=%s open=%s close=%s, Abstand open->close=%s Frames"
          % (frame_of(s["pre_idx"]), frame_of(s["open_idx"]),
             frame_of(s["close_idx"]), s.get("gap_open_close_frames", "?")))
    print()

    def table(layer, T, Bg):
        print("%s" % layer)
        print("Vergleich                         mean_abs  pct>40  Brett vor%  nach%")
        pairs = (("pre-vs-open", T["pre"], T["open"]),
                 ("pre-vs-close", T["pre"], T["close"]),
                 ("open-vs-close", T["open"], T["close"]),
                 ("pre-vs-Hintergrund", T["pre"], Bg),
                 ("open-vs-Hintergrund", T["open"], Bg),
                 ("close-vs-Hintergrund", T["close"], Bg))
        for label, a, b in pairs:
            m, p = diff(a, b)
            print("%-32s %8.2f  %6.2f  %7.1f  %7.1f"
                  % (label, m, p, frac(a), frac(b)))
        print()

    table("HD (1280x960)", H, Hbg)
    table("8bit (640x480)", R, Rbg)

    print("Pixelmengen im Objekt-Rechteck:")
    for lay, T, Bg in (("HD", H, Hbg), ("8bit", R, Rbg)):
        obj = mask(T["pre"], Bg)
        chopen = mask(T["pre"], T["open"])
        chclose = mask(T["pre"], T["close"])
        print("%-4s Rechteck %d px | pre-vs-Bg>40=%d | davon pre-vs-open>40=%d | "
              "pre-vs-close>40=%d | pre-vs-close identisch=%d"
              % (lay, obj.size, int(obj.sum()), int((obj & chopen).sum()),
                 int((obj & chclose).sum()), int((~chclose).sum())))
    print()

    print("Mittlere Kanalwerte Objekt-Rechteck (RGB):")
    for label, A in (("HD   pre  ", H["pre"]), ("HD   open ", H["open"]),
                     ("HD   close", H["close"]), ("HD   bg   ", Hbg),
                     ("8bit pre  ", R["pre"]), ("8bit open ", R["open"]),
                     ("8bit close", R["close"]), ("8bit bg   ", Rbg)):
        print("%s %s" % (label, np.round(A.reshape(-1, 3).mean(axis=0), 1)))
    print()

    print("Kurzurteil-Zahlen pre-vs-close (Deckungsgleichheit):")
    for lay, T in (("HD", H), ("8bit", R)):
        m, p = diff(T["pre"], T["close"])
        print("%-4s mean_abs=%.2f pct>40=%.2f  (pre-vs-open mean_abs=%.2f pct>40=%.2f)"
              % (lay, m, p, *diff(T["pre"], T["open"])))


def frame_of(idx):
    p = os.path.join(D, "frames.txt")
    if not os.path.exists(p):
        return "?"
    with open(p, errors="replace") as f:
        for line in f:
            pp = line.split()
            if pp and int(pp[0]) == idx:
                for kv in pp:
                    if kv.startswith("frame="):
                        return kv.split("=", 1)[1]
    return "?"


if __name__ == "__main__":
    main()
