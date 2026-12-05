#!/usr/bin/env python3
# Issue 51g: 8-Bit-Gegenprobe zur HD-Cel-Folge in Raum 13.
# Misst dieselbe Flaeche in den r*-Dumps (640x480) wie BEFUND_51f in den h*-Dumps
# (1280x960) und vergleicht die Frame-Differenzen an den Sprung-Kanten.
# Keine Engine, nur vorhandene PPMs + Log.
import os, re, csv, json, statistics
import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
F51F = os.path.normpath(os.path.join(BASE, "..", "issue51f"))
DUMPS = os.path.join(F51F, "dumps")
FRAMES = os.path.join(F51F, "frames.csv")

# Halbe Koordinaten der HD-Flaeche (608,455)-(736,591): 304,227.5 -> 368,295.5
# halboffen [304,368) x [227,296) -> 64 x 69 px (wie HD 128x136 halbiert).
RX0, RY0, RX1, RY1 = 304, 227, 368, 296


def luma_bt601(rgb):
    return 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]


def measure(img, x0, y0, x1, y1):
    cx0 = max(0, x0); cy0 = max(0, y0)
    cx1 = min(img.shape[1], x1); cy1 = min(img.shape[0], y1)
    if cx1 <= cx0 or cy1 <= cy0:
        return float("nan")
    crop = img[cy0:cy1, cx0:cx1, :].astype(np.float64)
    L = luma_bt601(crop)
    return float(L.mean())


# HD-Kanten (Ausgangspunkt): frames.csv, F = dump+1, luma_fix aus h{dump}
rows = list(csv.DictReader(open(FRAMES)))
hd_vals = [(int(r["F"]), float(r["luma_fix"])) for r in rows]
hd_diffs = [(hd_vals[i][0], abs(hd_vals[i][1] - hd_vals[i - 1][1]))
            for i in range(1, len(hd_vals))]
hd_d = [x[1] for x in hd_diffs]
hd_med = statistics.median(hd_d)
hd_mad = statistics.median([abs(x - hd_med) for x in hd_d])
hd_thr = hd_med + 3 * hd_mad
hd_jumps = [F for F, v in hd_diffs if v > hd_thr]

# 8-Bit: r{dump}.ppm, d = 0..199. Kante zu F=dump+1 liegt zwischen r{dump-1},r{dump}
r_idx = sorted(int(f[1:6]) for f in os.listdir(DUMPS) if re.match(r"^r\d{5}\.ppm$", f))
r_luma = {}
r_sizes = {}
for d in r_idx:
    p = os.path.join(DUMPS, "r%05d.ppm" % d)
    im = Image.open(p).convert("RGB")
    r_sizes[im.size] = r_sizes.get(im.size, 0) + 1
    img = np.asarray(im)
    r_luma[d] = measure(img, RX0, RY0, RX1, RY1)

r_diffs = [(d + 1, abs(r_luma[d] - r_luma[d - 1])) for d in r_idx if d >= 1]
r_d = [x[1] for x in r_diffs]
r_med = statistics.median(r_d)
r_mad = statistics.median([abs(x - r_med) for x in r_d])
r_thr = r_med + 3 * r_mad

r_by_F = dict(r_diffs)
hd_by_F = dict(hd_diffs)

out = {
    "r_sizes": {"%dx%d" % k: v for k, v in r_sizes.items()},
    "r_count": len(r_idx),
    "hd_window": [608, 455, 736, 591],
    "r_window": [RX0, RY0, RX1, RY1],
    "hd_diff_median": round(hd_med, 6),
    "hd_diff_mad": round(hd_mad, 6),
    "hd_diff_thr": round(hd_thr, 6),
    "r_diff_median": round(r_med, 6),
    "r_diff_mad": round(r_mad, 6),
    "r_diff_thr": round(r_thr, 6),
    "hd_jump_F": hd_jumps,
    "r_jump_F": [F for F, v in r_diffs if v > r_thr],
    "per_jump": [],
}
print("8-Bit Dump-Groessen:", out["r_sizes"], "n=", len(r_idx))
print("8-Bit Kante median=%.6f mad=%.6f thr=%.6f (n=%d)"
      % (r_med, r_mad, r_thr, len(r_d)))
print("HD     Kante median=%.6f mad=%.6f thr=%.6f (n=%d)"
      % (hd_med, hd_mad, hd_thr, len(hd_d)))
print()
print("F  hd_diff  r_diff   r/hd  r>thr")
for F in hd_jumps:
    h = hd_by_F[F]
    r = r_by_F[F]
    ratio = r / h if h else float("nan")
    out["per_jump"].append({"F": F, "hd_diff": round(h, 6),
                            "r_diff": round(r, 6),
                            "r_over_hd": round(ratio, 4),
                            "r_over_r_thr": round(r / r_thr, 3),
                            "r_is_jump": r > r_thr})
    print("%3d %8.4f %8.4f %6.3f %s" % (F, h, r, ratio, "JA" if r > r_thr else "nein"))

# Verteilung aller 8-Bit-Kanten + Rang der Sprung-Frames
print()
print("8-Bit Kanten an HD-Spruengen: min=%.4f max=%.4f median=%.4f"
      % (min(r_by_F[F] for F in hd_jumps), max(r_by_F[F] for F in hd_jumps),
         statistics.median([r_by_F[F] for F in hd_jumps])))
print("8-Bit Gesamtverteilung: min=%.4f max=%.4f p99=%.4f"
      % (min(r_d), max(r_d), sorted(r_d)[int(0.99 * len(r_d))]))
# Anteil aller 8-Bit-Kanten kleiner als die kleinste Sprung-Kante
smallest_jump_r = min(r_by_F[F] for F in hd_jumps)
out["r_edges_below_smallest_jump"] = sum(1 for v in r_d if v < smallest_jump_r)
out["r_edges_total"] = len(r_d)
print("8-Bit Kanten < kleinste Sprung-Kante (%.4f): %d von %d"
      % (smallest_jump_r, out["r_edges_below_smallest_jump"], len(r_d)))

json.dump(out, open(os.path.join(BASE, "eightbit.json"), "w"), indent=2)

# CSV der 8-Bit-Luma/Kanten
with open(os.path.join(BASE, "eightbit.csv"), "w") as f:
    f.write("dump,F,r_luma,r_diff\n")
    for d in r_idx:
        diff = r_by_F.get(d + 1, "")
        f.write("%d,%d,%.4f,%s\n" % (d, d + 1, r_luma[d],
                                     ("%.4f" % diff) if diff != "" else ""))
