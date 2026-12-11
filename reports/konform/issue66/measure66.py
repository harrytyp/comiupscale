#!/usr/bin/env python3
"""Issue #66 measurement: for each dump pair in a run dir, compute in a pure
background region (game x 8..120, y 8..72, top-left plants/curtain, no actors):
  diffHR  = mean |h - r| per channel  (low ~ SD fallback: h bg == SD bg)
  diffHH1 = mean |h - previous h|     (spike on the flicker frame)
Usage: measure66.py <rundir> [frame1 frame2 ...]
"""
import re, sys, os
import numpy as np
from PIL import Image

def read_ppm(path):
    with open(path, 'rb') as f:
        magic = f.readline().strip()
        assert magic == b'P6', (path, magic)
        line = f.readline()
        while line.startswith(b'#'):
            line = f.readline()
        w, h = map(int, line.split())
        maxv = int(f.readline())
        data = np.frombuffer(f.read(), dtype=np.uint8)
    return data.reshape(h, w, 3).astype(np.int32)

rundir = sys.argv[1]
frames = {}
for l in open(os.path.join(rundir, 'dumps/frames.txt')):
    m = re.match(r'(\d+) frame=(\d+)', l)
    if m:
        frames[int(m.group(2))] = int(m.group(1))
cam = {}
for l in open(os.path.join(rundir, 'dumps/cam.txt')):
    m = re.match(r'(\d+) .*fg=([\d.]+)', l)
    if m:
        cam[int(m.group(1))] = float(m.group(2))

if len(sys.argv) > 2 and sys.argv[2] == '--all':
    bad = []
    for f in sorted(frames):
        d = frames[f]
        h = read_ppm(os.path.join(rundir, f'dumps/h{d:05d}.ppm'))
        r = read_ppm(os.path.join(rundir, f'dumps/r{d:05d}.ppm'))
        dhr = np.abs(h[8:72, 8:120] - r[8:72, 8:120]).mean()
        if dhr < 0.1:
            bad.append((f, d, round(float(dhr), 2)))
    print(f"frames={len(frames)} sd_bg_frames(diffHR_bg<0.1)={len(bad)} {bad}")
    sys.exit(0)

want = [int(x) for x in sys.argv[2:]]
if not want:
    want = sorted(frames)
print(f"{'frame':>6} {'dump':>6} {'fg%':>6} {'diffHR_bg':>10} {'diffHH1_bg':>11} {'diffHR_aktor':>12}")
for f in want:
    d = frames[f]
    h = read_ppm(os.path.join(rundir, f'dumps/h{d:05d}.ppm'))
    r = read_ppm(os.path.join(rundir, f'dumps/r{d:05d}.ppm'))
    hs = h[8:72, 8:120]
    rs = r[8:72, 8:min(120, r.shape[1])]
    hs = hs[:, :rs.shape[1]]
    dhr = np.abs(hs - rs).mean()
    if (f - 1) in frames:
        ph = read_ppm(os.path.join(rundir, f'dumps/h{frames[f-1]:05d}.ppm'))
        dhh = np.abs(hs - ph[8:72, 8:120][:, :rs.shape[1]]).mean()
    else:
        dhh = float('nan')
    aktor = h[88:312, 232:352]
    aktor_r = r[88:312, 232:min(352, r.shape[1])]
    dakt = np.abs(aktor[:, :aktor_r.shape[1]] - aktor_r).mean()
    print(f"{f:6d} {d:6d} {cam.get(d, float('nan')):6.1f} {dhr:10.2f} {dhh:11.2f} {dakt:12.2f}")
