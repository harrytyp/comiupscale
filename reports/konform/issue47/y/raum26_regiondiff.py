#!/usr/bin/env python3
# Issue #47y: HD-Render (h00000) gegen 8-Bit-Referenz (r00000) in Raum 26.
# Zeigt, dass die hellen Cabana-Flaechen rechts im Bild in beiden Ebenen
# gleich sind (also Hintergrund), waehrend nur Akteur-/Objektbereiche
# abweichen.  Aufruf aus reports/konform/issue47/y/:
#   python3 raum26_regiondiff.py
from PIL import Image
import numpy as np

h = np.asarray(Image.open('run_room26/dumps/h00000.ppm').convert('RGB')
               .resize((640, 480), Image.BOX)).astype(int)
r = np.asarray(Image.open('run_room26/dumps/r00000.ppm').convert('RGB')).astype(int)
d = np.abs(h - r).sum(axis=2)
print('global mean', round(float(d.mean()), 2))
boxes = {
    'rechts-oben (helle Flaeche 1)': (500, 140, 610, 235),
    'rechts-unten (helle Flaeche 2)': (500, 250, 610, 310),
    'mitte (helle Flaeche)': (225, 130, 350, 200),
    'Guybrush/Actor-Bereich': (160, 180, 260, 280),
    'Tanning-Oil': (260, 170, 300, 230),
}
for name, (x0, y0, x1, y1) in boxes.items():
    reg = d[y0:y1, x0:x1]
    print(f'{name:32s} mean={reg.mean():6.2f} max={int(reg.max()):3d} '
          f'pixels>60={int((reg > 60).sum())}')
