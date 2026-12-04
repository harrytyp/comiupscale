#!/usr/bin/env python3
"""Measure key-colour ring pixels, broad green ring pixels, and visible colour distance."""
import json
import os

import cv2
import numpy as np
from PIL import Image

REPO = '/opt/data/local/comi-hd-repo'
BEFORE = os.path.join(REPO, 'hd')
AFTER = os.path.join(REPO, 'hd_candidate44')
DATASETS = {
    'objects': {
        'source': os.path.join(REPO, '.variants/extract/COMI/IMAGES/objects'),
        'stride': 1,
    },
    'objects_layers': {
        'source': os.path.join(REPO, '.variants/extract/COMI/IMAGES/objects_layers'),
        'stride': 2,
    },
}
EDGE_RADIUS = 3
KEY_DISTANCE = 20


def green(rgb):
    r, g, b = (rgb[:, :, i].astype(int) for i in range(3))
    return (g > r + 20) & (g > b + 40)


def edge_ring(alpha, radius=EDGE_RADIUS):
    solid = alpha >= 32
    er = cv2.erode(solid.astype(np.uint8), np.ones((3, 3), np.uint8))
    edge = solid & (er == 0)
    if not edge.any():
        return np.zeros_like(solid)
    dist = cv2.distanceTransform((~edge).astype(np.uint8), cv2.DIST_L2, 3)
    return (dist <= radius) & solid


def key_colour(rgb, alpha):
    border = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]])
    aborder = np.concatenate([alpha[0], alpha[-1], alpha[:, 0], alpha[:, -1]])
    if (aborder < 128).any():
        border = border[aborder < 128]
    if border.size == 0:
        return None
    uniq, counts = np.unique(border, axis=0, return_counts=True)
    key = uniq[int(counts.argmax())].astype(int)
    r, g, b = key
    if g <= r + 40 or g <= b + 40:
        return None
    return key


def measure_file(name, ds, bdir, adir):
    b = np.array(Image.open(os.path.join(bdir, name)).convert('RGBA'))
    a = np.array(Image.open(os.path.join(adir, name)).convert('RGBA'))
    if b.shape != a.shape:
        return {'file': name, 'shape_mismatch': [list(b.shape), list(a.shape)]}

    src_path = os.path.join(DATASETS[ds]['source'], name)
    srgb = np.array(Image.open(src_path).convert('RGB'))
    h, w = srgb.shape[:2]
    src_alpha = cv2.resize(b[:, :, 3], (w, h), interpolation=cv2.INTER_AREA)
    key = key_colour(srgb, src_alpha)

    gb, ga = green(b[:, :, :3]), green(a[:, :, :3])
    rb, ra = edge_ring(b[:, :, 3]), edge_ring(a[:, :, 3])
    visb, visa = b[:, :, 3] > 0, a[:, :, 3] > 0

    if key is None:
        key_ring_before = key_ring_after = 0
        exact_key_ring_before = exact_key_ring_after = 0
    else:
        db = np.sqrt(((b[:, :, :3].astype(int) - key) ** 2).sum(2)) <= KEY_DISTANCE
        da = np.sqrt(((a[:, :, :3].astype(int) - key) ** 2).sum(2)) <= KEY_DISTANCE
        key_ring_before = int((db & rb).sum())
        key_ring_after = int((da & ra).sum())
        eb = np.all(b[:, :, :3] == key, axis=2)
        ea = np.all(a[:, :, :3] == key, axis=2)
        exact_key_ring_before = int((eb & rb).sum())
        exact_key_ring_after = int((ea & ra).sum())

    stride = DATASETS[ds]['stride']
    mask = (b[:, :, 3] >= 128) & (a[:, :, 3] >= 128)
    if stride > 1:
        mask = mask[::stride, ::stride]
    if mask.any():
        bs = b[::stride, ::stride, :3].astype(np.float64)
        as_ = a[::stride, ::stride, :3].astype(np.float64)
        d = np.sqrt(((as_ - bs) ** 2).sum(2))
        delta = float(d[mask].mean())
    else:
        delta = None

    return {
        'file': name,
        'key': key.tolist() if key is not None else None,
        'green_ring_before': int((gb & rb).sum()),
        'green_ring_after': int((ga & ra).sum()),
        'key_ring_before': key_ring_before,
        'key_ring_after': key_ring_after,
        'exact_key_ring_before': exact_key_ring_before,
        'exact_key_ring_after': exact_key_ring_after,
        'green_visible_before': int((gb & visb).sum()),
        'green_visible_after': int((ga & visa).sum()),
        'ring_pixels': int(ra.sum()),
        'opaque_pixels': int(mask.sum()),
        'colour_stride': stride,
        'colour_delta': round(delta, 4) if delta is not None else None,
    }


def main():
    out = {'datasets': {}, 'rows': []}
    for ds, info in DATASETS.items():
        bdir, adir = os.path.join(BEFORE, ds), os.path.join(AFTER, ds)
        names = sorted(f for f in os.listdir(adir) if f.endswith('.png')
                       and os.path.exists(os.path.join(bdir, f)))
        rows = []
        for i, name in enumerate(names, 1):
            rows.append(measure_file(name, ds, bdir, adir))
            if i % 200 == 0:
                print(ds, i, '/', len(names), flush=True)
        out['rows'].extend(rows)
        valid = [r for r in rows if r.get('colour_delta') is not None]
        deltas = [r['colour_delta'] for r in valid]
        green_ring = [r for r in rows if r.get('green_ring_after', 0) > 0]
        key_ring_before = [r for r in rows if r.get('key_ring_before', 0) > 0]
        key_ring_after = [r for r in rows if r.get('key_ring_after', 0) > 0]
        out['datasets'][ds] = {
            'files': len(rows),
            'green_ring_before': sum(r.get('green_ring_before', 0) for r in rows),
            'green_ring_after': sum(r.get('green_ring_after', 0) for r in rows),
            'files_with_green_ring_after': len(green_ring),
            'key_ring_before': sum(r.get('key_ring_before', 0) for r in rows),
            'key_ring_after': sum(r.get('key_ring_after', 0) for r in rows),
            'exact_key_ring_before': sum(r.get('exact_key_ring_before', 0) for r in rows),
            'exact_key_ring_after': sum(r.get('exact_key_ring_after', 0) for r in rows),
            'files_with_exact_key_ring_after': sum(
                1 for r in rows if r.get('exact_key_ring_after', 0) > 0),
            'files_with_key_ring_before': len(key_ring_before),
            'files_with_key_ring_after': len(key_ring_after),
            'key_ring_after_top': sorted(
                ({'file': r['file'], 'key_ring_after': r['key_ring_after']}
                 for r in key_ring_after),
                key=lambda r: r['key_ring_after'], reverse=True)[:20],
            'green_ring_after_top': sorted(
                ({'file': r['file'], 'green_ring_after': r['green_ring_after']}
                 for r in green_ring),
                key=lambda r: r['green_ring_after'], reverse=True)[:20],
            'green_visible_before': sum(r.get('green_visible_before', 0) for r in rows),
            'green_visible_after': sum(r.get('green_visible_after', 0) for r in rows),
            'colour_delta_mean': round(float(np.mean(deltas)), 4) if deltas else None,
            'colour_delta_max': round(float(np.max(deltas)), 4) if deltas else None,
            'colour_delta_over_15': sorted(
                ({'file': r['file'], 'colour_delta': r['colour_delta']}
                 for r in valid if r['colour_delta'] > 15),
                key=lambda r: r['colour_delta'], reverse=True),
        }
    out['combined'] = {
        'files': len(out['rows']),
        'green_ring_before': sum(r.get('green_ring_before', 0) for r in out['rows']),
        'green_ring_after': sum(r.get('green_ring_after', 0) for r in out['rows']),
        'key_ring_before': sum(r.get('key_ring_before', 0) for r in out['rows']),
        'key_ring_after': sum(r.get('key_ring_after', 0) for r in out['rows']),
        'exact_key_ring_before': sum(r.get('exact_key_ring_before', 0) for r in out['rows']),
        'exact_key_ring_after': sum(r.get('exact_key_ring_after', 0) for r in out['rows']),
        'green_visible_before': sum(r.get('green_visible_before', 0) for r in out['rows']),
        'green_visible_after': sum(r.get('green_visible_after', 0) for r in out['rows']),
    }
    path = os.path.join(REPO, 'reports/konform/keyfill-pack/messung.json')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as fh:
        json.dump(out, fh, indent=2)
    print(json.dumps({k: v for k, v in out.items() if k != 'rows'}, indent=2))


if __name__ == '__main__':
    main()
