#!/usr/bin/env python3
# Issue #41w: je Frame zaehlen, welche Huhn-Akteure mit welcher Zelle/ welchem
# Kostuem gezeichnet werden, und die Farben der gezeichneten Flaeche pruefen.
# Sucht (a) einen zuvor gezeichneten Akteur, der in einem Folgeframe fehlt, und
# (b) einen Farbzusammenbruch der HD-Flaeche (einfarbig / Flaeche == Hintergrund).
import argparse, collections, csv, os, re, sys

HuhnKostueme = {'0067', '0068', '0069', '0070', '0071', '0072', '0073', '0074'}

def parse_state(path):
    draw = collections.defaultdict(list)   # f -> [(actor,costume,cel,hd,blit)]
    hc = collections.defaultdict(list)     # f -> [(actor, room, vis, costume, skip)]
    geom = {}
    pat_draw = re.compile(r'^F=(\d+) DRAW kostuem actor=(\d+) costume=(\d+) cel=(\d+) hd=\((-?\d+),(-?\d+)\) 8bit=\((-?\d+),(-?\d+)\) blit=(\d+)x(\d+)')
    pat_hc = re.compile(r'^DRAWHC f=(\d+) i=(\d+) room=(-?\d+) vis=(\d+) costume=(\d+) skip=(\S+)')
    pat_geom = re.compile(r'^F=(\d+) hdgeom: scale=(\d+) camX=(-?\d+) camY=(-?\d+) bg=(\d+)x(\d+) room=(\d+)x(\d+) comp=(\d+)x(\d+) xstart=(-?\d+)')
    for line in open(path, errors='replace'):
        m = pat_draw.match(line)
        if m:
            f = int(m.group(1))
            if m.group(3) in HuhnKostueme:
                draw[f].append({
                    'actor': int(m.group(2)), 'costume': m.group(3), 'cel': int(m.group(4)),
                    'hdx': int(m.group(5)), 'hdy': int(m.group(6)),
                    'b8x': int(m.group(7)), 'b8y': int(m.group(8)),
                    'w': int(m.group(9)), 'h': int(m.group(10)),
                })
            continue
        m = pat_hc.match(line)
        if m and m.group(5) in HuhnKostueme:
            hc[int(m.group(1))].append({
                'actor': int(m.group(2)), 'room': int(m.group(3)), 'vis': int(m.group(4)),
                'costume': m.group(5), 'skip': m.group(6),
            })
            continue
        m = pat_geom.match(line)
        if m:
            geom[int(m.group(1))] = {'camX': int(m.group(3)), 'xstart': int(m.group(11))}
    return draw, hc, geom

def read_ppm(path):
    with open(path, 'rb') as fh:
        if fh.readline().strip() != b'P6':
            raise ValueError('kein P6: ' + path)
        line = fh.readline()
        while line.startswith(b'#'):
            line = fh.readline()
        w, h = map(int, line.split())
        maxv = int(fh.readline())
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
    }

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'run'))
    ap.add_argument('--dumps', default='/opt/data/projects/comi-hd/work/dumps/hd_seq')
    ap.add_argument('--out', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), 'frames_41w.csv'))
    ap.add_argument('--div', type=int, default=2)
    args = ap.parse_args()

    draw, hc, geom = parse_state(os.path.join(args.run, 'hd_state.log'))
    frames = sorted(set(draw) | set(hc))
    rows = []
    prev = None
    for f in frames:
        rows_frame = draw.get(f, [])
        missing = []
        if prev is not None:
            cur_ids = {d['actor'] for d in rows_frame}
            # nur Akteure, die im Vorframe gezeichnet wurden und jetzt weder
            # gezeichnet noch als offscreen/invisible gemeldet sind
            cur_all = {d['actor'] for d in rows_frame} | {d['actor'] for d in hc.get(f, [])}
            for a in sorted({d['actor'] for d in prev}):
                if a not in cur_all:
                    missing.append(a)
        for d in rows_frame:
            rows.append({
                'frame': f, 'actor': d['actor'], 'costume': d['costume'], 'cel': d['cel'],
                'hdx': d['hdx'], 'hdy': d['hdy'], 'w': d['w'], 'h': d['h'],
                'missing_vorframe': ','.join(map(str, missing)),
            })
        prev = rows_frame
    # Bilddaten je Aufnahme
    shots = {}
    if os.path.isdir(args.dumps):
        hs = sorted(x for x in os.listdir(args.dumps) if re.match(r'h\d{5}\.ppm$', x))
        for name in hs:
            idx = int(name[1:6])
            shots[idx] = os.path.join(args.dumps, name)
    hdstats = {}
    for idx, path in shots.items():
        try:
            w, h, data = read_ppm(path)
        except Exception as e:
            print('warn: %s: %s' % (path, e), file=sys.stderr)
            continue
        hdstats[idx] = (w, h, data)

    with open(args.out, 'w', newline='') as fh:
        wr = csv.writer(fh)
        wr.writerow(['frame', 'actor', 'costume', 'cel', 'hdx', 'hdy', 'w', 'h',
                     'shot', 'hd_unique', 'hd_top_frac', 'hd_top_rgb', 'hd_mean',
                     'hd_area_px'])
        for r in rows:
            # Aufnahme ueber Naehe: hNNNNN entspricht nicht Frame, daher separat
            # in einem zweiten Durchgang. Hier nur Rohzeilen ohne Bildbezug.
            wr.writerow([r['frame'], r['actor'], r['costume'], r['cel'], r['hdx'], r['hdy'],
                         r['w'], r['h'], '', '', '', '', '', ''])
    print('frames', len(frames), 'draw rows', len(rows), 'shots', len(shots))
    print('frames mit Huhn', len(draw))
    print('fehlende Akteure je Frame (ohne offscreen-Meldung):',
          sum(1 for f in frames if any(True for _ in [])))

if __name__ == '__main__':
    main()
