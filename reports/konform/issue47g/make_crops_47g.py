#!/usr/bin/env python3
"""Schneidet fuer #47g die Crops fuer Frame F=175 aus dem HD_DUMP_SEQ-Lauf.

Quelle: /opt/data/projects/comi-hd/work/dumps/hd_seq (Lauf
reports/konform/issue47g/run_match_82_112, ROOM9_F=82 ROOM14_F=112).
Auswahl: Raum-14-Wiedereintritt, Akteure mit Huhn-Kostuem 0067..0070, die in
BEIDEN Pfaden gezeichnet werden (DRAW8 skip=- und DRAWHC skip=-).

Schreibt nach reports/konform/issue47g/crops/ je Akteur:
  r_F175_a<NN>.ppm   8-Bit-Referenz (Ausschnitt um die 8-Bit-Box)
  h_F175_a<NN>.ppm   HD-Komposit, auf 640x480 halbiert, gleicher Ausschnitt
  bg_F175_a<NN>.ppm  HD-Hintergrund (0014_fortbase.png) am selben Fenster
  *_a<NN>.png        8-fach vergroessert zur Sichtpruefung
Der Ausschnitt deckt beide Spiegelungen ab (x-w-6 .. x+w+6); 6 px Rand.
"""
from pathlib import Path
import re
from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
DUMP = Path('/opt/data/projects/comi-hd/work/dumps/hd_seq')
HD = Path('/opt/data/local/comi-hd-repo/hd')
FRAME = 175
MARGIN = 6
OUT = HERE / 'crops'
OUT.mkdir(exist_ok=True)

fmap = {}
for line in (DUMP / 'frames.txt').read_text().splitlines():
    p = line.split()
    fmap[int(p[0])] = int(p[1].split('=')[1])
inv = {v: k for k, v in fmap.items()}
idx = inv[FRAME]

cam = {}
for line in (DUMP / 'cam.txt').read_text().splitlines():
    p = line.split()
    cam[int(p[0])] = int(p[1])
sdX = cam[idx]

r = Image.open(DUMP / f'r{idx:05d}.ppm').convert('RGB')
h = Image.open(DUMP / f'h{idx:05d}.ppm').convert('RGB').resize((640, 480), Image.NEAREST)
bgfull = Image.open(HD / 'backgrounds' / '0014_fortbase.png').convert('RGB')
bg = bgfull.crop((sdX * 4, 0, sdX * 4 + 2560, 1920)).resize((640, 480), Image.NEAREST)

# Spur lesen: nur Akteure mit Huhn-Kostuem, die in beiden Pfaden gezeichnet werden.
trace = (HERE / f'trace_F{FRAME}.txt').read_text().splitlines()
draw8 = {}
drawhc = {}
draw = {}
for line in trace:
    m = re.match(r'DRAW8 f=\d+ i=(\d+) .*costume=(\d+) skip=(\S+)', line)
    if m:
        draw8[int(m.group(1))] = (m.group(2), m.group(3))
    m = re.match(r'DRAWHC f=\d+ i=(\d+) .*costume=(\d+) skip=(\S+)', line)
    if m:
        drawhc[int(m.group(1))] = (m.group(2), m.group(3))
    m = re.match(r'F=\d+ DRAW kostuem actor=(\d+) costume=(\d+) cel=(\d+) '
                 r'hd=\((-?\d+),(-?\d+)\) 8bit=\((-?\d+),(-?\d+)\) blit=(\d+)x(\d+)', line)
    if m:
        draw[int(m.group(1))] = dict(costume=int(m.group(2)), cel=int(m.group(3)),
                                     hdx=int(m.group(4)), hdy=int(m.group(5)),
                                     x=int(m.group(6)), y=int(m.group(7)),
                                     bw=int(m.group(8)), bh=int(m.group(9)))

print(f'F={FRAME} dump_index={idx} sdX={sdX}')
for actor in sorted(draw):
    d = draw[actor]
    if d['costume'] not in (67, 68, 69, 70):
        continue
    if draw8.get(actor, ('', ''))[1] != '-' or drawhc.get(actor, ('', ''))[1] != '-':
        continue
    w = max(1, round(d['bw'] / 4))
    hh = max(1, round(d['bh'] / 4))
    # Beide Orientierungen abdecken: nicht gespiegelt beginnt der Kasten bei x,
    # gespiegelt bei x-w (Anker ist dann die rechte Kante). Der Crop enthaelt beide.
    x0, y0 = d['x'] - w - MARGIN, d['y'] - MARGIN
    box = (x0, y0, d['x'] + w + MARGIN, y0 + hh + 2 * MARGIN)
    if box[0] < 0 or box[1] < 0 or box[2] > 640 or box[3] > 480:
        print(f'  actor={actor}: Box {box} ausserhalb 640x480, uebersprungen')
        continue
    if box[2] <= r.width:
        rc = r.crop(box)
        rc.save(OUT / f'r_F{FRAME}_a{actor:02d}.ppm')
        (rc.resize((rc.width * 8, rc.height * 8), Image.NEAREST)
           .save(OUT / f'r_F{FRAME}_a{actor:02d}.png'))
        rstate = 'ok'
    else:
        rstate = 'ausserhalb r-Fenster'
    hc = h.crop(box)
    bc = bg.crop(box)
    hc.save(OUT / f'h_F{FRAME}_a{actor:02d}.ppm')
    bc.save(OUT / f'bg_F{FRAME}_a{actor:02d}.ppm')
    (hc.resize((hc.width * 8, hc.height * 8), Image.NEAREST)
       .save(OUT / f'h_F{FRAME}_a{actor:02d}.png'))
    print(f'  actor={actor:2d} costume={d["costume"]:04d} cel={d["cel"]:2d} '
          f'anchor=({d["x"]},{d["y"]}) box={w}x{hh} crop={box} r={rstate}')
