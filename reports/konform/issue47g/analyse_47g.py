#!/usr/bin/env python3
"""Messung #47g: passt die im HD-Bild gezeichnete Huhn-Zelle zum 8-Bit-Cel?

Liest ausschliesslich die committeten Crops/Referenzen:
  reports/konform/issue47g/trace_F175.txt
  reports/konform/issue47g/crops/{r,h,bg}_F175_a<NN>.ppm
  reports/konform/issue47g/cel/LFLF_0014_AKOS_<kostuem>_aframe_<cel>.png
Frame F=175, Raum 14 (Wiedereintritt). Fuer jeden Huhn-Akteur (Kostuem 0067..0070),
den beide Pfade zeichnen (DRAW8/DRAWHC skip=-), wird die HD-Figur gegen den
HD-Hintergrund freigestellt (Schwelle 25 je RGB-Kanal) und mit der Alphamaske des
8-Bit-Cels verglichen. Gesucht werden beide Spiegelungen und +-6 px Versatz; die
beste IoU gewinnt. Der Cel-Anker ist bei nicht gespiegelten Figuren die linke obere
Ecke, bei gespiegelten die rechte obere Ecke (siehe gfx.cpp:3996-4006).

Ausgabe: Tabelle + CSV (analyse_47g.csv). Kein Fix, keine Produktionsdatei.
"""
from pathlib import Path
import csv
import re
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
CROPS = HERE / 'crops'
CEL = HERE / 'cel'
FRAME = 175
MARGIN = 6
THR = 25
SEARCH = 6
COSTUMES = (67, 68, 69, 70)


def load_ppm(path):
    return np.asarray(Image.open(path).convert('RGB'), dtype=np.int16)


def read_actors():
    draw8, drawhc, draw = {}, {}, {}
    for line in (HERE / f'trace_F{FRAME}.txt').read_text().splitlines():
        m = re.match(r'DRAW8 f=\d+ i=(\d+) .*costume=(\d+) skip=(\S+)', line)
        if m:
            draw8[int(m.group(1))] = (int(m.group(2)), m.group(3))
        m = re.match(r'DRAWHC f=\d+ i=(\d+) .*costume=(\d+) skip=(\S+)', line)
        if m:
            drawhc[int(m.group(1))] = (int(m.group(2)), m.group(3))
        m = re.match(r'F=\d+ DRAW kostuem actor=(\d+) costume=(\d+) cel=(\d+) '
                     r'hd=\((-?\d+),(-?\d+)\) 8bit=\((-?\d+),(-?\d+)\) blit=(\d+)x(\d+)', line)
        if m:
            draw[int(m.group(1))] = dict(costume=int(m.group(2)), cel=int(m.group(3)),
                                         hdx=int(m.group(4)), hdy=int(m.group(5)),
                                         x=int(m.group(6)), y=int(m.group(7)),
                                         bw=int(m.group(8)), bh=int(m.group(9)))
    out = []
    for a in sorted(draw):
        d = draw[a]
        if d['costume'] not in COSTUMES:
            continue
        if draw8.get(a, (0, ''))[1] != '-' or drawhc.get(a, (0, ''))[1] != '-':
            continue
        d['actor'] = a
        out.append(d)
    return out


def cel_alpha(costume, cel, w, h, mirror):
    raw = Image.open(CEL / f'LFLF_0014_AKOS_{costume:04d}_aframe_{cel}.png').convert('RGBA')
    t = raw.resize((w, h), Image.NEAREST)
    if mirror:
        t = t.transpose(Image.FLIP_LEFT_RIGHT)
    return np.asarray(t)[:, :, 3] > 0


def main():
    rows = []
    for d in read_actors():
        a, costume, cel = d['actor'], d['costume'], d['cel']
        w = max(1, round(d['bw'] / 4))
        h = max(1, round(d['bh'] / 4))
        hpath = CROPS / f'h_F{FRAME}_a{a:02d}.ppm'
        bpath = CROPS / f'bg_F{FRAME}_a{a:02d}.ppm'
        if not hpath.exists() or not bpath.exists():
            continue
        hc = load_ppm(hpath)
        bc = load_ppm(bpath)
        fg = np.abs(hc - bc).max(axis=2) > THR
        # lokale Lage: nicht gespiegelt bei x, gespiegelt bei x-w; Crop beginnt bei x-w-6.
        best = None
        for mirror in (False, True):
            ta = cel_alpha(costume, cel, w, h, mirror)
            left0 = MARGIN if mirror else w + MARGIN
            for dy in range(-SEARCH, SEARCH + 1):
                for dx in range(-SEARCH, SEARCH + 1):
                    x0 = left0 + dx
                    y0 = MARGIN + dy
                    if x0 < 0 or y0 < 0 or x0 + w > fg.shape[1] or y0 + h > fg.shape[0]:
                        continue
                    f = fg[y0:y0 + h, x0:x0 + w]
                    inter = np.logical_and(f, ta).sum()
                    union = np.logical_or(f, ta).sum()
                    iou = inter / union if union else 0.0
                    if best is None or iou > best[0]:
                        best = (iou, mirror, dx, dy, x0, y0, ta, f)
        if best is None:
            continue
        iou, mirror, dx, dy, x0, y0, ta, f = best
        canvas = np.zeros_like(fg)
        canvas[y0:y0 + h, x0:x0 + w] = f
        ys, xs = np.where(canvas)
        bbox = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())) if len(xs) else None
        hd_px = int(f.sum())
        hd_mean = hc[y0:y0 + h, x0:x0 + w][ta].mean(axis=0) if ta.any() else np.array([0, 0, 0])
        # Cel-Box (ganze Zelle) und Anker laut Spur.
        cel_all = cel_alpha(costume, cel, w, h, mirror)
        cel_px = int(cel_all.sum())
        ref_x = d['x'] - (w if mirror else 0)
        ref_y = d['y']
        bbox_ref = (bbox[0] - (ref_x - (d['x'] - w - MARGIN)),
                    bbox[1] - (ref_y - (d['y'] - MARGIN))) if bbox else None
        # 8-Bit-Referenz: Figurfarbe unter der Cel-Maske im r-Crop.
        rpath = CROPS / f'r_F{FRAME}_a{a:02d}.ppm'
        r_note = 'kein r-Crop (Box ausserhalb des r-Fensters)'
        r_mean = None
        rhit = None
        if rpath.exists():
            rc = load_ppm(rpath)
            if rc.shape[0] >= y0 + h and rc.shape[1] >= x0 + w:
                mask = ta
                r_mean = rc[y0:y0 + h, x0:x0 + w][mask].mean(axis=0) if mask.any() else None
                raw = np.asarray(Image.open(
                    CEL / f'LFLF_0014_AKOS_{costume:04d}_aframe_{cel}.png').convert('RGBA'))
                pal = np.unique(raw[:, :, :3][raw[:, :, 3] > 0].reshape(-1, 3), axis=0)
                rr = rc[y0:y0 + h, x0:x0 + w]
                match = np.zeros(mask.shape, dtype=bool)
                for col in pal:
                    match |= np.all(rr == col, axis=2)
                rhit = int(np.logical_and(match, mask).sum())
                r_note = 'ok'
        rows.append(dict(
            actor=a, costume=costume, cel=cel, x=d['x'], y=d['y'], w=w, h=h,
            mirror=mirror, shift=f'{dx:+d},{dy:+d}', iou=iou,
            hd_px=hd_px, cel_px=cel_px, hd_bbox=bbox, bbox_ref=bbox_ref,
            hd_mean=' '.join(f'{v:.0f}' for v in hd_mean),
            r_mean='-' if r_mean is None else ' '.join(f'{v:.0f}' for v in r_mean),
            r_palette_hits='-' if rhit is None else rhit, r_note=r_note))

    hdr = ['Akteur', 'Kost', 'Cel', 'Anker(x,y)', 'Box(wxh)', 'Spiegel', 'Versatz',
           'IoU HD/Cel', 'HD-Px', 'Cel-Px', 'HD-BBox', 'BBox-Ref', 'HD-RGB',
           'r-RGB', 'r-Palette-Treffer', 'r-Status']
    print(' | '.join(hdr))
    for r in rows:
        print(' | '.join(str(v) for v in [
            r['actor'], f"{r['costume']:04d}", r['cel'], f"({r['x']},{r['y']})",
            f"{r['w']}x{r['h']}", 'ja' if r['mirror'] else 'nein', r['shift'],
            f"{r['iou']:.3f}", r['hd_px'], r['cel_px'], r['hd_bbox'], r['bbox_ref'],
            r['hd_mean'], r['r_mean'], r['r_palette_hits'], r['r_note']]))

    with (HERE / 'analyse_47g.csv').open('w', newline='') as fh:
        wr = csv.writer(fh)
        wr.writerow(['actor', 'costume', 'cel', 'anchor_x', 'anchor_y', 'box_w', 'box_h',
                     'mirror', 'shift', 'iou_hd_cel', 'hd_px', 'cel_px',
                     'hd_bbox', 'bbox_ref', 'hd_mean_rgb', 'r_mean_rgb',
                     'r_palette_hits', 'r_status'])
        for r in rows:
            wr.writerow([r['actor'], r['costume'], r['cel'], r['x'], r['y'], r['w'], r['h'],
                         int(r['mirror']), r['shift'], f"{r['iou']:.4f}", r['hd_px'],
                         r['cel_px'], r['hd_bbox'], r['bbox_ref'], r['hd_mean'],
                         r['r_mean'], r['r_palette_hits'], r['r_note']])
    print(f'\n{len(rows)} Akteure, csv=analyse_47g.csv')


if __name__ == '__main__':
    main()
