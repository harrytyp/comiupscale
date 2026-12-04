#!/usr/bin/env python3
"""Third pass on the green key fringe (issue #38).

Extends measure_green2.py: runs over all 982 shipped object textures and
compares the old broad filter (per-channel distance 80 plus saturated green)
with the narrowed euclidean key filters at distance 20 and 12. For every room
it reports files, edge pixels, old, key<20 and key<12. Two control textures are
printed in detail; for the room 9 hook the key<20 pixels are mapped back to the
original cel to separate upscaler halo (source transparent) from image content.

Key colour, edge pixel definition and the mapping back to the original cels are
unchanged from measure_green2.py.

Run with the upscale venv:
  /opt/data/local/comi-hd-repo/.venv-upscale/bin/python \
      /opt/data/worktrees/comi-c/reports/konform/issue38/green3/measure_green3.py
"""
import json
import os
from collections import defaultdict

import numpy as np
from PIL import Image

ROOT = '/opt/data/worktrees/comi-c'
HD = os.path.join(ROOT, 'hd/objects')
RAW = '/opt/data/local/comi-hd-repo/.pipeline/reupscale/raw'
MAP = json.load(open(os.path.join(ROOT, 'hd/object_map.json')))
OLD_DIST = 80
DISTS = (20, 12)

rawidx = defaultdict(list)
for f in os.listdir(RAW):
    if f.endswith('.png') and not f.startswith('.done'):
        rawidx[f.split('_', 1)[1]].append(f)


def load_raw(name):
    for f in rawidx.get(name.split('_', 1)[1], []):
        p = os.path.join(RAW, f)
        try:
            im = Image.open(p)
        except Exception:
            continue
        w, h = im.size
        if (h * 4, w * 4) == hdshape:
            return im, p
    return None, None


def edge_mask(alpha):
    tr = alpha < 32
    op = alpha >= 32
    nb = np.zeros_like(tr)
    nb[1:] |= tr[:-1]
    nb[:-1] |= tr[1:]
    nb[:, 1:] |= tr[:, :-1]
    nb[:, :-1] |= tr[:, 1:]
    return op & nb


def key_of(a):
    h, w = a.shape[:2]
    b = np.concatenate([a[0, :, :4], a[-1, :, :4], a[:, 0, :4], a[:, -1, :4]])
    tr = b[b[:, 3] == 0]
    if not len(tr):
        return None, 0
    u, c = np.unique(tr[:, :3], axis=0, return_counts=True)
    i = int(c.argmax())
    return u[i].astype(int), int(c[i])


def old_filter(rgb, key):
    if key is None:
        return np.zeros(rgb.shape[:2], dtype=bool)
    kr, kg, kb = key
    r, g, b = rgb[:, :, 0].astype(int), rgb[:, :, 1].astype(int), rgb[:, :, 2].astype(int)
    if kg <= kr + 40 or kg <= kb + 40:
        return np.zeros(rgb.shape[:2], dtype=bool)
    return ((g > r + 20) & (g > b + 40) &
            (abs(r - kr) <= OLD_DIST) & (abs(g - kg) <= OLD_DIST) & (abs(b - kb) <= OLD_DIST))


def key_filter(rgb, key, dist):
    if key is None:
        return np.zeros(rgb.shape[:2], dtype=bool)
    kr, kg, kb = key
    if kg <= kr + 40 or kg <= kb + 40:
        return np.zeros(rgb.shape[:2], dtype=bool)
    r, g, b = rgb[:, :, 0].astype(int), rgb[:, :, 1].astype(int), rgb[:, :, 2].astype(int)
    return (((r - kr) ** 2 + (g - kg) ** 2 + (b - kb) ** 2) <= dist * dist)


def run_passes(alpha, pred, max_passes=2):
    """Emulate removeGreenFringe: collect candidates, clear, repeat on neighbours."""
    h, w = alpha.shape
    free = alpha.copy()
    cand = pred & (free >= 32) & edge_mask(free)
    cleared = np.zeros_like(cand)
    for p in range(max_passes):
        if not cand.any():
            break
        cleared |= cand
        free[cand] = 0
        if p + 1 >= max_passes:
            break
        nxt = np.zeros_like(cand)
        ys, xs = np.nonzero(cand)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ny, nx = ys + dy, xs + dx
            ok = (ny >= 0) & (ny < h) & (nx >= 0) & (nx < w)
            nxt[ny[ok], nx[ok]] = True
        cand = nxt & (free >= 32) & edge_mask(free) & pred
    return cleared


roomof = {}
for oid, v in MAP.items():
    for room, rd in v.get('rooms', {}).items():
        for st in rd.get('state_files', {}).values():
            for n in st:
                roomof.setdefault(n, room)

files = sorted(f for f in os.listdir(HD) if f.endswith('.png'))
room_rows = defaultdict(lambda: defaultdict(int))
detail = {}
hook_points = {}
records = []


def raw_bg(im):
    sa = np.array(im)
    u, c = np.unique(sa, return_counts=True)
    return sa, u[int(c.argmax())]


for name in files:
    a = np.array(Image.open(os.path.join(HD, name)).convert('RGBA'))
    hdshape = a.shape[:2]
    em = edge_mask(a[:, :, 3])
    rgb = a[:, :, :3]
    key, kc = key_of(a)
    old = run_passes(a[:, :, 3], old_filter(rgb, key))
    clears = {}
    for d in DISTS:
        clears[d] = run_passes(a[:, :, 3], key_filter(rgb, key, d))
    room = roomof.get(name, '?')
    agg = room_rows[room]
    agg['files'] += 1
    if em.any():
        agg['files_edge'] += 1
        agg['edge'] += int(em.sum())
    agg['old'] += int(old.sum())
    for d in DISTS:
        agg['key%d' % d] += int(clears[d].sum())
    records.append((name, room, int(em.sum()), int(old.sum()),
                    int(clears[20].sum()), int(clears[12].sum())))

    base = name.rsplit('_', 1)[0]
    if base in ('0023_clearing-b-rubber-tree-anim-obj', '0009_hook-object'):
        detail[base] = {
            'file': name,
            'edge': int(em.sum()),
            'old': int(old.sum()),
            'key20': int(clears[20].sum()),
            'key12': int(clears[12].sum()),
            'key': None if key is None else key.tolist(),
        }
        if base == '0009_hook-object':
            hook_points = {'clears': clears, 'key': key}


print('## Messung gruener Saum, alle 982 Objekttexturen')
print('old = DIST 80, gesaettigt gruen, 2 Durchgaenge')
print('key<20 / key<12 = euklidischer RGB-Abstand zum Schluessel, 2 Durchgaenge')
print()
print('Raum\tDateien\tmit_Rand\tRandpunkte\told\tkey<20\tkey<12')
total = defaultdict(int)
for room in sorted(room_rows, key=lambda x: int(x) if x.isdigit() else 999):
    a = room_rows[room]
    print('%s\t%d\t%d\t%d\t%d\t%d\t%d' % (
        room, a['files'], a['files_edge'], a['edge'], a['old'], a['key20'], a['key12']))
    for k, v in a.items():
        total[k] += v
print('Summe\t%d\t%d\t%d\t%d\t%d\t%d' % (
    total['files'], total['files_edge'], total['edge'], total['old'],
    total['key20'], total['key12']))

print()
print('## Kontrollpunkte')
for base in ('0023_clearing-b-rubber-tree-anim-obj', '0009_hook-object'):
    d = detail.get(base)
    print('%s: Datei=%s Randpunkte=%d old=%d key<20=%d key<12=%d key=%s' % (
        base, d['file'] if d else '-', d['edge'] if d else 0, d['old'] if d else 0,
        d['key20'] if d else 0, d['key12'] if d else 0, d['key'] if d else None))

# Origin of the hook key pixels in the original cel.
name = detail['0009_hook-object']['file']
a = np.array(Image.open(os.path.join(HD, name)).convert('RGBA'))
hdshape = a.shape[:2]
im, rawpath = load_raw(name)
print()
print('## Haken: Herkunft der key-Punkte im Original-Cel')
print('HD=%s Original=%s' % (name, rawpath))
if im is None:
    print('Original-Cel nicht gefunden')
else:
    sa, bg = raw_bg(im)
    for d in DISTS:
        ys, xs = np.nonzero(hook_points['clears'][d])
        sy = np.clip(ys // 4, 0, sa.shape[0] - 1)
        sx = np.clip(xs // 4, 0, sa.shape[1] - 1)
        src_tr = sa[sy, sx] == bg
        print('key<%d: Punkte=%d Quelle_transparent/Halo=%d Quelle_Bildinhalt=%d' % (
            d, len(xs), int(src_tr.sum()), int((~src_tr).sum())))

print()
print('## Dateien mit old>0 und key<20')
old_recs = [r for r in records if r[3] > 0]
lose_clean = [r for r in old_recs if r[4] == 0]
rest = [r for r in old_recs if r[4] > 0]
print('old-Dateien=%d davon_key20_null=%d davon_key20_Rest=%d' % (
    len(old_recs), len(lose_clean), len(rest)))
for r in sorted(rest, key=lambda x: -x[4]):
    print('Rest\t%s\tRaum %s\told=%d\tkey<20=%d' % (r[0], r[1], r[3], r[4]))
