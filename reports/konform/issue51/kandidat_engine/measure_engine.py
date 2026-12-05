#!/usr/bin/env python3
"""Issue 51, Option a: Kandidatenpack 0063 in den vorhandenen Engine-Dumps belegen.

Vergleicht .variants/dumps_vorher (Produktionspack hd/) mit .variants/dumps_nachher
(Testbaum .variants/hd51test mit Kandidat fuer LFLF_0013_AKOS_0063). Beide Laeufe
sind bereits gelaufen; dieses Skript liest nur und schreibt CSV/JSON/Bilder nach
reports/konform/issue51/kandidat_engine/. Kein scipy, nur numpy/PIL.

Aufruf:
    cd /opt/data/worktrees/comi-c
    python3 reports/konform/issue51/kandidat_engine/measure_engine.py
"""
import os, glob, json, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
LANE = os.path.abspath(os.path.join(BASE, '..', '..', '..', '..'))
VOR = os.path.join(LANE, '.variants', 'dumps_vorher')
NACH = os.path.join(LANE, '.variants', 'dumps_nachher')

# Messflaechen in Dump-Koordinaten (HD 1280x960).
# fog: Vorgabe aus dem Auftrag (Nebelkern).
# right: braune Schiffskonturen im HD-Hintergrund bei Dump x~1024-1180, y~360-416
#        (siehe BEFUND; ASCII/Blob-Analyse des Backgrunds 0013_plndrmap.png).
# bottomleft: grosses Wrack im linken unteren Viertel (Dump x~452-556,y~634-828)
#        plus die Flickerzone am unteren Rand (y~864-928).
BOXES = {
    'fog': (608, 455, 736, 591),
    'right_ships': (992, 336, 1184, 440),
    'bottomleft': (384, 616, 608, 896),
}
FRAME_IDX = [30, 60, 90, 120]

# Repraesentative Bilder: Nebel und die beiden vom Melder genannten Stellen.
CROPS = {
    'nebel': ('fog', (608, 455, 736, 591)),
    'schiffe_rechts': ('right_ships', (992, 336, 1184, 440)),
    'unten_links': ('bottomleft', (384, 616, 608, 896)),
}


def md5(path):
    h = hashlib.md5()
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def verify():
    cand = os.path.join(LANE, 'reports', 'konform', 'issue51', 'kandidatenpack',
                        'costumes', 'LFLF_0013_AKOS_0063_aframe_2.png')
    checks = {
        'vorher_prod': md5(os.path.join(LANE, '.variants', 'run_vorher', 'hd', 'costumes',
                                        'LFLF_0013_AKOS_0063_aframe_2.png')),
        'nachher_test': md5(os.path.join(LANE, '.variants', 'run_nachher', 'hd', 'costumes',
                                         'LFLF_0013_AKOS_0063_aframe_2.png')),
        'produktion': md5('/opt/data/local/comi-hd-repo/hd/costumes/LFLF_0013_AKOS_0063_aframe_2.png'),
        'kandidat': md5(cand),
    }
    vf = sorted(glob.glob(os.path.join(VOR, 'h*.ppm')))
    nf = sorted(glob.glob(os.path.join(NACH, 'h*.ppm')))
    assert len(vf) == len(nf), (len(vf), len(nf))
    assert checks['vorher_prod'] == checks['produktion'], checks
    assert checks['nachher_test'] == checks['kandidat'], checks
    assert checks['vorher_prod'] != checks['nachher_test'], checks
    return checks, len(vf)


def load_pair(i, paths_v, paths_n):
    v = np.asarray(Image.open(paths_v[i]).convert('RGB')).astype(np.int16)
    n = np.asarray(Image.open(paths_n[i]).convert('RGB')).astype(np.int16)
    return v, n


def box_stats(v, n, box):
    x0, y0, x1, y1 = box
    bv = v[y0:y1, x0:x1]
    bn = n[y0:y1, x0:x1]
    dv = np.abs(bv - bn).sum(axis=2)
    return {
        'diff_gt25_frac': float((dv > 25).mean()),
        'luma_vorher': float(bv.mean()),
        'luma_nachher': float(bn.mean()),
        'white_vorher': float((bv.min(axis=2) > 200).mean()),
        'white_nachher': float((bn.min(axis=2) > 200).mean()),
    }


def flicker(paths, box, skip=(2,)):
    x0, y0, x1, y1 = box
    lum, white = [], []
    for p in paths:
        a = np.asarray(Image.open(p).convert('RGB')).astype(np.float32)[y0:y1, x0:x1]
        lum.append(float(a.mean()))
        white.append(float((a.min(axis=2) > 200).mean()))
    lum = np.asarray(lum)
    white = np.asarray(white)
    keep = np.array([i not in skip for i in range(len(lum))])
    lk = lum[keep]
    return {
        'frames': int(len(lum)),
        'luma_mean': float(lum.mean()),
        'luma_std': float(lum.std()),
        'luma_mad_step': float(np.abs(np.diff(lum)).mean()),
        'luma_std_ohne_eintritt': float(lk.std()),
        'luma_mad_step_ohne_eintritt': float(np.abs(np.diff(lk)).mean()),
        'white_mean': float(white.mean()),
        'white_std': float(white.std()),
        'white_mad_step': float(np.abs(np.diff(white)).mean()),
    }


def font(size=26):
    for f in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
              '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def zoom2x(img):
    return img.resize((img.width * 2, img.height * 2), Image.NEAREST)


def labelled_pair(v, n, crop, out):
    x0, y0, x1, y1 = crop
    cb = zoom2x(v.crop((x0, y0, x1, y1)))
    ca = zoom2x(n.crop((x0, y0, x1, y1)))
    pad, gap, bar, foot = 10, 10, 38, 30
    w, h = cb.size
    canvas = Image.new('RGB', (pad * 2 + w * 2 + gap, bar + h + foot), (18, 18, 18))
    canvas.paste(cb, (pad, bar))
    canvas.paste(ca, (pad + w + gap, bar))
    dr = ImageDraw.Draw(canvas)
    f = font(22)
    dr.text((pad, 8), 'VORHER (hd/)', fill=(255, 90, 90), font=f)
    dr.text((pad + w + gap, 8), 'NACHHER (Kandidat 0063)', fill=(90, 255, 90), font=f)
    dr.text((pad, bar + h + 6),
            'Ausschnitt Dump x=%d..%d y=%d..%d, NEAREST 2x' % (x0, x1, y0, y1),
            fill=(200, 200, 200), font=font(15))
    canvas.save(out)
    return canvas.size


def overview(v, n, out):
    """Ganzbild mit eingezeichneten Messflaechen, VORHER/NACHHER nebeneinander."""
    vb = v.copy()
    nb = n.copy()
    colors = {'fog': (255, 220, 0), 'right_ships': (0, 255, 255),
              'bottomleft': (255, 0, 255)}
    for im in (vb, nb):
        dr = ImageDraw.Draw(im)
        for name, (x0, y0, x1, y1) in BOXES.items():
            dr.rectangle([x0, y0, x1, y1], outline=colors[name], width=2)
    vb = vb.resize((640, 480), Image.BILINEAR)
    nb = nb.resize((640, 480), Image.BILINEAR)
    pad, bar = 10, 34
    canvas = Image.new('RGB', (pad * 3 + 640 * 2, bar + 480 + pad), (18, 18, 18))
    canvas.paste(vb, (pad, bar))
    canvas.paste(nb, (pad * 2 + 640, bar))
    dr = ImageDraw.Draw(canvas)
    dr.text((pad, 6), 'VORHER', fill=(255, 90, 90), font=font(22))
    dr.text((pad * 2 + 640, 6), 'NACHHER', fill=(90, 255, 90), font=font(22))
    canvas.save(out)


def main():
    checks, nframes = verify()
    paths_v = sorted(glob.glob(os.path.join(VOR, 'h*.ppm')))
    paths_n = sorted(glob.glob(os.path.join(NACH, 'h*.ppm')))
    frames = [l.strip() for l in open(os.path.join(VOR, 'frames.txt')) if l.strip()]

    rows = []
    for i in range(nframes):
        v, n = load_pair(i, paths_v, paths_n)
        row = {'dump': 'h%05d' % i, 'frames_txt': frames[i] if i < len(frames) else ''}
        for name, box in BOXES.items():
            st = box_stats(v, n, box)
            for k, val in st.items():
                row['%s_%s' % (name, k)] = val
        rows.append(row)

    with open(os.path.join(BASE, 'messung_frames.csv'), 'w') as fh:
        keys = list(rows[0].keys())
        fh.write(','.join(keys) + '\n')
        for r in rows:
            fh.write(','.join(str(r[k]) for k in keys) + '\n')

    summary = {'md5': checks, 'frames': nframes, 'boxes': BOXES,
               'frames_txt_used': [frames[i] if i < len(frames) else '' for i in FRAME_IDX],
               'per_frame': {}, 'flicker': {}}
    for i in FRAME_IDX:
        v, n = load_pair(i, paths_v, paths_n)
        summary['per_frame']['h%05d' % i] = {
            name: box_stats(v, n, box) for name, box in BOXES.items()
        }
    for name, box in BOXES.items():
        summary['flicker'][name] = {
            'vorher': flicker(paths_v, box),
            'nachher': flicker(paths_n, box),
        }
    with open(os.path.join(BASE, 'messung_engine.json'), 'w') as fh:
        json.dump(summary, fh, indent=1)

    # Bilder: Nebel + die beiden anderen Stellen, je VORHER/NACHHER.
    v60, n60 = load_pair(60, paths_v, paths_n)
    iv = Image.fromarray(v60.astype(np.uint8))
    inn = Image.fromarray(n60.astype(np.uint8))
    for out_name, (_, crop) in CROPS.items():
        labelled_pair(iv, inn, crop,
                      os.path.join(BASE, 'VORHER_NACHHER_%s_2x.png' % out_name))
    overview(iv, inn, os.path.join(BASE, 'VORHER_NACHHER_uebersicht.png'))

    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main()
