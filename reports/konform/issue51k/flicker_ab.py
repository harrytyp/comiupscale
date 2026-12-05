#!/usr/bin/env python3
"""Issue #51k: Flicker-Messung der beiden uebrigen Stellen in Raum 13.

Liest ausschliesslich die vorhandenen Dumps aus issue51j/dumps.
  h*.ppm : 1280x960, Kandidatenpack (51j)
  r*.ppm :  640x480, 8-Bit-Referenz (Produktionsinhalt)
Je Rechteck wird pro Frame das RGB-Mittel (skalar = (R+G+B)/3) gebildet.
Zusaetzlich wird zu jedem Sprung der Cel-Stand von Kostuem 0063 (actor=17)
aus run/hd_state.log notiert.

Erzeugt:
  reports/konform/issue51k/flicker_frames.csv   (alle 120 Frames x 4 Serien)
  reports/konform/issue51k/flicker_ab.csv       (Top-5-Spruenge)
  reports/konform/issue51k/flicker_ab.txt       (lesbare Zusammenfassung)
  reports/konform/issue51k/nebel_vorher_nachher.png

Nachrechnen: python3 reports/konform/issue51k/flicker_ab.py
"""
import glob, os, re, csv
import numpy as np
from PIL import Image, ImageDraw, ImageFont

D = 'reports/konform/issue51j/dumps'
STATE = 'reports/konform/issue51j/run/hd_state.log'
OUT = 'reports/konform/issue51k'

# Rechtecke im h-Bild (1280x960). Das r-Rechteck ist (x/2, y/2).
REGIONS = {
    'rechts':      (1100, 650, 1240, 790),
    'unten_links': (144, 880, 272, 944),
}
NEBBOX_H = (608, 455, 736, 591)   # Nebelflaeche, h-Bild


def dump_frames():
    """dump-index -> Engine-Frame aus frames.txt."""
    m = {}
    for line in open(os.path.join(D, 'frames.txt')):
        p = line.split()
        m[int(p[0])] = int(p[1].split('=')[1])
    return m


def cel0063_by_frame():
    """Engine-Frame -> Cel von actor=17 costume=0063."""
    m = {}
    pat = re.compile(r'F=(\d+) DRAW kostuem actor=17 costume=0063 cel=(\d+)')
    for line in open(STATE):
        g = pat.match(line)
        if g:
            m[int(g.group(1))] = int(g.group(2))
    return m


def paths(prefix):
    return sorted(glob.glob(os.path.join(D, prefix + '*.ppm')))


def series(paths_, boxes):
    out = {k: [] for k in boxes}
    for p in paths_:
        a = np.asarray(Image.open(p).convert('RGB'), dtype=np.float64)
        for k, (x0, y0, x1, y1) in boxes.items():
            out[k].append(float(a[y0:y1, x0:x1].mean()))
    return out


def stats(vals):
    a = np.asarray(vals, dtype=np.float64)
    d = np.abs(np.diff(a))
    order = np.argsort(d)[::-1][:5]
    return {
        'mean': float(a.mean()), 'std': float(a.std(ddof=0)),
        'mad': float(d.mean()), 'min': float(a.min()), 'max': float(a.max()),
        'top5': [(int(i), float(d[i])) for i in order],
    }



def selection_blocks():
    """Blockmittel der zeitlichen |Delta|-Karte zur Wahl der Rechtecke."""
    prev = None
    sad = None
    n = 0
    for p in paths('h'):
        a = np.asarray(Image.open(p).convert('RGB'), dtype=np.float32)
        if sad is None:
            sad = np.zeros(a.shape[:2], np.float64)
        if prev is not None:
            sad += np.abs(a - prev).mean(axis=2)
            n += 1
        prev = a
    sad /= n
    bs = 16
    H, W = sad.shape
    bh, bw = H // bs, W // bs
    b = sad[:bh * bs, :bw * bs].reshape(bh, bs, bw, bs).mean(axis=(1, 3))
    out = ['Blockmittel der zeitlichen |Delta|-Karte (16x16), Nebelfenster ausgespart:']
    for name, (x0, x1, y0, y1) in (('rechts', (1050, 1280, 620, 960)),
                                   ('unten_links', (0, 400, 760, 960))):
        vals = []
        for y in range(y0 // bs, min(y1 // bs, bh)):
            for x in range(x0 // bs, min(x1 // bs, bw)):
                vals.append((float(b[y, x]), y * bs, x * bs))
        vals.sort(reverse=True)
        out.append('  [%s] Top-Bloecke (y,x,mad): %s' % (
            name, '; '.join('(%d,%d,%.2f)' % (y, x, v) for v, y, x in vals[:5])))
    return out


def build_nebel():
    """VORHER = r-Bild (8-Bit) 2x hoch, NACHHER = h-Bild; 4x NEAREST gesamt."""
    # gleicher Engine-Frame F=5 (Cel 67) in beiden Serien, dump-Index 4
    i = 4
    r = Image.open(paths('r')[i]).convert('RGB')
    h = Image.open(paths('h')[i]).convert('RGB')
    x0, y0, x1, y1 = NEBBOX_H
    rbox = (x0 // 2, y0 // 2, x1 // 2, y1 // 2)
    rc = r.crop(rbox)
    hc = h.crop(NEBBOX_H)
    # r-Crop ist 64x68 (2x -> 128x136), h-Crop 128x136. Ziel je 512x544 = 4x.
    rbig = rc.resize((128, 136), Image.NEAREST).resize((512, 544), Image.NEAREST)
    hbig = hc.resize((512, 544), Image.NEAREST)
    pad = 16
    title_h = 56
    label_h = 34
    W = 512 * 2 + pad * 3
    H = title_h + label_h + 544 + pad
    canvas = Image.new('RGB', (W, H), (24, 24, 24))
    canvas.paste(rbig, (pad, title_h + label_h))
    canvas.paste(hbig, (pad * 2 + 512, title_h + label_h))
    draw = ImageDraw.Draw(canvas)
    fp = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
    font = ImageFont.truetype(fp, 22)
    small = ImageFont.truetype(fp, 17)
    draw.text((pad, 12), 'Nebelflaeche Raum 13, Rechteck 608..736 x 455..591', font=font, fill=(255, 255, 255))
    draw.text((pad, title_h), 'VORHER: 8-Bit r, 2x NEAREST', font=small, fill=(255, 230, 120))
    draw.text((pad * 2 + 512, title_h), 'NACHHER: HD h (Kandidat 51i, Cel 67)', font=small, fill=(120, 230, 255))
    draw.text((pad, H - 2), 'Frame F=5, Quelle: reports/konform/issue51j/dumps/', font=small, fill=(180, 180, 180))
    canvas.save(os.path.join(OUT, 'nebel_vorher_nachher.png'))


def main():
    os.makedirs(OUT, exist_ok=True)
    fmap = dump_frames()
    cmap = cel0063_by_frame()
    hp, rp = paths('h'), paths('r')
    assert len(hp) == len(rp) == 120, (len(hp), len(rp))
    hboxes = REGIONS
    rboxes = {k: (x0 // 2, y0 // 2, x1 // 2, y1 // 2)
              for k, (x0, y0, x1, y1) in REGIONS.items()}
    hval = series(hp, hboxes)
    rval = series(rp, rboxes)

    lines = ['Issue #51k Flicker-Messung Raum 13 (h=1280x960, r=640x480)',
             'Serie je Rechteck: RGB-Mittel (R+G+B)/3 pro Frame, 120 Frames.',
             'Cel-Spalte = actor=17 costume=0063 aus run/hd_state.log.', '']
    lines += selection_blocks() + ['']
    summary_rows = []
    frame_rows = []
    for k in REGIONS:
        for label, vals, boxes in (('h', hval[k], hboxes), ('r', rval[k], rboxes)):
            x0, y0, x1, y1 = boxes[k]
            s = stats(vals)
            lines.append('[%s] %s = (%d,%d)-(%d,%d)' % (label, k, x0, y0, x1, y1))
            lines.append('  mean=%.4f std=%.4f mean|d|=%.4f min=%.4f max=%.4f' % (
                s['mean'], s['std'], s['mad'], s['min'], s['max']))
            lines.append('  Top-5 Spruenge:')
            for i, dv in s['top5']:
                f0, f1 = fmap[i], fmap[i + 1]
                lines.append('    dump%d->%d  F%d(cel%s)->F%d(cel%s)  %.4f -> %.4f  |d|=%.4f' % (
                    i, i + 1, f0, cmap.get(f0), f1, cmap.get(f1), vals[i], vals[i + 1], dv))
                summary_rows.append([label, k, i, i + 1, f0, f1, cmap.get(f0), cmap.get(f1),
                                     round(vals[i], 4), round(vals[i + 1], 4), round(dv, 4)])
        # alle Frames
        for i in range(len(hp)):
            f = fmap[i]
            frame_rows.append([i, f, cmap.get(f),
                               round(hval[k][i], 4), round(rval[k][i], 4)])
        lines.append('')
    txt = '\n'.join(lines) + '\n'
    open(os.path.join(OUT, 'flicker_ab.txt'), 'w').write(txt)

    with open(os.path.join(OUT, 'flicker_ab.csv'), 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['bild', 'stelle', 'dump_vor', 'dump_nach', 'frame_vor', 'frame_nach',
                    'cel_vor', 'cel_nach', 'wert_vor', 'wert_nach', 'abs_delta'])
        w.writerows(summary_rows)
    with open(os.path.join(OUT, 'flicker_frames.csv'), 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['dump', 'frame', 'cel0063', 'h', 'r'])
        w.writerows(frame_rows)

    build_nebel()
    print(txt)


if __name__ == '__main__':
    main()
