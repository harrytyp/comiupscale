#!/usr/bin/env python3
"""Schneidet aus dem globalen HD_DUMP_SEQ-Lauf die committed Crops fuer #47f2.

Quelle: /opt/data/projects/comi-hd/work/dumps/hd_seq (Lauf run_match_82_112,
FIFO room 9 nach F=82, room 14 nach F=112, HD_CAPTURE_SKIP_MS=640).
Schreibt nach reports/konform/issue47f/crops/:
  r_F<F>_links.ppm   - 8-Bit-Referenz, Ausschnitt Display x=0..40, y=110..150
  hd_F<F>_links.ppm  - HD-Komposit, auf Displaygroesse halbiert, gleicher Ausschnitt
"""
from pathlib import Path
from PIL import Image

DUMP = Path('/opt/data/projects/comi-hd/work/dumps/hd_seq')
OUT = Path(__file__).resolve().parent / 'crops'
OUT.mkdir(exist_ok=True)

fmap = {}
for line in (DUMP / 'frames.txt').read_text().splitlines():
    p = line.split()
    fmap[int(p[0])] = int(p[1].split('=')[1])
inv = {v: k for k, v in fmap.items()}

X0, X1, Y0, Y1 = 0, 40, 110, 150
for F in (153, 173, 175):
    i = inv[F]
    r = Image.open(DUMP / f'r{i:05d}.ppm').convert('RGB')
    h = Image.open(DUMP / f'h{i:05d}.ppm').convert('RGB')
    hd = h.resize((h.width // 2, h.height // 2), Image.NEAREST)
    rc = r.crop((X0, Y0, X1, Y1))
    hc = hd.crop((X0, Y0, X1, Y1))
    rc.save(OUT / f'r_F{F}_links.ppm')
    hc.save(OUT / f'hd_F{F}_links.ppm')
    rc.resize((rc.width * 8, rc.height * 8), Image.NEAREST).save(OUT / f'8bit_F{F}_links.png')
    hc.resize((hc.width * 8, hc.height * 8), Image.NEAREST).save(OUT / f'hd_F{F}_links.png')
    print(f'F={F} dump_index={i} crop={X1-X0}x{Y1-Y0}')
