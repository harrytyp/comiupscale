#!/usr/bin/env python3
# Issue 51f: ordnet die vorhandenen Raum-13-HD-Dumps den Spiel-Frames zu und
# misst Luma/Weiss in fester und mitwandernder Flaeche. Keine Engine, nur PPM+Log.
import re, os, sys, json, statistics
import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
DUMPS = os.path.join(BASE, "dumps")
LOG = os.path.join(BASE, "run", "hd_state.log")
OUTCSV = os.path.join(BASE, "frames.csv")

# Feste Messflaeche, halboffen [x0,x1) x [y0,y1) -> 128 x 136 Pixel.
RX0, RY0, RX1, RY1 = 608, 455, 736, 591

def luma_bt601(rgb):
    # rgb: float array (...,3) in 0..255
    return 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]

# --- Schritt 1: Dump-Index -> F aus frames.txt ---
dumpF = {}
frame_lines = []
with open(os.path.join(DUMPS, "frames.txt")) as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        m = re.match(r"^(\d+) frame=(\d+) arm=(\d+) t=(\d+)$", line)
        if not m:
            sys.exit("frames.txt unparsebar: " + line)
        d, F = int(m.group(1)), int(m.group(2))
        dumpF[d] = F
        frame_lines.append((d, F, int(m.group(3)), int(m.group(4))))

dump_files = sorted(f for f in os.listdir(DUMPS) if re.match(r"^h\d{5}\.ppm$", f))
dump_idx = sorted(int(f[1:6]) for f in dump_files)
mapping_ok = (len(dumpF) == 200 and len(dump_idx) == 200
              and set(dump_idx) == set(dumpF.keys())
              and all(dumpF[d] == d + 1 for d in dump_idx))

# --- Schritt 1b: Dimensionen pruefen ---
sizes = {}
bad = []
for f in dump_files:
    p = os.path.join(DUMPS, f)
    try:
        im = Image.open(p); im.verify()
        im = Image.open(p)
        sizes[im.size] = sizes.get(im.size, 0) + 1
    except Exception as e:
        bad.append((f, str(e)))

# --- Schritt 2: DRAW-Zeilen actor=17 aus Log ---
draw = {}   # F -> (cel, px, py, bw, bh)
hit = {}    # F -> (cel, px, py, bw, bh)
draw_re = re.compile(r"F=(\d+) DRAW kostuem actor=17 .*?cel=(\d+) .*?hd=\((-?\d+),(-?\d+)\).*?blit=(\d+)x(\d+)")
hit_re = re.compile(r"F=(\d+) costume HIT: actor=17 .*?cel=(\d+) pos=\((-?\d+),(-?\d+)\).*?blit=(\d+)x(\d+)")
for line in open(LOG, errors="replace"):
    m = draw_re.search(line)
    if m:
        draw[int(m.group(1))] = tuple(int(m.group(i)) for i in range(2, 7))
        continue
    m = hit_re.search(line)
    if m:
        hit[int(m.group(1))] = tuple(int(m.group(i)) for i in range(2, 7))

# --- Schaerfe / Referenz (Inhaltsframe 0) ---
ref = draw.get(0)
if ref is None:
    sys.exit("kein DRAW fuer F=0")
refx, refy = ref[1], ref[2]

def measure(img, x0, y0, x1, y1):
    # clip
    cx0 = max(0, x0); cy0 = max(0, y0)
    cx1 = min(img.shape[1], x1); cy1 = min(img.shape[0], y1)
    if cx1 <= cx0 or cy1 <= cy0:
        return float("nan"), float("nan"), (cx0, cy0, cx1, cy1)
    crop = img[cy0:cy1, cx0:cx1, :].astype(np.float64)
    L = luma_bt601(crop)
    white = (crop.min(axis=2) > 200)
    # Weissanteil in Prozent (wie BEFUND_51b)
    return float(L.mean()), float(white.mean() * 100.0), (cx0, cy0, cx1, cy1)

rows = []
clipped = []
mismatch = []
for d in dump_idx:
    F = dumpF[d]          # frames.txt-Spalte: 1-basierte Dump-Nummer (d+1)
    Fc = d                # Inhaltsframe: Dump d zeigt Log-F=d (siehe BEFUND)
    p = os.path.join(DUMPS, "h%05d.ppm" % d)
    img = np.asarray(Image.open(p).convert("RGB"))
    if Fc not in draw:
        mismatch.append((d, Fc, "kein DRAW"))
        cel = px = py = bw = bh = None
        lf = wf = lm = wm = float("nan")
    else:
        cel, px, py, bw, bh = draw[Fc]
        lf, wf, _ = measure(img, RX0, RY0, RX1, RY1)
        # pos/blit im Log sind 2560x1920-Koordinaten, die Dumps 1280x960.
        # Delta daher halbieren, damit die Flaeche in Dump-Pixeln mitwandert.
        dx, dy = int(round((px - refx) / 2.0)), int(round((py - refy) / 2.0))
        lm, wm, box = measure(img, RX0 + dx, RY0 + dy, RX1 + dx, RY1 + dy)
        if box != (RX0 + dx, RY0 + dy, RX1 + dx, RY1 + dy):
            clipped.append((d, F, dx, dy, box))
    rows.append((d, F, cel, px, py, bw, bh, lf, lm, wf, wm))

# --- Schritt 4: CSV ---
header = "dump,F,cel,pos_x,pos_y,blit_w,blit_h,luma_fix,luma_mit,weiss_fix,weiss_mit"
with open(OUTCSV, "w") as f:
    f.write(header + "\n")
    for (d, F, cel, px, py, bw, bh, lf, lm, wf, wm) in rows:
        def fmt(v):
            if v is None:
                return ""
            if isinstance(v, float):
                return ("%.4f" % v) if v == v else "nan"
            return str(v)
        f.write("%d,%d,%s,%s,%s,%s,%s,%s,%s,%s,%s\n" % (
            d, F, fmt(cel), fmt(px), fmt(py), fmt(bw), fmt(bh),
            fmt(lf), fmt(lm), fmt(wf), fmt(wm)))

# --- Zusammenfassung (stdout + json) ---
summary = {
    "dump_count": len(dump_idx),
    "frames_txt_lines": len(dumpF),
    "mapping_ok_1to1_F_equals_dump_plus_1": mapping_ok,
    "sizes": {"%dx%d" % k: v for k, v in sizes.items()},
    "unreadable": bad,
    "draw_lines": len(draw),
    "hit_lines": len(hit),
    "draw_F_min": min(draw) if draw else None,
    "draw_F_max": max(draw) if draw else None,
    "duplicate_draw_F": len(draw) != len([1 for l in open(LOG) if "DRAW kostuem actor=17" in l]),
    "missing_draw_for_dumps": mismatch,
    "ref_content_F0": ref,
    "clipped_moving_regions": len(clipped),
    "clipped_first": clipped[:5],
    "csv_data_rows": len(rows),
}
# Abweichungen DRAW vs HIT
abw = []
for F in sorted(set(draw) & set(hit)):
    if draw[F][:3] != hit[F][:3]:
        abw.append((F, draw[F][:3], hit[F][:3]))
summary["draw_hit_pairs"] = len(set(draw) & set(hit))
summary["draw_hit_cel_or_pos_diff"] = abw

with open(os.path.join(BASE, "measure_summary.json"), "w") as f:
    json.dump(summary, f, indent=2, default=str)

print(json.dumps(summary, indent=2, default=str))

# Kennzahlen Frame-Differenz luma_fix (F=1..200)
vals = [(r[1], r[7]) for r in rows if r[7] == r[7]]
diffs = [abs(vals[i][1] - vals[i-1][1]) for i in range(1, len(vals))]
if diffs:
    med = statistics.median(diffs)
    mad = statistics.median([abs(x - med) for x in diffs])
    print("LUMA_FIX_DIFF median=%.6f mad=%.6f n=%d" % (med, mad, len(diffs)))
