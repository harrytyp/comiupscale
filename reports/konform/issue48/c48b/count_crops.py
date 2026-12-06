#!/usr/bin/env python3
"""Zaehlt (255,18,0) in den eingecheckten Cursor-Ausschnitten aus dem HD-Komposit."""
import os
import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
CASES = [
    ('before_hotspot', 'VORHER Hotspot F=600'),
    ('after_hotspot', 'NACHHER Hotspot F=600'),
    ('after_white', 'NACHHER weiss (ohne Hover)'),
    ('after_inventory2', 'NACHHER Inventarobjekt 118 F=285'),
]

for name, label in CASES:
    p = os.path.join(BASE, 'proof', name, 'cursor_rect.png')
    a = np.asarray(Image.open(p).convert('RGB'))
    exact = int(np.all(a == np.array([255, 18, 0], dtype=np.uint8), axis=2).sum())
    r = a[:, :, 0].astype(np.int16)
    g = a[:, :, 1].astype(np.int16)
    red = int(((r > 150) & (r * 2 > g * 3)).sum())
    print('%-18s %-32s n=%5d exakt255_18_0=%3d rot_breit=%5d'
          % (name, label, a.shape[0] * a.shape[1], exact, red))
