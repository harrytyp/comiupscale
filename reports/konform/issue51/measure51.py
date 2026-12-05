#!/usr/bin/env python3
"""Issue 51: Alpha/Farb-Messung fuer Kostuem LFLF_0013_AKOS_0063 (Nebel Raum 13).

Belegt am Asset und an der gerenderten Komposition, ob die Alpha-Maske oder die
Farbe im transparenten Bereich beschaedigt ist. Erzeugt den Kandidatenpack und
die Vorher/Nachher-Bilder. Alle Zahlen sind mit diesem Skript reproduzierbar.
"""
import os, json, glob
import numpy as np
from PIL import Image, ImageDraw

BASE = os.path.dirname(os.path.abspath(__file__))
LANE = os.path.abspath(os.path.join(BASE, '..', '..', '..'))
HD = os.path.join(LANE, 'hd')
FRAMES = sorted(glob.glob(os.path.join(HD, 'costumes', 'LFLF_0013_AKOS_0063_aframe_*.png')))
CAND = os.path.join(BASE, 'kandidatenpack', 'costumes')
os.makedirs(CAND, exist_ok=True)


def stats_asset(path):
    im = Image.open(path).convert('RGBA')
    a = np.asarray(im.getchannel('A')).astype(np.int16)
    rgb = np.asarray(im.convert('RGB')).astype(np.int16)
    n = a.size
    h = np.bincount(a.ravel(), minlength=256)
    da = np.abs(np.diff(a, axis=1)); db = np.abs(np.diff(a, axis=0))
    pairs = da.size + db.size
    t = rgb[a == 0]
    v = rgb[a > 0]
    return {
        'size': list(im.size), 'pixels': int(n),
        'alpha0': float(h[0] / n), 'alpha255': float(h[255] / n),
        'alpha_mid': float(h[1:255].sum() / n),
        'alpha_distinct': int((h > 0).sum()),
        'hard_edge_frac': float((int((da == 255).sum()) + int((db == 255).sum())) / pairs),
        'transparent_rgb_mean': t.mean(axis=0).round(1).tolist() if len(t) else None,
        'transparent_white_frac': float((t.min(axis=1) > 200).mean()) if len(t) else 0.0,
        'transparent_green_frac': float(((t[:, 1] > t[:, 0] + 20) & (t[:, 1] > t[:, 2] + 20)).mean()) if len(t) else 0.0,
        'visible_white_frac': float((v.min(axis=1) > 200).mean()),
        'visible_green_frac': float(((v[:, 1] > v[:, 0] + 20) & (v[:, 1] > v[:, 2] + 20)).mean()),
    }


def recover_rgb(rgb, a, opaque_mean):
    """Ersetzt die weisse Farbkontamination durch ein weiches, alpha-gewichtetes
    Farbfeld. Die Alpha-Maske bleibt unangetastet. Nebel hat eine Farbe und
    wechselt nur seine Deckung; dadurch verschwinden Weiss/Gruen-Spruenge."""
    h, w = a.shape
    # Nur mittlere/hohe Deckung traegt Farbe bei; die weissen Low-Alpha-Pixel
    # duerfen das Farbfeld nicht aufhellen.
    wgt = np.clip((a.astype(np.float64) - 96.0) / (255.0 - 96.0), 0.0, 1.0)
    scale = max(8, min(w, h) // 24)
    sw, sh = max(1, w // scale), max(1, h // scale)

    def blur(x):
        im = Image.fromarray(x.astype(np.float32), 'F')
        small = im.resize((sw, sh), Image.BOX)
        return np.asarray(small.resize((w, h), Image.BILINEAR)).astype(np.float64)

    ws = blur(wgt)
    out = np.zeros_like(rgb, dtype=np.float64)
    for c in range(3):
        num = blur(rgb[..., c].astype(np.float64) * wgt)
        out[..., c] = np.where(ws > 0.02, num / np.maximum(ws, 1e-6), opaque_mean[c])
    out = np.clip(out, 0, 255)
    out[a == 0] = 0.0
    return out.astype(np.uint8)


def build_candidate():
    rows = []
    for f in FRAMES:
        im = Image.open(f).convert('RGBA')
        rgb = np.asarray(im.convert('RGB'))
        a = np.asarray(im.getchannel('A'))
        opaque = rgb[a >= 250]
        om = opaque.mean(axis=0) if len(opaque) else np.array([0, 0, 0])
        newrgb = recover_rgb(rgb, a, om)
        out = np.dstack([newrgb, a])
        Image.fromarray(out, 'RGBA').save(os.path.join(CAND, os.path.basename(f)))
        before = stats_asset(f)
        after = stats_asset(os.path.join(CAND, os.path.basename(f)))
        rows.append({'frame': os.path.basename(f), 'before': before, 'after': after})
    return rows


def render_pair(bg, frame_rgba, x, y):
    """Vorher/Nachher ueber den echten HD-Hintergrund, Blendformel wie gfx.cpp."""
    src = np.asarray(frame_rgba.convert('RGBA')).astype(np.float64)
    comp = bg.astype(np.float64).copy()
    h, w = src.shape[:2]
    roi = comp[y:y + h, x:x + w]
    a = src[..., 3:4] / 255.0
    roi[:] = src[..., :3] * a + roi * (1.0 - a)  # a==0 -> Hintergrund
    return np.clip(comp, 0, 255).astype(np.uint8)


def metrics(img, alpha):
    d = np.abs(np.diff(img.astype(np.int16), axis=1)).max(axis=2)
    e = np.abs(np.diff(img.astype(np.int16), axis=0)).max(axis=2)
    pairs = d.size + e.size
    white = float((img.min(axis=2) > 200).mean())
    green = float(((img[:, :, 1] > img[:, :, 0] + 20) & (img[:, :, 1] > img[:, :, 2] + 20)).mean())
    return {
        'hard_edges_gt25_frac': float(((d > 25).sum() + (e > 25).sum()) / pairs),
        'hard_edges_gt60_frac': float(((d > 60).sum() + (e > 60).sum()) / pairs),
        'white_frac': white, 'green_frac': green,
        'semi_transparent_frac': float(((alpha > 0) & (alpha < 255)).mean()),
    }


def main():
    rows = build_candidate()
    with open(os.path.join(BASE, 'messung_asset.json'), 'w') as fh:
        json.dump(rows, fh, indent=1)
    with open(os.path.join(BASE, 'messung_asset.csv'), 'w') as fh:
        fh.write('frame,size,a0,a255,amid,hard_edge_frac,transp_white,transp_meanR,transp_meanG,transp_meanB,green_vis,green_transp\n')
        for r in rows:
            b = r['before']
            fh.write('%s,%dx%d,%.4f,%.4f,%.4f,%.6f,%.4f,%.1f,%.1f,%.1f,%.4f,%.4f\n' % (
                r['frame'], b['size'][0], b['size'][1], b['alpha0'], b['alpha255'], b['alpha_mid'],
                b['hard_edge_frac'], b['transparent_white_frac'],
                (b['transparent_rgb_mean'] or [0,0,0])[0], (b['transparent_rgb_mean'] or [0,0,0])[1],
                (b['transparent_rgb_mean'] or [0,0,0])[2],
                b['visible_green_frac'], b['transparent_green_frac']))

    # Repraesentativer Cel 2, Platzierung aus hd_state.log F=0: pos=(32,532)
    bg = np.asarray(Image.open(os.path.join(HD, 'backgrounds', '0013_plndrmap.png')).convert('RGB'))
    x, y = 32, 532
    f_before = FRAMES[2]
    f_after = os.path.join(CAND, 'LFLF_0013_AKOS_0063_aframe_2.png')
    before_full = render_pair(bg, Image.open(f_before), x, y)
    after_full = render_pair(bg, Image.open(f_after), x, y)
    im_before = Image.open(f_before)
    a = np.asarray(im_before.convert('RGBA').getchannel('A'))
    # Ausschnitt: dunkler Sumpf-Hintergrund mit viel sichtbarem Nebel (alpha>8).
    cw, ch = 640, 400
    acan = np.zeros(before_full.shape[:2], dtype=np.float64)
    hh, ww = a.shape
    acan[y:y + hh, x:x + ww] = a / 255.0
    luma = before_full.astype(np.float64).mean(axis=2)
    best = None
    for yy in range(0, before_full.shape[0] - ch, 40):
        for xx in range(0, before_full.shape[1] - cw, 40):
            cov = acan[yy:yy + ch, xx:xx + cw].mean()
            dark = max(0.0, 150.0 - luma[yy:yy + ch, xx:xx + cw].mean())
            score = cov * dark
            if best is None or score > best[0]:
                best = (score, xx, yy)
    _, x0, y0 = best
    cb = before_full[y0:y0 + ch, x0:x0 + cw]
    ca = after_full[y0:y0 + ch, x0:x0 + cw]
    acrop = a[max(0, y0 - y):min(a.shape[0], y0 - y + ch), max(0, x0 - x):min(a.shape[1], x0 - x + cw)]
    Image.fromarray(cb).save(os.path.join(BASE, 'VORHER_hd_crop.png'))
    Image.fromarray(ca).save(os.path.join(BASE, 'NACHHER_hd_crop.png'))
    Image.fromarray(cb).resize((cw * 2, ch * 2), Image.NEAREST).save(os.path.join(BASE, 'VORHER_zoom2x.png'))
    Image.fromarray(ca).resize((cw * 2, ch * 2), Image.NEAREST).save(os.path.join(BASE, 'NACHHER_zoom2x.png'))
    # Seite an Seite mit Beschriftung
    pad = 8
    pair = Image.new('RGB', (cw * 2 + pad * 3, ch * 2 + 40), (20, 20, 20))
    pair.paste(Image.fromarray(cb).resize((cw * 2, ch * 2), Image.NEAREST), (pad, 32))
    pair.paste(Image.fromarray(ca).resize((cw * 2, ch * 2), Image.NEAREST), (cw * 2 + pad * 2, 32))
    dr = ImageDraw.Draw(pair)
    dr.text((pad, 8), 'VORHER', fill=(255, 80, 80))
    dr.text((cw * 2 + pad * 2, 8), 'NACHHER', fill=(80, 255, 80))
    pair.save(os.path.join(BASE, 'VORHER_NACHHER_zoom2x.png'))

    rendered = {
        'cel': 'aframe_2', 'placement': [x, y], 'crop': [x0, y0, cw, ch],
        'before': metrics(cb, acrop), 'after': metrics(ca, acrop),
    }
    with open(os.path.join(BASE, 'messung_rendered.json'), 'w') as fh:
        json.dump(rendered, fh, indent=1)
    print(json.dumps(rendered, indent=1))
    # Aggregat ueber alle Frames
    def agg(key, side):
        return float(np.mean([r[side][key] for r in rows if r[side][key] is not None]))
    print('AGG before transp_white=%.4f green_vis=%.4f hard_edge=%.8f amid=%.4f' % (
        agg('transparent_white_frac', 'before'), agg('visible_green_frac', 'before'),
        agg('hard_edge_frac', 'before'), agg('alpha_mid', 'before')))
    print('AGG after  transp_white=%.4f green_vis=%.4f hard_edge=%.8f amid=%.4f' % (
        agg('transparent_white_frac', 'after'), agg('visible_green_frac', 'after'),
        agg('hard_edge_frac', 'after'), agg('alpha_mid', 'after')))


if __name__ == '__main__':
    main()
