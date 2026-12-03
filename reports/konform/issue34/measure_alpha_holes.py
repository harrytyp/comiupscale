#!/usr/bin/env python3
"""Issue #34 Vermessung: kleine Alpha-0-Innenloecher in HD-Objekttexturen.

Definition laut Issue:
- Alpha-Kanal == 0
- zusammenhaengender Bereich (Standard: 4-Nachbarschaft; --conn 8 optional)
- Bereich haengt NICHT am Bildrand (kein Pixel auf x/y == 0 bzw. w-1/h-1)
- Flaecheninhalt < 64 Pixel

Aufruf:
    python measure_alpha_holes.py <PNG-Ordner | ZIP> [--prefix objects/] [--conn 4|8]
                                  [--max-hole 64] [--list] [--csv DATEI]
"""
import argparse, glob, io, os, sys, zipfile
import numpy as np
from PIL import Image
from scipy import ndimage

S4 = np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], dtype=np.uint8)
S8 = np.ones((3, 3), dtype=np.uint8)


def measure_alpha(alpha, struct, max_hole):
    """(Anzahl kleiner Innenloecher, Summe ihrer Pixel, Anzahl grosser Innenloecher)."""
    zero = (alpha == 0)
    if not zero.any():
        return 0, 0, 0
    lab, n = ndimage.label(zero, structure=struct)
    if n == 0:
        return 0, 0, 0
    sizes = np.bincount(lab.ravel(), minlength=n + 1)
    border_ids = set(np.unique(lab[0, :])) | set(np.unique(lab[-1, :]))
    border_ids |= set(np.unique(lab[:, 0])) | set(np.unique(lab[:, -1]))
    small_n = small_px = big_n = 0
    for i in range(1, n + 1):
        if i in border_ids:
            continue
        area = int(sizes[i])
        if area < max_hole:
            small_n += 1
            small_px += area
        else:
            big_n += 1
    return small_n, small_px, big_n


def iter_images(source, prefix):
    if os.path.isdir(source):
        for p in sorted(glob.glob(os.path.join(source, '*.png'))):
            with Image.open(p) as im:
                yield os.path.basename(p), np.array(im.convert('RGBA'))[:, :, 3]
    else:
        with zipfile.ZipFile(source) as z:
            for name in sorted(z.namelist()):
                if not name.lower().endswith('.png'):
                    continue
                if prefix and not name.startswith(prefix):
                    continue
                with Image.open(io.BytesIO(z.read(name))) as im:
                    yield name, np.array(im.convert('RGBA'))[:, :, 3]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('source')
    ap.add_argument('--prefix', default='')
    ap.add_argument('--conn', type=int, default=4, choices=(4, 8))
    ap.add_argument('--max-hole', type=int, default=64)
    ap.add_argument('--list', action='store_true')
    ap.add_argument('--csv')
    args = ap.parse_args()
    struct = S4 if args.conn == 4 else S8

    total = files = px = 0
    per_file = []
    for name, alpha in iter_images(args.source, args.prefix):
        total += 1
        c, p, big = measure_alpha(alpha, struct, args.max_hole)
        if c:
            files += 1
            px += p
            per_file.append((name, c, p, big))
    print(f"Quelle: {args.source}" + (f" (prefix {args.prefix})" if args.prefix else ""))
    print(f"Bilder: {total}")
    print(f"Konnektivitaet: {args.conn}, Schwelle: < {args.max_hole} px")
    print(f"Dateien mit Sprenkeln: {files}")
    print(f"Sprenkelpixel gesamt: {px}")
    if args.list:
        for name, c, p, big in sorted(per_file, key=lambda t: -t[2]):
            print(f"  {name}: {c} Loecher, {p} px, {big} gross")
    if args.csv:
        with open(args.csv, 'w') as fh:
            fh.write('file,small_holes,small_px,big_holes\n')
            for name, c, p, big in sorted(per_file, key=lambda t: t[0]):
                fh.write(f'{os.path.basename(name)},{c},{p},{big}\n')
    return files, px


if __name__ == '__main__':
    main()
