#!/usr/bin/env python3
# Issue #56c: Cursor-Rechteck eines Dumps gegen das HD-Icon-Asset messen.
# Aufruf: messung_56c.py <run_dir> <dump_idx>
#   run_dir = reports/konform/issue56c/before (oder after)
#   dump_idx = 97 -> h00097.ppm/r00097.ppm
# Liest hd_state.log/frames.txt im run_dir; aendert nichts.
from PIL import Image
import numpy as np
import os
import re
import sys

OBJ = 118
ASSET118 = '/opt/data/local/comi-hd-repo/release/linux/game/hd/objects/0003_skeleton-arm-icon-object_0000.png'
ASSET105 = '/opt/data/local/comi-hd-repo/release/linux/game/hd/objects/0003_system-cursor-icon_0000.png'


def L(p):
    return np.asarray(Image.open(p).convert('RGB')).astype(float)


def blockfrac(arr, bs):
    H, W, _ = arr.shape
    H -= H % bs
    W -= W % bs
    b = arr[:H, :W].reshape(H // bs, bs, W // bs, bs, 3)
    ref = b[:, 0:1, :, 0:1, :]
    same = (b == ref).all(-1)
    return float(same.mean()), float(same.all(axis=(1, 3)).mean())


def edge(arr):
    g = arr.mean(2)
    return float(np.abs(np.diff(g, axis=1)).mean()), float(np.abs(np.diff(g, axis=0)).mean())


def down_asset(path):
    a = np.asarray(Image.open(path).convert('RGBA')).astype(float)
    H = a.shape[0] - a.shape[0] % 2
    W = a.shape[1] - a.shape[1] % 2
    rgb = a[:H, :W, :3].reshape(H // 2, 2, W // 2, 2, 3).mean((1, 3))
    opak = a[:H, :W, 3].reshape(H // 2, 2, W // 2, 2).all((1, 3))
    return rgb, opak


def pv(run_dir, name):
    # Laufverzeichnis (dumps/...) oder kompaktes proof/-Verzeichnis (flach).
    for cand in (os.path.join(run_dir, 'dumps', name), os.path.join(run_dir, name)):
        if os.path.exists(cand):
            return cand
    raise SystemExit('fehlt: %s' % name)


def rect_from_log(run_dir, dump_idx):
    frames = {}
    fp = pv(run_dir, 'frames.txt')
    with open(fp) as f:
        for line in f:
            m = re.match(r'(\d+)\s+frame=(\d+)', line)
            if m:
                frames[int(m.group(1))] = int(m.group(2))
    frame = frames[dump_idx]
    sets, traces, hds = [], [], []
    logp = pv(run_dir, 'hd_state.log') if os.path.exists(
        os.path.join(run_dir, 'hd_state.log')) else pv(run_dir, 'log.txt')
    with open(logp, errors='replace') as f:
        for line in f:
            if not line.startswith('F=%d ' % frame):
                continue
            if 'CURSOR_SET' in line:
                sets.append(line.strip())
            if 'CURSOR_TRACE' in line:
                traces.append(line.strip())
            if 'CURSOR_HD' in line:
                hds.append(line.strip())
    return frame, sets, traces, hds


def main():
    run_dir = sys.argv[1]
    idx = int(sys.argv[2])
    frame, sets, traces, hds = rect_from_log(run_dir, idx)
    print('== run=%s dump=%05d frame=%d ==' % (run_dir, idx, frame))
    for s in sets[-1:]:
        print('LOG', s)
    for s in traces[-1:]:
        print('LOG', s)
    for s in hds[-1:]:
        print('LOG', s)

    # Cursor-Rechteck in PPM-Koordinaten: CURSOR_TRACE/CURSOR_HD nennen interne
    # Komposit-Koordinaten (4x SD); PPM ist 2x SD, also /2.
    m = re.search(r'rect=\((-?\d+),(-?\d+),(\d+)x(\d+)\)', traces[-1]) if traces else None
    if m:
        rx, ry, rw, rh = [int(x) // 2 for x in m.groups()]
    elif hds:
        m = re.search(r'hdPos=\((-?\d+),(-?\d+)\) sz=\((\d+)x(\d+)\)', hds[-1])
        rx, ry, rw, rh = [int(x) // 2 for x in m.groups()]
    else:
        raise SystemExit('kein rect in CURSOR_TRACE/CURSOR_HD')
    print('Cursor-Rechteck PPM = (%d,%d) %dx%d' % (rx, ry, rw, rh))

    h = L(pv(run_dir, 'h%05d.ppm' % idx))
    rect = h[ry:ry + rh, rx:rx + rw]
    print('Blockigkeit Rechteck: 2x2 pixel=%.3f voll=%.3f | 4x4 pixel=%.3f voll=%.3f'
          % (blockfrac(rect, 2) + blockfrac(rect, 4)))
    print('Kantenenergie Rechteck: gx=%.2f gy=%.2f' % edge(rect))

    for name, path in [('obj=118 skeleton-arm-icon', ASSET118),
                       ('obj=105 system-cursor', ASSET105)]:
        rgb, opak = down_asset(path)
        # Asset an derselben Stelle einsetzen, an der der Cursor gezeichnet wurde.
        ax, ay = 0, 0
        H = min(rh, rgb.shape[0])
        W = min(rw, rgb.shape[1])
        reg = rect[ay:ay + H, ax:ax + W]
        exp = rgb[:H, :W]
        op = opak[:H, :W]
        err = np.abs(reg - exp).max(2)
        print('gegen %s (Asset %dx%d, PPM %dx%d):'
              % (name, Image.open(path).size[0], Image.open(path).size[1], W, H))
        print('  opake Pixel exakt (<3) = %.4f   MAE = %.2f   opake Pixel = %d'
              % (float((err[op] < 3).mean()), float(np.abs(reg - exp)[op].mean()), int(op.sum())))


if __name__ == '__main__':
    main()
