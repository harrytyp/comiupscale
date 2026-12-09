#!/usr/bin/env python3
# Issue #41w: je Frame zaehlen, welche Huhn-Akteure mit welcher Zelle/ welchem
# Kostuem gezeichnet werden, und die Farben der gezeichneten HD-Flaeche pruefen.
# Sucht (a) einen zuvor gezeichneten Akteur, der im naechsten Frame gleicher
# Kamera fehlt, und (b) einen Farbzusammenbruch (Flaeche einfarbig / keine
# Textur / mittlere Farbe springt).
import argparse, collections, csv, os, re, sys
try:
    from PIL import Image
except Exception:
    Image = None

# Huhn-Kostueme nach issue47u (Raum 14: 0067..0070). 0073/0074 sind
# Standbilder/andere Akteure, 0072 ist ein kleiner bewegter Kritter (4x4..44x40).
HUHN = {'0067', '0068', '0069', '0070'}

def parse_state(path):
    draw = collections.defaultdict(list)
    hc = collections.defaultdict(list)
    pat_draw = re.compile(r'^F=(\d+) DRAW kostuem actor=(\d+) costume=(\d+) cel=(\d+) hd=\((-?\d+),(-?\d+)\) 8bit=\((-?\d+),(-?\d+)\) blit=(\d+)x(\d+)')
    pat_hc = re.compile(r'^DRAWHC f=(\d+) i=(\d+) room=(-?\d+) vis=(\d+) costume=(\d+) skip=(\S+)')
    for line in open(path, errors='replace'):
        m = pat_draw.match(line)
        if m:
            if m.group(3) in HUHN:
                draw[int(m.group(1))].append({
                    'actor': int(m.group(2)), 'costume': m.group(3), 'cel': int(m.group(4)),
                    'hdx': int(m.group(5)), 'hdy': int(m.group(6)),
                    'b8x': int(m.group(7)), 'b8y': int(m.group(8)),
                    'w': int(m.group(9)), 'h': int(m.group(10)), 'skip': '-',
                })
            continue
        m = pat_hc.match(line)
        if m and m.group(5) in HUHN:
            hc[int(m.group(1))].append({
                'actor': int(m.group(2)), 'room': int(m.group(3)), 'vis': int(m.group(4)),
                'costume': m.group(5), 'skip': m.group(6),
            })
    return draw, hc

def parse_frames(path):
    shot_frame = {}
    if not os.path.exists(path):
        return shot_frame
    for line in open(path):
        p = line.split()
        if len(p) >= 2 and '=' in p[1]:
            shot_frame[int(p[0])] = int(p[1].split('=')[1])
    return shot_frame

def parse_cam(path):
    cam = {}
    if not os.path.exists(path):
        return cam
    for line in open(path):
        p = line.split()
        if len(p) >= 2:
            cam[int(p[0])] = int(p[1])
    return cam

def read_ppm(path):
    with open(path, 'rb') as fh:
        if fh.readline().strip() != b'P6':
            raise ValueError('kein P6: ' + path)
        line = fh.readline()
        while line.startswith(b'#'):
            line = fh.readline()
        w, h = map(int, line.split())
        int(fh.readline())
        data = fh.read()
    return w, h, data

def box_stats(w, h, data, x, y, bw, bh):
    x0 = max(0, x); y0 = max(0, y)
    x1 = min(w, x + bw); y1 = min(h, y + bh)
    if x1 <= x0 or y1 <= y0:
        return None
    colors = collections.Counter()
    sums = [0, 0, 0]; n = 0
    for yy in range(y0, y1):
        row = yy * w * 3
        for xx in range(x0, x1):
            i = row + xx * 3
            r, g, b = data[i], data[i + 1], data[i + 2]
            colors[(r, g, b)] += 1
            sums[0] += r; sums[1] += g; sums[2] += b; n += 1
    if n == 0:
        return None
    top = colors.most_common(1)[0]
    return {
        'n': n, 'unique': len(colors),
        'top_frac': top[1] / n, 'top_rgb': '%d/%d/%d' % top[0],
        'mean': '%d/%d/%d' % (sums[0] // n, sums[1] // n, sums[2] // n),
        'r': sums[0] // n, 'g': sums[1] // n, 'b': sums[2] // n,
    }

def main():
    base = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', default=os.path.join(base, 'run_force'))
    ap.add_argument('--dumps', default='/opt/data/projects/comi-hd/work/dumps/hd_seq')
    ap.add_argument('--out', default=os.path.join(base, 'frames_41w.csv'))
    ap.add_argument('--colorout', default=os.path.join(base, 'farben_shots_41w.csv'))
    ap.add_argument('--div', type=int, default=2)
    args = ap.parse_args()

    draw, hc = parse_state(os.path.join(args.run, 'hd_state.log'))
    shot_frame = parse_frames(os.path.join(args.dumps, 'frames.txt'))
    cam = parse_cam(os.path.join(args.dumps, 'cam.txt'))
    frames = sorted(set(draw) | set(hc))

    # Kamera je Frame: letzter Shot mit frame <= f
    sf = sorted((fr, sh) for sh, fr in shot_frame.items())
    def frame_cam(f):
        best = None
        for fr, sh in sf:
            if fr <= f:
                best = sh
            else:
                break
        return cam.get(best, -1) if best is not None else -1

    # (a) fehlender Akteur im naechsten Frame gleicher Kamera
    missing_events = []
    for i in range(len(frames) - 1):
        f, fn = frames[i], frames[i + 1]
        if fn != f + 1:
            continue
        if frame_cam(f) != frame_cam(fn):
            continue
        drawn_f = {d['actor'] for d in draw.get(f, [])}
        drawn_n = {d['actor'] for d in draw.get(fn, [])}
        reported_n = {d['actor'] for d in hc.get(fn, [])}
        # Akteur war gezeichnet und ist jetzt weder gezeichnet noch gemeldet
        for a in sorted(drawn_f - drawn_n - reported_n):
            missing_events.append((f, fn, a, frame_cam(f)))

    # Bildbezug Shot -> Frame
    rows = []
    color_rows = []
    hdstats = {}
    hs = sorted(x for x in os.listdir(args.dumps) if re.match(r'h\d{5}\.ppm$', x)) if os.path.isdir(args.dumps) else []
    bgimg = None
    if Image is not None:
        bgpfad = os.path.join(base, 'run_force', 'hd', 'backgrounds', 'bg_0014.png')
        if not os.path.exists(bgpfad):
            bgpfad = '/opt/data/local/comi-hd-repo/hd/backgrounds/bg_0014.png'
        try:
            bgimg = Image.open(bgpfad).convert('RGB')
        except Exception as e:
            print('warn: Hintergrund %s: %s' % (bgpfad, e), file=sys.stderr)
    for name in hs:
        shot = int(name[1:6])
        f = shot_frame.get(shot)
        if f is None:
            continue
        try:
            w, h, data = read_ppm(os.path.join(args.dumps, name))
        except Exception as e:
            print('warn: %s: %s' % (name, e), file=sys.stderr)
            continue
        hdstats[shot] = (w, h, data)
        camhd = cam.get(shot, -1) * 4
        for d in draw.get(f, []):
            # hd=(x,y) ist der Anker; je nach Blickrichtung liegt der Blit links
            # (gespiegelt) oder rechts vom Anker. Beide Lagen pruefen und die mit
            # mehr Vordergrund gegen den Hintergrund nehmen.
            kandidaten = []
            for seite in ('links', 'rechts'):
                L = d['hdx'] - d['w'] if seite == 'links' else d['hdx']
                T = d['hdy']
                x0 = L // args.div; y0 = T // args.div
                bw = d['w'] // args.div; bh = d['h'] // args.div
                st = box_stats(w, h, data, x0, y0, bw, bh)
                bgdiff = ''
                bgfrac = ''
                if bgimg is not None and st:
                    bx = camhd + L; by = T
                    bx0 = max(0, bx); by0 = max(0, by)
                    bx1 = min(bgimg.width, bx + d['w']); by1 = min(bgimg.height, by + d['h'])
                    if bx1 > bx0 and by1 > by0:
                        bgc = bgimg.crop((bx0, by0, bx1, by1))
                        hx0 = x0; hy0 = y0
                        hx1 = min(w, x0 + bw); hy1 = min(h, y0 + bh)
                        if hx1 > hx0 and hy1 > hy0:
                            hdimg = Image.frombytes('RGB', (w, h), data).crop((hx0, hy0, hx1, hy1))
                            bgc = bgc.resize(hdimg.size)
                            hp = hdimg.load(); bp = bgc.load()
                            ndiff = 0; tot = 0; sd = 0
                            for yy in range(hdimg.size[1]):
                                for xx in range(hdimg.size[0]):
                                    hr, hg, hb = hp[xx, yy]; br, bg2, bb = bp[xx, yy]
                                    dd = max(abs(hr - br), abs(hg - bg2), abs(hb - bb))
                                    sd += dd; tot += 1
                                    if dd > 24:
                                        ndiff += 1
                            if tot:
                                bgdiff = '%.3f' % (ndiff / tot)
                                bgfrac = '%.1f' % (sd / tot)
                kandidaten.append((float(bgdiff) if bgdiff != '' else -1.0, seite, st,
                                   bgdiff, bgfrac))
            _, seite, s, bgdiff, bgfrac = max(kandidaten, key=lambda t: t[0])
            color_rows.append({
                'shot': shot, 'frame': f, 'actor': d['actor'], 'costume': d['costume'],
                'cel': d['cel'], 'hdx': d['hdx'], 'hdy': d['hdy'], 'w': d['w'], 'h': d['h'],
                'blitseite': seite,
                'cam': cam.get(shot, -1),
                'px': s['n'] if s else 0, 'unique': s['unique'] if s else 0,
                'top_frac': '%.3f' % s['top_frac'] if s else '',
                'top_rgb': s['top_rgb'] if s else '',
                'mean': s['mean'] if s else '',
                'mean_r': s['r'] if s else '',
                'mean_g': s['g'] if s else '',
                'mean_b': s['b'] if s else '',
                'bg_diff_frac': bgdiff,
                'bg_mean_absdiff': bgfrac,
            })

    with open(args.out, 'w', newline='') as fh:
        wr = csv.writer(fh)
        wr.writerow(['frame', 'actor', 'costume', 'cel', 'hdx', 'hdy', 'w', 'h',
                     'cam', 'drawn_hd'])
        for f in frames:
            for d in draw.get(f, []):
                wr.writerow([f, d['actor'], d['costume'], d['cel'], d['hdx'], d['hdy'],
                             d['w'], d['h'], frame_cam(f), 1])
    with open(args.colorout, 'w', newline='') as fh:
        wr = csv.DictWriter(fh, fieldnames=list(color_rows[0].keys()) if color_rows else
                            ['shot', 'frame', 'actor', 'costume', 'cel', 'hdx', 'hdy',
                             'w', 'h', 'blitseite', 'cam', 'px', 'unique', 'top_frac', 'top_rgb',
                             'mean', 'mean_r', 'mean_g', 'mean_b', 'bg_diff_frac',
                             'bg_mean_absdiff'])
        wr.writeheader()
        wr.writerows(color_rows)

    # Zusammenfassung
    print('frames=%d drawframes=%d shots=%d' % (len(frames), len(draw), len(hs)))
    print('akteure=%s' % sorted({d['actor'] for f in draw for d in draw[f]}))
    print('kostueme=%s' % sorted({d['costume'] for f in draw for d in draw[f]}))
    print('fehlende_akteure_gleiche_kamera=%d' % len(missing_events))
    for e in missing_events[:20]:
        print('  fehlt F=%d->%d actor=%d cam=%d' % e)
    # Farbzusammenbruch: einfarbig / dominante Farbe >= 99% / unique <= 2
    collapse = [r for r in color_rows if r['px'] >= 100 and
                (r['unique'] <= 2 or float(r['top_frac']) >= 0.99)]
    print('farbe_einfarbig=%d von %d gezeichneten Huhnflaechen' % (len(collapse), len(color_rows)))
    for r in collapse[:20]:
        print('  ', r)
    # Flaeche ohne Vordergrund gegen Hintergrund (bg_diff_frac ~ 0) = nicht sichtbar
    unsichtbar = [r for r in color_rows if r['bg_diff_frac'] != '' and
                  r['px'] >= 100 and float(r['bg_diff_frac']) < 0.01]
    print('huhnflaeche_ohne_vordergrund=%d von %d' % (len(unsichtbar), len(color_rows)))
    for r in unsichtbar[:20]:
        print('  ', {k: r[k] for k in ('shot', 'frame', 'actor', 'costume', 'cel', 'cam',
                                       'px', 'unique', 'top_frac', 'bg_diff_frac')})
    # groesste Farbspruenge zwischen zwei aufeinanderfolgenden Shots gleicher Kamera
    byactor = collections.defaultdict(list)
    for r in color_rows:
        if r['px'] >= 100:
            byactor[r['actor']].append(r)
    jumps = []
    for a, rs in byactor.items():
        rs.sort(key=lambda r: r['shot'])
        for p, q in zip(rs, rs[1:]):
            if p['cam'] == q['cam']:
                dm = max(abs(int(p['mean_r']) - int(q['mean_r'])),
                         abs(int(p['mean_g']) - int(q['mean_g'])),
                         abs(int(p['mean_b']) - int(q['mean_b'])))
                jumps.append((dm, a, p['shot'], q['shot'], p['mean'], q['mean']))
    jumps.sort(reverse=True)
    print('groesste_farbspruenge_gleiche_kamera:')
    for j in jumps[:10]:
        print('  dmean=%d actor=%d shot %d->%d %s -> %s' % j)

if __name__ == '__main__':
    main()
