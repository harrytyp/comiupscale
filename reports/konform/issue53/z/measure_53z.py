#!/usr/bin/env python3
"""Issue #53z: INVBOARD/obj114 und Oeffnungs-Skripte nachrechnen.

Beispiele (aus reports/konform/issue53):
    python3 z/measure_53z.py board x/dumps_slot04/hd_state.log
    python3 z/measure_53z.py script x/dumps_slot04/hd_state.log 126 140
    python3 z/measure_53z.py diff x/dumps_slot04/r00040.ppm x/dumps_slot04/r00042.ppm
"""
import re
import sys

import numpy as np
from PIL import Image

RE_BOARD = re.compile(
    r"F=(\d+) INVBOARD obj114 vis=(\d+) sw=(\d+) sh=(\d+) need=(\d+) "
    r"invActive=(\d+) invOpen=(\d+) room=(\d+) userPut=(\d+) frame=(\d+)")
RE_RUN = re.compile(r"F=(\d+) INVOPEN runScript n=(\d+) global=(\d+)")
RE_V312 = re.compile(r"F=(\d+) INVOPEN WRITE var=312 old=(\d+) new=(\d+)")


def board(path):
    groups = {}
    for line in open(path, "r", errors="replace"):
        m = RE_BOARD.search(line)
        if not m:
            continue
        f, vis, sw, sh, need, act, opn, room, up, fr = map(int, m.groups())
        assert need == sw * sh // 4, line.strip()
        g = groups.setdefault((room, sw, sh, need), [0, vis, vis, 0, set()])
        g[0] += 1
        g[1] = min(g[1], vis)
        g[2] = max(g[2], vis)
        g[3] += act
        g[4].add(up)
    print("room  sw   sh   need   n     vis_min  vis_max  active userPut")
    for (room, sw, sh, need), (n, vmin, vmax, act, ups) in sorted(groups.items()):
        print("%4d %4d %4d %6d %5d %8d %8d %6d %s" %
              (room, sw, sh, need, n, vmin, vmax, act,
               "/".join(str(u) for u in sorted(ups))))


def script(path, f0, f1):
    for line in open(path, "r", errors="replace"):
        m = RE_RUN.search(line)
        if m and f0 <= int(m.group(1)) <= f1:
            print(line.rstrip())
            continue
        m = RE_V312.search(line)
        if m and f0 <= int(m.group(1)) <= f1:
            print(line.rstrip())


def diff(a_path, b_path):
    a = np.asarray(Image.open(a_path).convert("RGB")).astype(np.int16)
    b = Image.open(b_path).convert("RGB")
    if b.size != (a.shape[1], a.shape[0]):
        b = b.resize((a.shape[1], a.shape[0]), Image.BICUBIC)
    b = np.asarray(b).astype(np.int16)
    d = np.abs(a - b)
    print("%s vs %s size=%dx%d mean_abs=%.2f pixels_gt40=%.2f%%" %
          (a_path, b_path, a.shape[1], a.shape[0], float(d.mean()),
           100.0 * float((d.max(axis=2) > 40).mean())))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "board":
        board(sys.argv[2])
    elif cmd == "script":
        script(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
    elif cmd == "diff":
        diff(sys.argv[2], sys.argv[3])
    else:
        raise SystemExit("unbekannt: " + cmd)
