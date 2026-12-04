#!/usr/bin/env python3
"""Zaehlt zusammenhaengende Vordergrundflaechen in einem HD/8-Bit-Paar (Raum 41).

Verglichen wird gegen den geladenen HD-Hintergrund (0041_shipcom2.png) bzw. die
8-Bit-Extraktion (0041_bg.png). Der Mauszeiger (80x56, nur im HD-Komposit) wird
ausgeschlossen, damit er nicht als Schiff zaehlt.
"""
from PIL import Image, ImageDraw, ImageFont
import numpy as np, os, csv
from scipy import ndimage

D = os.path.dirname(os.path.abspath(__file__))
SRC = '/opt/data/projects/comi-hd/work/dumps/issue28_runs/room41_fix_natural_20261203-105102'
HBG = Image.open('/opt/data/local/comi-hd-repo/release/linux/game/hd/backgrounds/0041_shipcom2.png').convert('RGB')
RBG = Image.open('/opt/data/projects/comi-hd/work/extract-full/backgrounds/0041_bg.png').convert('RGB')

def components(diff, minarea, exclude=None):
    m = diff > 40
    if exclude:
        x0, y0, x1, y1 = exclude
        m[y0:y1, x0:x1] = False
    lab, num = ndimage.label(m, structure=np.ones((3, 3)))
    sizes = ndimage.sum(m, lab, range(1, num + 1))
    out = []
    for i in range(1, num + 1):
        if sizes[i - 1] >= minarea:
            ys, xs = np.where(lab == i)
            out.append((int(sizes[i - 1]), int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())))
    return sorted(out, reverse=True)

def pair(n):
    c = cam[n]
    sdX, sdTop = int(c[1]), int(c[2])
    h = np.asarray(Image.open(f'{SRC}/h{n:05d}.ppm').convert('RGB')).astype(int)
    r = np.asarray(Image.open(f'{SRC}/r{n:05d}.ppm').convert('RGB')).astype(int)
    hb = np.asarray(HBG.crop((sdX*4, sdTop*4, sdX*4+2560, sdTop*4+1920)).resize((1280, 960), Image.BOX)).astype(int)
    rb = np.asarray(RBG.crop((sdX, sdTop, sdX+640, sdTop+480))).astype(int)
    return (sdX, sdTop, np.max(np.abs(h-hb), axis=2), np.max(np.abs(r-rb), axis=2))

cam = [l.split() for l in open(f'{SRC}/cam.txt').read().splitlines()]
rows = []
for n in range(len(cam)):
    if not os.path.exists(f'{SRC}/h{n:05d}.ppm'):
        continue
    sdX, sdTop, dh, dr = pair(n)
    ch = components(dh, 800, exclude=(120, 40, 320, 200))
    cr = components(dr, 100)
    rows.append((n, sdX, sdTop, len(ch), len(cr), len(ch) == len(cr)))

with open(f'{D}/messung_schiffe.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['frame', 'camX', 'camY', 'hd_flaechen_ohne_maus', 'ref_flaechen', 'gleich'])
    w.writerows(rows)

# Vergleichsbild zu Frame 10
n = 10
sdX, sdTop, dh, dr = pair(n)
ch = components(dh, 800, exclude=(120, 40, 320, 200))
cr = components(dr, 100)
H = Image.open(f'{SRC}/h{n:05d}.ppm').convert('RGB').resize((640, 480), Image.NEAREST)
R = Image.open(f'{SRC}/r{n:05d}.ppm').convert('RGB')
canvas = Image.new('RGB', (1320, 560), (24, 24, 24))
canvas.paste(H, (10, 40))
canvas.paste(R, (670, 40))
d = ImageDraw.Draw(canvas)
try:
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 18)
    small = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 14)
except Exception:
    font = small = ImageFont.load_default()
d.text((10, 8), f'Raum 41, Frame {n}: HD (links) gegen 8-Bit-Referenz (rechts), NEAREST', fill=(255, 255, 255), font=font)
d.text((10, 520), f'HD: {len(ch)} Flaechen ohne Mauszeiger (cyan=Schiff, gelb=zweite Flaeche, rot=nur Mauszeiger)', fill=(220, 220, 220), font=small)
d.text((670, 520), f'8-Bit: {len(cr)} Flaechen (cyan=Schiff, gelb=zweite Flaeche)', fill=(220, 220, 220), font=small)
for i, c in enumerate(ch):
    _, x0, y0, x1, y1 = c
    col = (0, 255, 255) if i == 0 else (255, 220, 0)
    d.rectangle((10 + x0//2, 40 + y0//2, 10 + x1//2, 40 + y1//2), outline=col, width=3)
d.rectangle((10 + 120//2, 40 + 40//2, 10 + 319//2, 40 + 199//2), outline=(255, 0, 0), width=2)
for i, c in enumerate(cr):
    _, x0, y0, x1, y1 = c
    col = (0, 255, 255) if i == 0 else (255, 220, 0)
    d.rectangle((670 + x0, 40 + y0, 670 + x1, 40 + y1), outline=col, width=3)
canvas.save(f'{D}/vergleich_schiffe.png')
print('frames', len(rows), 'gleich', sum(1 for r in rows if r[5]), 'ungleich', sum(1 for r in rows if not r[5]))
print('frame10 HD', ch)
print('frame10 REF', cr)
