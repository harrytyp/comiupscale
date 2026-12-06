#!/usr/bin/env python3
# Issue #47y: ordnet den Melder-Screenshot "double cabana" einem Raum zu.
# Screenshot vorher aus dem Issue-Anhang laden:
#   curl -sL -o cabana_screenshot.png \
#     https://github.com/user-attachments/assets/f2afa3b9-1e2e-4a39-a9f0-852e4e6fda2a
# Aufruf aus reports/konform/issue47/y/:
#   python3 match_screenshot.py
from PIL import Image
import numpy as np
import glob
import os

LANE = '/opt/data/worktrees/comi-c'
scr = Image.open('cabana_screenshot.png').convert('RGB').resize((2560, 1920), Image.BOX)
S = np.asarray(scr.resize((320, 240), Image.BOX).convert('L')).astype(np.float32)
best = []
for p in glob.glob(LANE + '/hd/backgrounds/*.png'):
    try:
        bg = Image.open(p).convert('RGB')
    except Exception:
        continue
    if bg.size[1] != 1920:
        continue
    bw = round(bg.size[0] / 8)
    if bw < 320:
        continue
    B = np.asarray(bg.resize((bw, 240), Image.BOX).convert('L')).astype(np.float32)
    for x in range(0, bw - 320 + 1):
        best.append((float(np.abs(B[:, x:x + 320] - S).mean()), os.path.basename(p), x * 8))
best.sort()
print('Screenshot "double cabana" (2580x1929) gegen alle HD-Hintergruende,')
print('Grauwert-Differenz bei 1/8 Aufloesung, bester x-Offset:')
for d, n, x in best[:6]:
    print(f'  {d:8.3f}  {n:24s} x={x}')
other = [b for b in best if b[1] not in ('0026_bchclub.png', 'bg_0026.png')][0]
print()
print('Bester Treffer: %s bei Kamerax=%d, diff=%.3f' % (best[0][1], best[0][2], best[0][0]))
print('Naechster anderer Raum: %s diff=%.3f, Abstand=%.2f'
      % (other[1], other[0], other[0] - best[0][0]))
