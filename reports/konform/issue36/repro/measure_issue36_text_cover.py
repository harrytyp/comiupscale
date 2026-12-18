#!/usr/bin/env python3
"""Issue-#36-Messung: Textpixel im 8-Bit-Pfad und im HD-Bild, Deckung durch HD-Objekt.

Rechnet nur auf vorhandenen PPM-Dumps (kein Build, kein Emulatorlauf). Liest
P6-PPM (8 Bit RGB), zaehlt Textpixel in einem Rechteck (HD-Koordinaten, 1280x960)
und vergleicht HD-mit-Objekt gegen HD-ohne-Objekt und die 8-Bit-Referenz.

Beispiel:
  python3 measure_issue36_text_cover.py \
    --hd-mit run_mit_8bit_ohne_obj/dumps/h00010.ppm \
    --hd-ohne run_mit_8bit_ohne_obj/dumps/h00010.ppm \
    --eightbit run_mit_8bit/dumps/r00010.ppm \
    --box 640,440,1600,560 --text-color 255,211,83 --tol 45
"""
import argparse, hashlib, struct, sys

def read_ppm(path):
    with open(path, 'rb') as f:
        data = f.read()
    fields = []
    i = 0
    while len(fields) < 4:
        while i < len(data) and data[i] in b' \t\r\n': i += 1
        if i < len(data) and data[i:i+1] == b'#':
            i = data.find(b'\n', i) + 1
            continue
        j = i
        while j < len(data) and data[j] not in b' \t\r\n': j += 1
        fields.append(data[i:j])
        i = j
    if fields[0] != b'P6':
        raise ValueError(f'{path}: kein P6-PPM')
    w, h, maxv = int(fields[1]), int(fields[2]), int(fields[3])
    off = i
    while off < len(data) and data[off] in b' \t\r\n': off += 1
    px = data[off:off + w*h*3]
    if len(px) < w*h*3:
        raise ValueError(f'{path}: abgeschnitten ({len(px)}/{w*h*3})')
    return w, h, px

def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()

def scale_box(box, sw, sh, w, h):
    x0, y0, x1, y1 = box
    return (x0*w//sw, y0*h//sh, x1*w//sw, y1*h//sh)

def is_text(px, i, color, tol):
    r, g, b = px[i], px[i+1], px[i+2]
    return abs(r-color[0]) <= tol and abs(g-color[1]) <= tol and abs(b-color[2]) <= tol

def count_text(path, box, color, tol, scale_from=None):
    w, h, px = read_ppm(path)
    if scale_from:
        box = scale_box(box, scale_from[0], scale_from[1], w, h)
        color = color
    x0, y0, x1, y1 = max(0,box[0]), max(0,box[1]), min(w,box[2]), min(h,box[3])
    n = 0; bbox = [w, h, -1, -1]
    for y in range(y0, y1):
        base = y*w*3
        for x in range(x0, x1):
            if is_text(px, base+x*3, color, tol):
                n += 1
                if x < bbox[0]: bbox[0] = x
                if y < bbox[1]: bbox[1] = y
                if x > bbox[2]: bbox[2] = x
                if y > bbox[3]: bbox[3] = y
    return w, h, n, tuple(bbox) if n else None

def covered_pixels(mit_path, ohne_path, box, tol=25):
    w1, h1, p1 = read_ppm(mit_path)
    w2, h2, p2 = read_ppm(ohne_path)
    if (w1,h1) != (w2,h2):
        raise ValueError('Groessen passen nicht: %s vs %s' % ((w1,h1),(w2,h2)))
    x0, y0, x1, y1 = max(0,box[0]), max(0,box[1]), min(w1,box[2]), min(h1,box[3])
    n = 0; bbox = [w1,h1,-1,-1]
    for y in range(y0, y1):
        base = y*w1*3
        for x in range(x0, x1):
            i = base + x*3
            d = abs(p1[i]-p2[i]) + abs(p1[i+1]-p2[i+1]) + abs(p1[i+2]-p2[i+2])
            if d > tol:
                n += 1
                if x < bbox[0]: bbox[0] = x
                if y < bbox[1]: bbox[1] = y
                if x > bbox[2]: bbox[2] = x
                if y > bbox[3]: bbox[3] = y
    return n, tuple(bbox) if n else None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--hd-mit', required=True)
    ap.add_argument('--hd-ohne', required=True)
    ap.add_argument('--eightbit', required=True, help='r-Dump (640x480) oder 8-Bit-Referenz')
    ap.add_argument('--box', default='640,440,1600,560', help='Textflaeche in 1280x960-Koordinaten')
    ap.add_argument('--eightbit-box', default=None, help='Textflaeche im r-Dump; ohne Angabe halbierte --box')
    ap.add_argument('--text-color', default='255,211,83')
    ap.add_argument('--tol', type=int, default=45)
    ap.add_argument('--diff-tol', type=int, default=25)
    a = ap.parse_args()
    box = tuple(int(v) for v in a.box.split(','))
    color = tuple(int(v) for v in a.text_color.split(','))
    if a.eightbit_box:
        ebox = tuple(int(v) for v in a.eightbit_box.split(','))
    else:
        ebox = (box[0]*640//1280, box[1]*480//960, box[2]*640//1280, box[3]*480//960)
    print('Box HD (1280x960):', box, 'Box 8bit (640x480):', ebox, 'Textfarbe:', color, 'Tol:', a.tol)
    for label, path in (('HD mit Objekt', a.hd_mit), ('HD ohne Objekt', a.hd_ohne)):
        w,h,n,bb = count_text(path, box, color, a.tol)
        print(f'{label}: {path} {w}x{h} sha256={sha256(path)} textpixel={n} bbox={bb}')
    w,h,n,bb = count_text(a.eightbit, ebox, color, a.tol)
    print(f'8-Bit: {a.eightbit} {w}x{h} sha256={sha256(a.eightbit)} textpixel={n} bbox={bb}')
    n, bb = covered_pixels(a.hd_mit, a.hd_ohne, box, a.diff_tol)
    print(f'HD mit/ohne Objekt: abweichende Pixel (>|dRGB| {a.diff_tol}) in Box={n} bbox={bb}')
    # Textpixel, die ohne Objekt vorhanden sind und mit Objekt nicht mehr Textfarbe tragen.
    w1,h1,p1 = read_ppm(a.hd_mit); w2,h2,p2 = read_ppm(a.hd_ohne)
    x0,y0,x1,y1 = box
    covered = 0; present = 0; cb = [w1,h1,-1,-1]
    for y in range(max(0,y0), min(h1,y1)):
        for x in range(max(0,x0), min(w1,x1)):
            i = (y*w1+x)*3
            ohne_text = is_text(p2, i, color, a.tol)
            mit_text = is_text(p1, i, color, a.tol)
            if ohne_text and not mit_text:
                covered += 1
                if x < cb[0]: cb[0] = x
                if y < cb[1]: cb[1] = y
                if x > cb[2]: cb[2] = x
                if y > cb[3]: cb[3] = y
            if ohne_text:
                present += 1
    print(f'Textpixel ohne Objekt={present}, mit Objekt nicht mehr Textfarbe (verdeckt)={covered} bbox={tuple(cb) if covered else None}')

if __name__ == '__main__':
    main()
