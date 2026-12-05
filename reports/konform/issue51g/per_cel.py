#!/usr/bin/env python3
# Issue 51g: mittleres HD- vs 8-Bit-Luma je Cel (Flaeche wie BEFUND_51f/g).
# Zeigt, welche Cels im HD-Bild heller sind als das 8-Bit-Original.
import os, re, csv, json
from collections import defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))
F51F = os.path.normpath(os.path.join(BASE, "..", "issue51f"))
LOG = os.path.join(F51F, "run", "hd_state.log")

# HD-Luma (frames.csv) und 8-Bit-Luma (eightbit.csv), beide je frames.csv-F
hd = {int(x["F"]): float(x["luma_fix"]) for x in csv.DictReader(open(os.path.join(F51F, "frames.csv")))}
r = {int(x["F"]): float(x["r_luma"]) for x in csv.DictReader(open(os.path.join(BASE, "eightbit.csv")))}

# Spiel-Cel zu Log-F. frames.csv-Zeile F zeigt Inhalt von Log-F=F-1.
rx = re.compile(r"^F=(\d+) DRAW kostuem actor=17 .*?cel=(\d+)")
cel = {}
for line in open(LOG, errors="replace"):
    m = rx.search(line)
    if m:
        cel[int(m.group(1))] = int(m.group(2))

agg = defaultdict(lambda: [0, 0.0, 0.0])
for F in sorted(set(hd) & set(r)):
    c = cel[F - 1]
    agg[c][0] += 1
    agg[c][1] += hd[F]
    agg[c][2] += r[F]

out = {}
for c in sorted(agg):
    n, hs, rs = agg[c]
    out[c] = {"n": n, "hd_luma": round(hs / n, 3), "r_luma": round(rs / n, 3),
              "hd_minus_r": round(hs / n - rs / n, 3)}

json.dump(out, open(os.path.join(BASE, "per_cel.json"), "w"), indent=2)
print("cel  n   hd_luma  r_luma   hd-r")
for c, v in out.items():
    print("%3d %3d  %7.2f %7.2f  %+6.2f" % (c, v["n"], v["hd_luma"], v["r_luma"], v["hd_minus_r"]))
diffs = [v["hd_minus_r"] for c, v in out.items() if c != 19]
print("ohne cel19: hd-r min=%.2f max=%.2f" % (min(diffs), max(diffs)))
print("cel19: hd-r=%.2f" % out[19]["hd_minus_r"])
