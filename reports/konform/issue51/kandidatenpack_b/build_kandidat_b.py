#!/usr/bin/env python3
"""Issue 51, Kandidat B fuer Kostuem 0013_AKOS_0063.

Regel (deterministisch, nur PIL/numpy):
  - Alpha-Kanal 1:1 aus der Produktionsdatei (bitgleich).
  - Pixel mit Alpha 255: RGB exakt aus der Produktionsdatei (keine Aufhellung).
  - Pixel mit Alpha < 255: RGB = 0, Alpha unveraendert.

Quelle : hd/costumes/LFLF_0013_AKOS_0063_aframe_*.png      (Produktionspack)
Ziel   : reports/konform/issue51/kandidatenpack_b/costumes/  (Kandidat B)

Zusaetzlich wird reports/konform/issue51/kandidatenpack_b/asset_check.json
geschrieben: je Frame SHA-256 des Alpha-Kanals, SHA-256 der deckenden RGB,
Alpha-Histogramm und Mittel der deckenden RGB. Damit ist der Nachweis in
BEFUND_51b.md reproduzierbar.

Aufruf:
    cd /opt/data/worktrees/comi-c
    python3 reports/konform/issue51/kandidatenpack_b/build_kandidat_b.py
"""
import glob
import hashlib
import json
import os
import re

import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
LANE = os.path.abspath(os.path.join(BASE, '..', '..', '..', '..'))
SRC = os.path.join(LANE, 'hd', 'costumes')
DST = os.path.join(BASE, 'costumes')
PATTERN = 'LFLF_0013_AKOS_0063_aframe_*.png'


def sha(arr):
    return hashlib.sha256(np.ascontiguousarray(arr).tobytes()).hexdigest()


def frame_no(path):
    return int(re.search(r'_aframe_(\d+)\.png$', path).group(1))


def frac(sel):
    return float(sel.mean()) if sel.size else 0.0


def main():
    os.makedirs(DST, exist_ok=True)
    srcs = sorted(glob.glob(os.path.join(SRC, PATTERN)), key=frame_no)
    assert len(srcs) == 84, len(srcs)

    checks = []
    for src in srcs:
        im = Image.open(src).convert('RGBA')
        arr = np.asarray(im)
        alpha = arr[:, :, 3].copy()
        rgb = arr[:, :, :3].copy()

        opaque = alpha == 255
        out = np.zeros_like(arr)
        out[:, :, 3] = alpha
        out[opaque, :3] = rgb[opaque]

        name = os.path.basename(src)
        dst = os.path.join(DST, name)
        Image.fromarray(out, 'RGBA').save(dst)

        # Rueckgelesene Datei gegen die Quelle pruefen (bitgleich, nicht nur im RAM).
        back = np.asarray(Image.open(dst).convert('RGBA'))
        b_alpha = back[:, :, 3]
        b_rgb = back[:, :, :3]
        assert np.array_equal(b_alpha, alpha), name
        assert sha(b_alpha) == sha(alpha), name
        assert np.array_equal(b_rgb[opaque], rgb[opaque]), name
        assert sha(b_rgb[opaque]) == sha(rgb[opaque]), name
        assert not b_rgb[~opaque].any(), name

        checks.append({
            'file': name,
            'size': list(im.size),
            'alpha_sha256': sha(alpha),
            'opaque_rgb_sha256': sha(rgb[opaque]),
            'alpha_bitgleich': bool(np.array_equal(b_alpha, alpha)),
            'opaque_rgb_bitgleich': bool(np.array_equal(b_rgb[opaque], rgb[opaque])),
            'nonopaque_rgb_null': bool(not b_rgb[~opaque].any()),
            'alpha_gt0_frac': float((alpha > 0).mean()),
            'alpha_0_frac': float((alpha == 0).mean()),
            'alpha_255_frac': float((alpha == 255).mean()),
            'alpha_mid_frac': float(((alpha > 0) & (alpha < 255)).mean()),
            'opaque_mean_rgb': [float(x) for x in rgb[opaque].mean(axis=0)],
            'transp_white_frac': frac(rgb[alpha == 0].min(axis=1) > 200),
            'mid_white_frac': frac(rgb[(alpha > 0) & (alpha < 255)].min(axis=1) > 200),
        })

    with open(os.path.join(BASE, 'asset_check.json'), 'w') as fh:
        json.dump({'pattern': PATTERN, 'frames': checks}, fh, indent=1)

    print('gebaut:', len(checks), 'Frames ->', DST)


if __name__ == '__main__':
    main()
