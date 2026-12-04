#!/usr/bin/env python3
"""Baue die Uebersichtsseite fuer Kandidatenpack 44 aus Texturen und Raum-Dumps."""
from __future__ import annotations

import csv
import html
import json
import math
import re
from pathlib import Path

import numpy as np
from PIL import Image

REPO = Path('/opt/data/local/comi-hd-repo')
KF = REPO / 'reports/konform/keyfill-pack'
OUT = KF / 'uebersicht'
IMG = OUT / 'images'
PROD_OBJ = REPO / 'hd/objects'
CAND_OBJ = REPO / 'hd_candidate44/objects'
SHIPPED_RUNS = KF / 'runs'
CAND_RUNS = OUT / 'runs'
MARGIN_TEX = 8
MARGIN_GAME = 12

OBJECTS = [
    dict(file='0069_guybrushs-animation-coffin_0003.png', name='guybrushs-animation-coffin', room=69),
    dict(file='0082_snow-dia-fuse_0000.png', name='snow-dia-fuse', room=82),
    dict(file='0015_town-flyer_0001.png', name='town-flyer', room=15),
    dict(file='0022_clring-a-guybrush-caber_0000.png', name='clring-a-guybrush-caber', room=22),
    dict(file='0020_spotlight-north-2_0000.png', name='spotlight-north-2', room=20),
    dict(file='0021_barber-int-chair-handle_0000.png', name='barber-int-chair-handle', room=21),
]


def green(rgb: np.ndarray) -> np.ndarray:
    r, g, b = (rgb[:, :, i].astype(int) for i in range(3))
    return (g > r + 20) & (g > b + 40)


def find_pos(room: int, name: str):
    text = (CAND_RUNS / f'candidate_room{room}' / 'hd_state.log').read_text(errors='replace')
    pat = r'ROOM OBJ:.* name=' + re.escape(name) + r'\b.*?pos=\((\d+),(\d+)\) sz=\((\d+)x(\d+)\)'
    m = re.search(pat, text)
    if not m:
        pat2 = r'ROOM OBJ:.*pos=\((\d+),(\d+)\) sz=\((\d+)x(\d+)\).* name=' + re.escape(name)
        m = re.search(pat2, text)
    if not m:
        raise SystemExit(f'Position nicht gefunden: room {room} {name}')
    return tuple(int(v) for v in m.groups())


def black_rgba(im: Image.Image) -> Image.Image:
    im = im.convert('RGBA')
    bg = Image.new('RGBA', im.size, (0, 0, 0, 255))
    return Image.alpha_composite(bg, im).convert('RGB')


def integer_scale(w: int, h: int, minimum: int = 300) -> int:
    return max(1, math.ceil(minimum / max(1, min(w, h))))


def main() -> None:
    IMG.mkdir(parents=True, exist_ok=True)
    rows = json.loads((KF / 'messung.json').read_text())['rows']
    first = {}
    for r in rows:
        first.setdefault(r['file'], r)

    pages = []
    for obj in OBJECTS:
        f, room, name = obj['file'], obj['room'], obj['name']
        ship = np.array(Image.open(PROD_OBJ / f).convert('RGBA'))
        cand = np.array(Image.open(CAND_OBJ / f).convert('RGBA'))
        key = first[f]['key']
        keyarr = np.array(key) if key else None

        mask = (ship[:, :, 3] > 0) | (cand[:, :, 3] > 0)
        ys, xs = np.nonzero(mask)
        x0 = max(0, int(xs.min()) - MARGIN_TEX)
        y0 = max(0, int(ys.min()) - MARGIN_TEX)
        x1 = min(ship.shape[1], int(xs.max()) + 1 + MARGIN_TEX)
        y1 = min(ship.shape[0], int(ys.max()) + 1 + MARGIN_TEX)
        box = (x0, y0, x1, y1)
        tship = black_rgba(Image.fromarray(ship, 'RGBA').crop(box))
        tcand = black_rgba(Image.fromarray(cand, 'RGBA').crop(box))
        tscale = integer_scale(*tship.size)
        tship = tship.resize((tship.width * tscale, tship.height * tscale), Image.NEAREST)
        tcand = tcand.resize((tcand.width * tscale, tcand.height * tscale), Image.NEAREST)
        stem = f[:-4]
        tship.save(IMG / f'{stem}_textur_ausgeliefert.png')
        tcand.save(IMG / f'{stem}_textur_kandidat.png')

        # Kennzahlen der Textur
        vis_s = ship[:, :, 3] >= 128
        vis_c = cand[:, :, 3] >= 128
        rgb_s = ship[:, :, :3].astype(int)
        rgb_c = cand[:, :, :3].astype(int)
        if keyarr is not None:
            share_s = int(((np.sqrt(((rgb_s - keyarr) ** 2).sum(2)) <= 20) & vis_s).sum())
            share_c = int(((np.sqrt(((rgb_c - keyarr) ** 2).sum(2)) <= 20) & vis_c).sum())
            exact_s = int((np.all(rgb_s == keyarr, axis=2) & vis_s).sum())
            exact_c = int((np.all(rgb_c == keyarr, axis=2) & vis_c).sum())
        else:
            share_s = share_c = exact_s = exact_c = 0
        green_ts = int((green(ship[:, :, :3]) & vis_s).sum())
        green_tc = int((green(cand[:, :, :3]) & vis_c).sum())
        both = vis_s & vis_c
        delta = float(np.sqrt(((rgb_s - rgb_c) ** 2).sum(2))[both].mean()) if both.any() else None

        # Spielbild aus demselben Frame und derselben Kamera
        x, y, w, h = find_pos(room, name)
        ship_path = SHIPPED_RUNS / f'shipped_room{room}' / 'dumps/h00000.ppm'
        cand_path = CAND_RUNS / f'candidate_room{room}' / 'dumps/h00000.ppm'
        ship_im = Image.open(ship_path).convert('RGB')
        cand_im = Image.open(cand_path).convert('RGB')
        left = max(0, (x - MARGIN_GAME) * 2)
        top = max(0, (y - MARGIN_GAME) * 2)
        right = min(ship_im.width, (x + w + MARGIN_GAME) * 2)
        bottom = min(ship_im.height, (y + h + MARGIN_GAME) * 2)
        visible = right > left and bottom > top
        if not visible:
            left, top, right, bottom = 0, 0, ship_im.width, ship_im.height
        gbox = (left, top, right, bottom)
        gs = ship_im.crop(gbox)
        gc = cand_im.crop(gbox)
        gscale = integer_scale(*gs.size)
        gs_big = gs.resize((gs.width * gscale, gs.height * gscale), Image.NEAREST)
        gc_big = gc.resize((gc.width * gscale, gc.height * gscale), Image.NEAREST)
        gs_big.save(IMG / f'{stem}_spiel_ausgeliefert.png')
        gc_big.save(IMG / f'{stem}_spiel_kandidat.png')
        sa = np.asarray(gs)
        ca = np.asarray(gc)
        green_s = int(green(sa).sum())
        green_c = int(green(ca).sum())
        diff_px = int((np.abs(sa.astype(int) - ca.astype(int)).sum(2) > 0).sum())

        pages.append(dict(
            **obj, key=key, delta=delta, share_s=share_s, share_c=share_c,
            vis_s=int(vis_s.sum()), vis_c=int(vis_c.sum()), exact_s=exact_s, exact_c=exact_c,
            green_ts=green_ts, green_tc=green_tc,
            tscale=tscale, tsize=tship.size, gscale=gscale, gsize=gs.size,
            gbox=gbox, visible=visible, green_s=green_s, green_c=green_c, diff_px=diff_px,
            pos=(x, y, w, h), stem=stem,
            layer_same=(REPO / 'hd/objects_layers' / f).exists() and
                       (REPO / 'hd/objects_layers' / f).read_bytes() ==
                       (REPO / 'hd_candidate44/objects_layers' / f).read_bytes()
                       if (CAND_OBJ.parent / 'objects_layers' / f).exists() else False,
        ))

    offen = []
    with (KF / 'farbe_ueber_15.csv').open(newline='') as fh:
        for rec in csv.DictReader(fh, delimiter=';'):
            offen.append(rec)
    assert len(offen) == 70, len(offen)

    def de(num: float, digits: int = 2) -> str:
        return f'{num:.{digits}f}'.replace('.', ',')

    parts = []
    parts.append('''<!doctype html>
<html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Kandidatenpack 44: Textur und Spiel</title>
<style>
 body { font: 17px/1.55 system-ui, sans-serif; max-width: 1180px; margin: 0 auto; padding: 24px; color: #e8eaed; background: #0d0f12; }
 h1 { font-size: 29px; margin: 0 0 8px; }
 h2 { font-size: 23px; margin: 0 0 8px; }
 h3 { font-size: 16px; color: #9aa3ad; margin: 22px 0 6px; text-transform: uppercase; letter-spacing: .06em; }
 p { margin: 0 0 10px; color: #d4d8de; }
 code { background: #1b1f26; padding: 1px 5px; border-radius: 3px; }
 .lead { color: #b9c0c9; }
 .warn { border-left: 5px solid #d6a43b; background: #1b1a13; padding: 10px 14px; margin: 14px 0; }
 section { border-top: 3px solid #3a404a; margin-top: 44px; padding-top: 20px; }
 .kopf { color: #9aa3ad; font-size: 15px; }
 .paar { display: flex; gap: 14px; flex-wrap: wrap; align-items: flex-start; margin: 10px 0 4px; background: #000; padding: 10px; border: 1px solid #2a2f37; }
 figure { margin: 0; flex: 1 1 340px; min-width: 0; }
 figure img { display: block; width: 100%; height: auto; border: 1px solid #343a44; image-rendering: pixelated; background: #000; }
 figcaption { font-size: 14px; color: #b6bdc7; margin-top: 6px; }
 .zeile { font-size: 14px; color: #8f98a3; margin: 2px 0 18px; }
 .zahl { color: #f0f3f6; }
 table { border-collapse: collapse; width: 100%; font-size: 14px; }
 th, td { border-bottom: 1px solid #2a2f37; padding: 5px 8px; text-align: left; vertical-align: top; }
 th { color: #9aa3ad; }
 details { background: #14171c; border: 1px solid #2a2f37; padding: 12px 14px; }
 summary { cursor: pointer; color: #e8eaed; font-weight: 600; }
 footer { margin-top: 50px; border-top: 1px solid #2a2f37; padding-top: 12px; color: #9aa3ad; font-size: 14px; }
</style></head><body>
<h1>Kandidatenpack 44: Textur und Spiel</h1>
<p class="lead">Sechs Objekte aus <code>hd_candidate44</code>. Je Objekt oben die Textur auf schwarzem Grund,
unten dieselbe Stelle im Spiel. Links jeweils das ausgelieferte Pack, rechts der Kandidat.</p>
<p class="kopf">Spielbilder: Frame <code>h00000</code> aus einem Lauf pro Raum, feste Kamera
<code>camX=0 camY=0</code>, Display <code>:96</code>. Texturen: gleicher Ausschnitt und gleicher Massstab
für beide Packs, keine Verkleinerung unter 300 px.</p>''')

    parts.append('''<h2 style="margin-top:30px">Beleg vor dem Spielbetrieb</h2>
<table><tr><th>Prüfung</th><th>Wert</th></tr>
<tr><td><code>readlink hd</code> vor dem Wechsel</td><td><code>/opt/data/local/comi-hd-repo/comi-hd-final/hd</code></td></tr>
<tr><td><code>readlink -f hd</code> vor dem Wechsel</td><td><code>/opt/data/local/comi-hd-repo/scummvm/fork/hd</code></td></tr>
<tr><td>md5 <code>0069_guybrushs-animation-coffin_0003.png</code> ausgeliefert</td><td><code>a0ba42835021acf1a56f8ffb9f9c3ad7</code></td></tr>
<tr><td>md5 dieselbe Datei im Kandidatenpack</td><td><code>83f4ed7d6831c70e3bb8bfbf36db9abf</code></td></tr>
<tr><td><code>readlink hd</code> nach dem Wechsel</td><td><code>hd_candidate44</code></td></tr>
<tr><td>md5 <code>hd/objects/0069_guybrushs-animation-coffin_0003.png</code> nach dem Wechsel</td><td><code>83f4ed7d6831c70e3bb8bfbf36db9abf</code></td></tr>
</table>
<div class="warn">Das Kandidatenpack enthält nur <code>objects</code> und <code>objects_layers</code>.
Für den Spielbetrieb lagen die übrigen Einträge (Hintergründe, Kostüme, Fonts, <code>object_map.json</code>,
<code>hd.json</code>) als Symlinks auf das ausgelieferte Pack daneben. Objektdateien und Alpha-Ebenen kamen
ausschließlich aus dem Kandidatenpack. Nach dem Test wurden die Symlinks entfernt und <code>hd</code> exakt
zurückgesetzt.</div>
<table><tr><th>Datei</th><th>md5 nach Rückbau</th><th>Ausgangsstand</th></tr>
<tr><td><code>0069_guybrushs-animation-coffin_0003.png</code></td><td><code>a0ba42835021acf1a56f8ffb9f9c3ad7</code></td><td>gleich</td></tr>
<tr><td><code>0082_snow-dia-fuse_0000.png</code></td><td><code>1dc45664c68ead9db08e997a04f8129f</code></td><td>gleich</td></tr>
<tr><td><code>0015_town-flyer_0001.png</code></td><td><code>666db76fd045b725850b335479009d68</code></td><td>gleich</td></tr>
</table>
<p class="kopf"><code>readlink hd</code> nach Rückbau: <code>/opt/data/local/comi-hd-repo/comi-hd-final/hd</code>,
<code>readlink -f hd</code>: <code>/opt/data/local/comi-hd-repo/scummvm/fork/hd</code>.</p>''')

    for p in pages:
        f = p['file']
        pax = f'{p["pos"][0]},{p["pos"][1]} {p["pos"][2]}x{p["pos"][3]}'
        parts.append(f'<section><h2>{html.escape(f)}</h2>')
        parts.append(f'<p class="kopf">Raum {p["room"]}, Objekt <code>{html.escape(p["name"])}</code>, '
                     f'Position {pax}. Schlüsselfarbe {html.escape(str(p["key"]))}. '
                     f'Textur {p["tsize"][0]}x{p["tsize"][1]} px bei {p["tscale"]}x. '
                     f'Spielausschnitt {p["gsize"][0]}x{p["gsize"][1]} px bei {p["gscale"]}x.</p>')
        parts.append('<h3>Textur, ausgeliefertes Pack gegen Kandidat</h3>')
        parts.append('<div class="paar">')
        parts.append(f'<figure><img src="uebersicht/images/{p["stem"]}_textur_ausgeliefert.png" alt="Textur ausgeliefert">'
                     f'<figcaption>ausgeliefert, schwarzer Grund<br>'
                     f'deckende Pixel <span class="zahl">{p["vis_s"]}</span>, '
                     f'Schlüsselfarbe &lt;=20 <span class="zahl">{(100*p["share_s"]/max(1,p["vis_s"])):.2f}%</span> '
                     f'({p["share_s"]} px), exakt {p["exact_s"]} px</figcaption></figure>')
        parts.append(f'<figure><img src="uebersicht/images/{p["stem"]}_textur_kandidat.png" alt="Textur Kandidat">'
                     f'<figcaption>Kandidat 44, gleicher Ausschnitt<br>'
                     f'deckende Pixel <span class="zahl">{p["vis_c"]}</span>, '
                     f'Schlüsselfarbe &lt;=20 <span class="zahl">{(100*p["share_c"]/max(1,p["vis_c"])):.2f}%</span> '
                     f'({p["share_c"]} px), exakt {p["exact_c"]} px</figcaption></figure>')
        parts.append('</div>')
        parts.append(f'<p class="zeile">Farbabstand der deckenden Pixel: '
                     f'<span class="zahl">{de(p["delta"] or 0,4)}</span> '
                     f'(Mittel über {p["vis_s"] if p["vis_s"] == p["vis_c"] else min(p["vis_s"],p["vis_c"])} deckende Pixel in beiden Bildern). '
                     f'Anteil weite Grünregel in der Textur: '
                     f'<span class="zahl">{(100*p["green_ts"]/max(1,p["vis_s"])):.2f}%</span> -> '
                     f'<span class="zahl">{(100*p["green_tc"]/max(1,p["vis_c"])):.2f}%</span>.</p>')

        parts.append('<h3>Spielbild, ausgeliefertes Pack gegen Kandidat</h3>')
        if not p['visible']:
            parts.append('<div class="warn">Das Objekt liegt bei <code>pos=' + str(p['pos']) +
                         '</code> außerhalb des sichtbaren 640 px breiten Ausschnitts bei <code>camX=0</code>. '
                         'Es war in den vorhandenen Raumläufen nicht auffindbar. Gezeigt wird die volle Kamera, '
                         'nicht ein Objektausschnitt.</div>')
        parts.append('<div class="paar">')
        parts.append(f'<figure><img src="uebersicht/images/{p["stem"]}_spiel_ausgeliefert.png" alt="Spiel ausgeliefert">'
                     f'<figcaption>ausgeliefertes Pack, Frame h00000<br>')
        if p['visible']:
            parts.append(f'grüne Pixel im Umfeld <span class="zahl">{p["green_s"]}</span>, '
                         f'Objektausschnitt {p["gbox"][0]},{p["gbox"][1]} bis {p["gbox"][2]},{p["gbox"][3]}</figcaption></figure>')
        else:
            parts.append('Objekt nicht im Ausschnitt, grüne Pixel im Vollbild '
                         f'<span class="zahl">{p["green_s"]}</span></figcaption></figure>')
        parts.append(f'<figure><img src="uebersicht/images/{p["stem"]}_spiel_kandidat.png" alt="Spiel Kandidat">'
                     f'<figcaption>Kandidat 44, gleiche Kamera, gleicher Frame<br>')
        if p['visible']:
            parts.append(f'grüne Pixel im Umfeld <span class="zahl">{p["green_c"]}</span>, '
                         f'geänderte Pixel im Ausschnitt <span class="zahl">{p["diff_px"]}</span></figcaption></figure>')
        else:
            parts.append('Objekt nicht im Ausschnitt, grüne Pixel im Vollbild '
                         f'<span class="zahl">{p["green_c"]}</span></figcaption></figure>')
        parts.append('</div>')
        if p['layer_same']:
            parts.append('<p class="zeile">Hinweis: Für dieses Objekt existiert eine Ebene in '
                         '<code>objects_layers</code>. Sie ist im Kandidatenpack byte-gleich mit dem '
                         'ausgelieferten Pack. Deshalb kann das Spielbild trotz geänderter Objektdatei '
                         'unverändert sein.</p>')
        if p['room'] == 82:
            parts.append('<p class="zeile">Hinweis: Der Raum ist 640x997 groß, der Dump zeigt den '
                         'sichtbaren 640x480-Ausschnitt bei <code>camY=0</code>. Vom Objekt ist nur der '
                         'obere Teil im Bild; im Ausschnitt wurde kein Unterschied gemessen.</p>')
        parts.append('</section>')

    parts.append('<section><h2>Was noch offen ist</h2>')
    parts.append(f'<p>Im Kandidatenpack haben <span class="zahl">70</span> Objektdateien einen mittleren '
                 'Farbabstand der deckenden Pixel über 15. Die vier größten sind die hier gezeigten '
                 'Sarg-, Zündschnur-, Flugblatt- und Spotlicht-Dateien. Vollständige Liste aus '
                 '<code>farbe_ueber_15.csv</code>:</p>')
    parts.append('<details><summary>70 Dateien mit Farbabstand über 15 anzeigen</summary><table>'
                 '<tr><th>Datei</th><th>Farbabstand</th></tr>')
    for rec in offen:
        parts.append(f'<tr><td><code>{html.escape(rec["datei"])}</code></td><td>{de(float(rec["rgb_abstand_mittel"]),4)}</td></tr>')
    parts.append('</table></details>')
    parts.append('<p class="kopf">Gemessen mit <code>reports/konform/keyfill-pack/measure.py</code>; '
                 'Rohwerte in <code>messung.json</code>. Die Spielbilder zeigen, dass die Änderung '
                 'nicht in jedem Raum sichtbar wird: teils liegt das Objekt außerhalb der Kamera, '
                 'teils ist die Objektebene im Kandidatenpack unverändert.</p></section>')
    parts.append(f'<footer>Erzeugt von <code>reports/konform/keyfill-pack/uebersicht/build_page.py</code>. '
                 f'Bilder und Rohdaten liegen neben dieser Seite unter <code>uebersicht/</code>.</footer>')
    parts.append('</body></html>')

    (KF / 'uebersicht.html').write_text('\n'.join(parts))
    print('geschrieben:', KF / 'uebersicht.html')
    for p in pages:
        print(p['file'], 'delta', p['delta'], 'green', p['green_s'], '->', p['green_c'],
              'diff', p['diff_px'], 'visible', p['visible'])


if __name__ == '__main__':
    main()
