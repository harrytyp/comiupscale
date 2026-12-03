#!/usr/bin/env python3
"""Issue #34: woher kommen die Alpha-Sprenkel?

Messungen:
1. Quell-PNGs im Original-ZIP: gibt es dort ueberhaupt Alpha/tRNS?
2. Anteil der Sprenkelpixel, die in der Farbmaske des historischen
   Alpha-Schritts add_object_alpha_v6.py liegen (greenish | near_bg < 80).
3. ESRGAN-Pfad: upscale_esrgan.py erzeugt RGB (3 Kanaele), Alpha kommt aus
   der Quellmaske/Contour, nicht aus dem Modell.
4. Vergleich der rohen Neu-Upscale-Ausgabe (.pipeline/reupscale/out) mit dem
   ausgelieferten Pack.
"""
import io
import os
import sys
import zipfile
from collections import Counter

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from add_object_alpha_v6 import has_green_border  # noqa: E402

HD = '/opt/data/local/comi-hd-repo/hd/objects'
SRC_ZIP = '/opt/data/dist/comi-original-assets.zip'
RAW = '/opt/data/local/comi-hd-repo/.pipeline/reupscale/out'
S8 = np.ones((3, 3), dtype=np.uint8)


def kleine_loecher(alpha):
    lab, n = ndimage.label(alpha == 0, structure=S8)
    sizes = np.bincount(lab.ravel(), minlength=n + 1)
    border = set(np.unique(lab[0, :])) | set(np.unique(lab[-1, :]))
    border |= set(np.unique(lab[:, 0])) | set(np.unique(lab[:, -1]))
    comps = [i for i in range(1, n + 1) if i not in border and sizes[i] < 64]
    return np.isin(lab, comps), len(comps), int(sizes[comps].sum()) if comps else 0


def v6_farbmaske(arr):
    r, g, b = arr[:, :, 0].astype(int), arr[:, :, 1].astype(int), arr[:, :, 2].astype(int)
    greenish = (g > 100) & (g > r * 1.1) & (b < 120)
    h, w = arr.shape[:2]
    border = []
    for x in range(w):
        border += [arr[0, x, :3].tobytes(), arr[h - 1, x, :3].tobytes()]
    for y in range(h):
        border += [arr[y, 0, :3].tobytes(), arr[y, w - 1, :3].tobytes()]
    bg = np.frombuffer(Counter(border).most_common(1)[0][0], dtype=np.uint8).astype(int)
    near_bg = np.abs(arr[:, :, :3].astype(int) - bg).sum(axis=2) < 80
    return greenish | near_bg


def main():
    with zipfile.ZipFile(SRC_ZIP) as z:
        for name in ('objects/0000_foreign-placard-object_0000.png',
                     'objects/0000_stage-broken-dishes_0000.png'):
            im = Image.open(io.BytesIO(z.read(name)))
            print('%s: mode=%s transparency=%r alpha=%s'
                  % (name, im.mode, im.info.get('transparency'),
                     'ja' if 'A' in im.mode else 'nein'))

    gesamt = treffer = dateien = voll = 0
    for name in sorted(os.listdir(HD)):
        if not name.endswith('.png'):
            continue
        arr = np.array(Image.open(os.path.join(HD, name)).convert('RGBA'))
        hm, n, px = kleine_loecher(arr[:, :, 3])
        if not n:
            continue
        dateien += 1
        f = v6_farbmaske(arr)
        c = int((hm & f).sum())
        gesamt += px
        treffer += c
        if c >= px * 0.99:
            voll += 1
        if name == '0087_foreign-placard-object_0000.png':
            print('placard: %d Sprenkel/%d px, davon in v6-Farbmaske %d (%.1f%%), green_border=%s'
                  % (n, px, c, 100.0 * c / px, has_green_border(arr)))
    print('Dateien mit Sprenkeln: %d' % dateien)
    print('Sprenkelpixel: %d, davon in v6-Farbmaske: %d (%.1f%%)'
          % (gesamt, treffer, 100.0 * treffer / gesamt))
    print('Dateien, bei denen >=99%% der Sprenkel in der v6-Farbmaske liegen: %d/%d'
          % (voll, dateien))

    raw_dateien = raw_mit = 0
    for name in sorted(os.listdir(HD)):
        hp = os.path.join(HD, name)
        if not name.endswith('.png'):
            continue
        arr = np.array(Image.open(hp).convert('RGBA'))
        _, n, _ = kleine_loecher(arr[:, :, 3])
        if not n:
            continue
        # Rohname im Pipeline-Ordner traegt 0000_ statt des Raumprefix.
        raw_name = '0000_' + name.split('_', 1)[1]
        rp = os.path.join(RAW, raw_name)
        if not os.path.exists(rp):
            continue
        raw_dateien += 1
        ra = np.array(Image.open(rp).convert('RGBA'))
        _, rn, _ = kleine_loecher(ra[:, :, 3])
        if rn:
            raw_mit += 1
    print('Aktueller Upscaler-Lauf (Sep 25) vorhanden fuer %d der Sprenkeldateien; '
          'davon mit eigenen Sprenkeln: %d' % (raw_dateien, raw_mit))


if __name__ == '__main__':
    main()
