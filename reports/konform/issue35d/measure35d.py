#!/usr/bin/env python3
"""Issue #35d: Magenta-Anteil und Deckung der Cursor-Bilder messen."""
from pathlib import Path
from PIL import Image
import numpy as np

HERE = Path(__file__).resolve().parent
FILES = {
    'raw_alt_1x': Path('/opt/data/local/comi-hd-repo/.pipeline/reupscale/raw/0000_system-cursor-icon_0000.png'),
    'raw_neu_1x': HERE / 'frames/0003_system-cursor-icon_0000_orig.png',
    'out_neu_4x': HERE / 'upscaled/0003_system-cursor-icon_0000_orig.png',
    'hd_installiert_4x': Path('/opt/data/local/comi-hd-final/hd/objects/0003_system-cursor-icon_0000.png'),
    'alt_falsches_alpha_4x': Path('/opt/data/local/comi-hd-repo/.pipeline/reupscale/out_falsches_alpha_153910/0003_system-cursor-icon_0000.png'),
}


def stats(path):
    im = Image.open(path)
    rgba = np.array(im.convert('RGBA'))
    rgb = rgba[:, :, :3].astype(int)
    alpha = rgba[:, :, 3]
    magenta = (rgb[:, :, 0] > 150) & (rgb[:, :, 2] > 100) & (rgb[:, :, 1] < 90)
    opaque = alpha > 0
    ys, xs = np.nonzero(opaque)
    bbox = (int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())) if len(xs) else None
    transparent_rgb = rgb[~opaque]
    return {
        'path': str(path), 'size': '%dx%d' % im.size, 'mode': im.mode,
        'pixels': int(alpha.size), 'opaque': int(opaque.sum()),
        'magenta_rgb': int(magenta.sum()), 'magenta_opaque': int((magenta & opaque).sum()),
        'magenta_share_pct': 100.0 * int(magenta.sum()) / alpha.size,
        'opaque_share_pct': 100.0 * int(opaque.sum()) / alpha.size,
        'bbox': bbox,
        'mean_rgb': tuple(round(float(v), 1) for v in rgb.reshape(-1, 3).mean(0)),
        'mean_rgb_opaque': tuple(round(float(v), 1) for v in rgb[opaque].mean(0)) if opaque.any() else None,
        'transparent_rgb_nonzero': int(np.any(transparent_rgb != 0, axis=1).sum()) if len(transparent_rgb) else 0,
    }


if __name__ == '__main__':
    for name, path in FILES.items():
        if not path.exists():
            print(name, 'FEHLT', path)
            continue
        s = stats(path)
        print('[%s] %s' % (name, s['path']))
        print('  size=%s opaque=%d/%d (%.2f%%) magenta_rgb=%d (%.2f%%) magenta_opaque=%d bbox=%s' % (
            s['size'], s['opaque'], s['pixels'], s['opaque_share_pct'],
            s['magenta_rgb'], s['magenta_share_pct'], s['magenta_opaque'], s['bbox']))
        print('  mean_rgb=%s mean_rgb_opaque=%s transparent_rgb_nonzero=%d' % (
            s['mean_rgb'], s['mean_rgb_opaque'], s['transparent_rgb_nonzero']))
