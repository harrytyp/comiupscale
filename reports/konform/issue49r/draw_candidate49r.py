#!/usr/bin/env python3
"""Scharfer Cursor-Kandidat in Ist-Groesse fuer Issue #49r.

Die SD-Glyphe ist 16x19 Pixel gross (deckend 173 px, bbox 27,16-42,34 in der
80x56-Flaeche). Als harte 4x-Neuzeichnung ergibt das exakt 64x76 Pixel an
x=108/y=64, also dieselbe deckende bbox wie das Ist-Asset
hd/objects/0003_system-cursor-icon_0000.png.

Gezeichnet wird blockweise aus der unten eingetragenen SD-Silhouette:
schwarze Kontur innen, Fuellung weiss bzw. (255,20,0), harte Kanten, keine
Filter-Upscale-Strecke. hd/ bleibt unberuehrt.

Aufruf:  python3 draw_candidate49r.py
"""
import os
from PIL import Image

W, H = 320, 224
BX0, BY0 = 108, 64
CELL = 4

# SD-Silhouette (deckend), 16 Spalten x 19 Zeilen, aus der SD-Form gemessen.
SD_OUTER = [
    "....#...........",
    "...###.....#....",
    "..####....###...",
    ".#####....####..",
    "######....####..",
    "#######..######.",
    "#######..#######",
    ".###############",
    "....###########.",
    "......#####.....",
    "....#######.....",
    "...#########....",
    ".##############.",
    "#######..#######",
    "#######..#######",
    ".#####....#####.",
    "..####....####..",
    "...###....###...",
    "....#......#....",
]

# Fuellung (nicht schwarz) derselben SD-Flaeche, 16x19.
SD_FILL = [
    "................",
    "....O...........",
    "...OO......O....",
    "..OOO......OO...",
    ".OOOO......OO...",
    ".OOOOO....OOOO..",
    "....OO....OOOOO.",
    "......O..OO.....",
    ".......OO.......",
    ".......OO.......",
    "......O..O......",
    "....OOO..OO.....",
    "...OOO....OO....",
    ".OOOO....OOOOO..",
    "..OOO......OOO..",
    "...OO......OO...",
    "....O......O....",
    "................",
    "................",
]

assert len(SD_OUTER) == 19 and all(len(r) == 16 for r in SD_OUTER)
assert len(SD_FILL) == 19 and all(len(r) == 16 for r in SD_FILL)

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   '..', '..', '..', 'hd_candidate49r', 'objects')


def render(fill_rgb):
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    px = img.load()
    for sy in range(19):
        for sx in range(16):
            outer = SD_OUTER[sy][sx] == '#'
            if not outer:
                continue
            fill = SD_FILL[sy][sx] == 'O'
            rgb = fill_rgb if fill else (0, 0, 0)
            for dy in range(CELL):
                for dx in range(CELL):
                    px[BX0 + sx * CELL + dx, BY0 + sy * CELL + dy] = (
                        rgb[0], rgb[1], rgb[2], 255)
    return img


def bbox(img):
    return img.getchannel('A').getbbox()


def main():
    os.makedirs(OUT, exist_ok=True)
    states = [
        ('0003_system-cursor-icon_0000.png', (255, 255, 255), 'weiss'),
        ('0003_system-cursor-icon_0001.png', (255, 20, 0), 'rot'),
    ]
    for fn, rgb, label in states:
        img = render(rgb)
        print('%s bbox=%s size=%s' % (label, bbox(img), img.size))
        path = os.path.join(OUT, fn)
        img.save(path)
        print('geschrieben', os.path.normpath(path))
    print('Ziel-bbox x=%d..%d y=%d..%d (je CELL=%d aus 16x19)'
          % (BX0, BX0 + 16 * CELL - 1, BY0, BY0 + 19 * CELL - 1, CELL))


if __name__ == '__main__':
    main()
