#!/usr/bin/env python3
"""Zusatzprobe #47g: HD-Kostuemtextur gegen die 8-Bit-Cel (Form, nicht Farbe).

Vergleicht die Alphamaske der im HD-Pack installierten Textur
  /opt/data/local/comi-hd-repo/hd/costumes/LFLF_0014_AKOS_<kostuem>_aframe_<cel>.png
mit der 1x-Cel aus dem Spiel (committet unter issue47g/cel/, erzeugt mit
scripts/extract_costumes_fixed.py aus game/COMI.LA0). Beide werden auf die
getrackte Box (blit/4) skaliert; angegeben ist IoU der Masken.
"""
from pathlib import Path
import re
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
CEL = HERE / 'cel'
HDP = Path('/opt/data/local/comi-hd-repo/hd/costumes')
FRAME = 175


def actors():
    out = {}
    for line in (HERE / f'trace_F{FRAME}.txt').read_text().splitlines():
        m = re.match(r'F=\d+ DRAW kostuem actor=(\d+) costume=(\d+) cel=(\d+) '
                     r'hd=\((-?\d+),(-?\d+)\) 8bit=\((-?\d+),(-?\d+)\) blit=(\d+)x(\d+)', line)
        if m and int(m.group(2)) in (67, 68, 69, 70):
            a = int(m.group(1))
            out[a] = (int(m.group(2)), int(m.group(3)),
                      max(1, round(int(m.group(8)) / 4)), max(1, round(int(m.group(9)) / 4)))
    return out


for a, (c, cel, w, h) in sorted(actors().items()):
    raw = Image.open(CEL / f'LFLF_0014_AKOS_{c:04d}_aframe_{cel}.png').convert('RGBA')
    ra = np.asarray(raw.resize((w, h), Image.NEAREST))[:, :, 3] > 0
    hp = HDP / f'LFLF_0014_AKOS_{c:04d}_aframe_{cel}.png'
    if not hp.exists():
        print(f'actor={a} kost={c:04d} cel={cel}: HD-Textur fehlt: {hp}')
        continue
    ha = np.asarray(Image.open(hp).convert('RGBA').resize((w, h), Image.NEAREST))[:, :, 3] > 0
    inter = np.logical_and(ra, ha).sum()
    uni = np.logical_or(ra, ha).sum()
    print(f'actor={a} kost={c:04d} cel={cel:2d} box={w}x{h} '
          f'IoU(rawcel,HDtex)={inter/uni:.3f} rawpx={int(ra.sum())} hdtexpx={int(ha.sum())}')
