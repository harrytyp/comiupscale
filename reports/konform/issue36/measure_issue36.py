#!/usr/bin/env python3
"""Issue #36: HD-Schrift zeichnet gefuellte Rechtecke.

Misst (a) die Font-Sheets im Paket, (b) den Textbereich aus den Frame-Dumps
und (c) baut die NEAREST-Zoom-Vergleichsbilder. Aufruf mit dem
Upscale-Venv (Pillow/numpy):

  /opt/data/local/comi-hd-repo/.venv-upscale/bin/python \
      reports/konform/issue36/measure_issue36.py
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np

DUMP = Path('/opt/data/projects/comi-hd/work/dumps')
RUNS = {
    'vor':   DUMP / 'hd_seq.issue36_vor_20261203-082033',
    'guard': DUMP / 'hd_seq.issue36_guard_stale_20261203-083056',
    '8bit':  DUMP / 'hd_seq.issue36_8bit_final_20261203-083147',
    'nach':  DUMP / 'hd_seq.issue36_nach_final_20261203-083239',
}
R87 = {
    'vor':   DUMP / 'hd_seq.issue36_room87_vor_20261203-082533',
    '8bit':  DUMP / 'hd_seq.issue36_room87_8bit_20261203-082652',
    'nach':  DUMP / 'hd_seq.issue36_room87_nach_final_20261203-083323',
}
STALE_FONTS = Path('/opt/data/local/comi-hd-repo/hd/fonts')
CAND_FONTS = Path('/opt/data/worktrees/comi-c/reports/konform/issue36/hd_candidate/fonts')
OUT = Path('/opt/data/worktrees/comi-c/reports/konform/issue36')
FONT_BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


def load_rgb(path):
    return np.array(Image.open(path).convert('RGB')).astype(np.int32)


def yellow_mask(a):
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    return (r > 200) & (g > 140) & (b < 140) & (r > b + 60)


def text_metrics(path, region):
    x0, y0, x1, y1 = region
    a = load_rgb(path)[y0:y1, x0:x1]
    yel = yellow_mask(a)
    lum = a.mean(axis=2)
    bright = lum > 180
    ys, xs = np.nonzero(yel)
    if len(xs) == 0:
        return None
    return {
        'yellow': int(yel.sum()),
        'bright': int(bright.sum()),
        'bbox': (int(xs.min()) + x0, int(xs.max()) + x0,
                 int(ys.min()) + y0, int(ys.max()) + y0),
        'w': int(xs.max() - xs.min() + 1),
        'h': int(ys.max() - ys.min() + 1),
    }


def sheet_stats(path):
    a = np.array(Image.open(path).convert('RGBA'))
    al = a[:, :, 3]
    cell = a.shape[0] // 16
    # Zelle 'o' (chr 111)
    r, c = divmod(111, 16)
    sub = a[r * cell:(r + 1) * cell, c * cell:(c + 1) * cell]
    m = sub[:, :, 3] > 128
    ys, xs = np.nonzero(m)
    bbox = (int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())) if len(xs) else None
    return {
        'size': a.shape[1::-1],
        'cell': cell,
        'alpha_min': int(al.min()), 'alpha_max': int(al.max()),
        'frac_alpha_255': float((al == 255).mean()),
        'frac_alpha_0': float((al == 0).mean()),
        'o_bbox': bbox,
        'o_opaque_frac': float(m.mean()),
    }


def crop_panel(path, region, scale):
    x0, y0, x1, y1 = region
    im = Image.open(path).convert('RGB').crop(region)
    return im.resize((im.width * scale, im.height * scale), Image.NEAREST)


def make_compare(rows, region, scale, out_path, title):
    font = ImageFont.truetype(FONT_BOLD, 30)
    panels = [(label, crop_panel(str(path), region, scale)) for label, path in rows]
    w = max(im.width for _, im in panels)
    label_h = 42
    h = sum(im.height + label_h for _, im in panels) + 20
    canvas = Image.new('RGB', (w + 20, h + 50), (20, 20, 20))
    d = ImageDraw.Draw(canvas)
    d.text((10, 8), title, fill=(255, 255, 255), font=ImageFont.truetype(FONT_BOLD, 34))
    y = 50
    for label, im in panels:
        d.text((10, y + 6), label, fill=(255, 255, 0), font=font)
        y += label_h
        canvas.paste(im, (10, y))
        y += im.height + 4
    canvas.save(out_path)
    print(f'geschrieben: {out_path} ({canvas.width}x{canvas.height})')


def strict_yellow_mask(a):
    return ((np.abs(a[:, :, 0] - 255) <= 10) & (np.abs(a[:, :, 1] - 211) <= 10)
            & (np.abs(a[:, :, 2] - 83) <= 10))


def box_stats(path, region):
    x0, y0, x1, y1 = region
    a = load_rgb(path)[y0:y1, x0:x1]
    strict = strict_yellow_mask(a)
    broad = yellow_mask(a)
    ys, xs = np.nonzero(broad)
    bbox = ((int(xs.min()) + x0, int(xs.max()) + x0,
             int(ys.min()) + y0, int(ys.max()) + y0) if len(xs) else None)
    return {'strict': int(strict.sum()), 'broad': int(broad.sum()), 'bbox': bbox,
            'area': (x1 - x0) * (y1 - y0)}


def pair_raum77(hd_path, off_h_path, off_r_path):
    """Kriterium 2 (Auftrag #36h): HD-Dump + 8-Bit-Referenz (hdfontoff), gleicher Frame."""
    box = (180, 60, 1000, 220)
    hd = box_stats(hd_path, box)
    off_h = box_stats(off_h_path, box)
    off_r = box_stats(off_r_path, (90, 30, 500, 110))
    print(f'Raum77 HD   {hd_path}')
    print(f'  Kasten {box}: strict(255,211,83 tol10)={hd["strict"]} '
          f'({100 * hd["strict"] / hd["area"]:.3f}% der Kastenflaeche {hd["area"]})')
    print(f'  broad={hd["broad"]} bbox={hd["bbox"]}')
    print(f'Raum77 8bit {off_h_path} (hdfontoff, HD-Dump)')
    print(f'  Kasten {box}: strict={off_h["strict"]} broad={off_h["broad"]} bbox={off_h["bbox"]}')
    print(f'Raum77 8bit {off_r_path} (SD-Referenz, Kasten (90,30)-(500,110))')
    print(f'  broad={off_r["broad"]} x4={off_r["broad"] * 4} strict={off_r["strict"]} x4={off_r["strict"] * 4}')
    ref = off_r['broad'] * 4
    print(f'  Textpixel HD broad={hd["broad"]} gegen 8bit-x4={ref}: '
          f'Verhaeltnis={hd["broad"] / max(1, ref):.4f} Abweichung={100 * (hd["broad"] - ref) / max(1, ref):+.2f}%')
    print(f'  strict-Ueberschuss HD-8bitx4={hd["strict"] - ref}px '
          f'({100 * (hd["strict"] - ref) / (1280 * 960):.4f}% der 1280x960-Bildflaeche)')


def pair_raum87(hd_path, off_h_path):
    """Kriterium 3 (Auftrag #36h), Region wie BEFUND_36FONT: (400,180)-(1200,620)."""
    region = (400, 180, 1200, 620)
    hd = box_stats(hd_path, region)
    off = box_stats(off_h_path, region)
    print(f'Raum87 HD {hd_path}: strict={hd["strict"]} broad={hd["broad"]}')
    print(f'Raum87 8bit {off_h_path}: strict={off["strict"]} broad={off["broad"]}')
    excess = hd['broad'] - off['broad']
    print(f'  Mehr-Text HD-8bit={excess}px ({100 * excess / (1280 * 960):.4f}% der '
          f'1280x960-Bildflaeche), Verhaeltnis={hd["broad"] / max(1, off["broad"]):.4f}')


def main():
    if len(sys.argv) > 1 and sys.argv[1] == '--raum77':
        pair_raum77(sys.argv[2], sys.argv[3], sys.argv[4])
        return
    if len(sys.argv) > 1 and sys.argv[1] == '--raum87':
        pair_raum87(sys.argv[2], sys.argv[3])
        return
    print('=== Font-Sheets ===')
    for tag, d in [('IST/Paket (veraltet)', STALE_FONTS), ('KANDIDAT (Manifest)', CAND_FONTS)]:
        print(tag, d)
        for i in range(5):
            p = d / f'FONT{i}.NUT_chars.png'
            s = sheet_stats(p)
            print(f'  FONT{i}: {s["size"][0]}x{s["size"][1]} cell={s["cell"]} '
                  f'alpha {s["alpha_min"]}..{s["alpha_max"]} '
                  f'alpha255={s["frac_alpha_255"]:.3f} alpha0={s["frac_alpha_0"]:.3f} '
                  f'Zelle-o bbox={s["o_bbox"]} deckend={s["o_opaque_frac"]:.3f}')

    print('\n=== Raum 77 SAY "oberes Ende der Klippe", Frame h00001 ===')
    region77 = (0, 80, 520, 200)
    for tag, d in RUNS.items():
        m = text_metrics(str(d / 'h00001.ppm'), region77)
        print(f'  {tag:5s}: gelb={m["yellow"]:6d} hell={m["bright"]:6d} '
              f'bbox={m["bbox"]} w={m["w"]} h={m["h"]}')

    print('\n=== Raum 87 Titeltext, Frame h00000, Region (400,180)-(1200,620) ===')
    region87 = (400, 180, 1200, 620)
    for tag, d in R87.items():
        a = load_rgb(str(d / 'h00000.ppm'))
        x0, y0, x1, y1 = region87
        sub = a[y0:y1, x0:x1]
        r, g, b = sub[:, :, 0], sub[:, :, 1], sub[:, :, 2]
        yel = yellow_mask(sub)
        white = (r > 200) & (g > 200) & (b > 200)
        black = (r < 10) & (g < 10) & (b < 10)
        print(f'  {tag:5s}: gelb={int(yel.sum()):6d} weiss={int(white.sum()):6d} '
              f'schwarz={int(black.sum()):6d}')

    make_compare([
        ('Original (8-Bit, hdfontoff)', RUNS['8bit'] / 'h00001.ppm'),
        ('HD vorher: veraltetes Paket-Sheet ohne Guard', RUNS['vor'] / 'h00001.ppm'),
        ('HD Paket-Sheet mit Guard: Fallback auf 8-Bit (lesbar)', RUNS['guard'] / 'h00001.ppm'),
        ('HD nachher: Kandidaten-Sheet mit Alpha (echte Glyphen)', RUNS['nach'] / 'h00001.ppm'),
    ], region77, 3, OUT / 'vergleich.png',
        'Issue #36: SAY Raum 77 (3x NEAREST)')

    make_compare([
        ('Original (8-Bit, hdfontoff)', R87['8bit'] / 'h00000.ppm'),
        ('HD vorher (Paket-Sheet, Alpha fehlt)', R87['vor'] / 'h00000.ppm'),
        ('HD nachher (Kandidaten-Sheet)', R87['nach'] / 'h00000.ppm'),
    ], region87, 1, OUT / 'vergleich_raum87.png',
        'Issue #36: Titeltext Raum 87 (1x NEAREST)')


if __name__ == '__main__':
    main()
