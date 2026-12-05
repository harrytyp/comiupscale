#!/usr/bin/env python3
# Issue 51f: Sprungzuordnung der luma_fix-Reihe (cel vs. pos/blit) und
# Asset-Gegenprobe aller 84 Kostuem-Frames. Nur Lesen, keine Engine.
import csv, os, re, glob, json, statistics
import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
LANE = os.path.abspath(os.path.join(BASE, "..", "..", ".."))
CSV = os.path.join(BASE, "frames.csv")
FRAMES = sorted(glob.glob(os.path.join(LANE, "hd", "costumes", "LFLF_0013_AKOS_0063_aframe_*.png")),
                key=lambda p: int(re.search(r"_aframe_(\d+)\.png$", p).group(1)))

rows = list(csv.DictReader(open(CSV, newline="")))
for r in rows:
    for k in ("F", "cel", "pos_x", "pos_y", "blit_w", "blit_h"):
        r[k] = int(r[k])
    for k in ("luma_fix", "luma_mit", "weiss_fix", "weiss_mit"):
        r[k] = float(r[k]) if r[k] not in ("", "nan") else float("nan")

def series(key):
    return [(r["F"], r[key]) for r in rows if r[key] == r[key]]

def robust(diffs):
    med = statistics.median(diffs)
    mad = statistics.median([abs(x - med) for x in diffs])
    return med, mad, med + 3.0 * mad

# Beleg der Inhaltszuordnung: Dump d zeigt Log-F=d (frames.txt nennt F=d+1).
LOG = os.path.join(BASE, "run", "hd_state.log")
pres = {}
for line in open(LOG, errors="replace"):
    m = re.search(r"F=(\d+) DRAW kostuem actor=17 .*blit=(\d+)x(\d+)", line)
    if m:
        pres[int(m.group(1))] = 1 if int(m.group(2)) > 1000 else 0
Lfix = [r["luma_fix"] for r in rows]

def corr(a, b):
    n = len(a); ma = sum(a) / n; mb = sum(b) / n
    return sum((a[i] - ma) * (b[i] - mb) for i in range(n)) / (
        (sum((x - ma) ** 2 for x in a) * sum((x - mb) ** 2 for x in b)) ** 0.5)

content_corr = {}
for k in (-1, 0, 1, 2):
    ds = [d for d in range(len(rows)) if (d + k) in pres]
    content_corr["lag_%+d" % k] = round(corr([Lfix[d] for d in ds], [pres[d + k] for d in ds]), 4)

# luma_fix Sprunganalyse
xs = series("luma_fix")
diffs = [abs(xs[i][1] - xs[i - 1][1]) for i in range(1, len(xs))]
med, mad, thr = robust(diffs)
jumps = []
for i in range(1, len(rows)):
    d = abs(rows[i]["luma_fix"] - rows[i - 1]["luma_fix"])
    if d > thr:
        a, b = rows[i - 1], rows[i]
        cel_ch = a["cel"] != b["cel"]
        pos_ch = (a["pos_x"], a["pos_y"]) != (b["pos_x"], b["pos_y"])
        blit_ch = (a["blit_w"], a["blit_h"]) != (b["blit_w"], b["blit_h"])
        jumps.append({
            "F_von": a["F"], "F_nach": b["F"], "luma_von": a["luma_fix"], "luma_nach": b["luma_fix"],
            "diff": d, "cel_von": a["cel"], "cel_nach": b["cel"],
            "cel_ch": cel_ch, "pos_ch": pos_ch, "blit_ch": blit_ch,
        })
n_j = len(jumps)
n_cel = sum(j["cel_ch"] for j in jumps)
n_posblit = sum(j["pos_ch"] or j["blit_ch"] for j in jumps)
n_both = sum(j["cel_ch"] and (j["pos_ch"] or j["blit_ch"]) for j in jumps)
n_only_cel = sum(j["cel_ch"] and not (j["pos_ch"] or j["blit_ch"]) for j in jumps)
n_only_pos = sum((not j["cel_ch"]) and (j["pos_ch"] or j["blit_ch"]) for j in jumps)
n_neither = sum((not j["cel_ch"]) and not (j["pos_ch"] or j["blit_ch"]) for j in jumps)
cels_at_jumps = sorted(set([j["cel_von"] for j in jumps] + [j["cel_nach"] for j in jumps]))

# luma_mit zum Vergleich
xm = series("luma_mit")
dm = [abs(xm[i][1] - xm[i - 1][1]) for i in range(1, len(xm))]
med_m, mad_m, thr_m = robust(dm)
n_j_mit = sum(1 for x in dm if x > thr_m)

def stat(v):
    return {"n": len(v), "mean": float(np.mean(v)), "std": float(np.std(v)),
            "min": float(np.min(v)), "max": float(np.max(v))}

luma_fix_stat = stat([r["luma_fix"] for r in rows])
luma_mit_stat = stat([r["luma_mit"] for r in rows if r["luma_mit"] == r["luma_mit"]])
weiss_fix_stat = stat([r["weiss_fix"] for r in rows])
step_fix = float(np.mean(np.abs(np.diff([r["luma_fix"] for r in rows]))))

# Asset-Gegenprobe
asset = []
for p in FRAMES:
    idx = int(re.search(r"_aframe_(\d+)\.png$", p).group(1))
    im = Image.open(p).convert("RGBA")
    a = np.asarray(im.getchannel("A"), dtype=np.int16)
    rgb = np.asarray(im.convert("RGB"), dtype=np.int16)
    n = a.size
    t0 = rgb[a == 0]
    tlt = rgb[a < 255]
    op = rgb[a == 255]
    asset.append({
        "frame": idx, "file": os.path.basename(p), "w": im.size[0], "h": im.size[1],
        "pixels": int(n),
        "alpha0_frac_pct": float((a == 0).mean() * 100.0),
        "alpha255_frac_pct": float((a == 255).mean() * 100.0),
        "alpha_mid_frac_pct": float(((a > 0) & (a < 255)).mean() * 100.0),
        "transparent_white_pct": float((t0.min(axis=1) > 200).mean() * 100.0) if len(t0) else 0.0,
        "lowalpha_white_pct": float((tlt.min(axis=1) > 200).mean() * 100.0) if len(tlt) else 0.0,
        "opaque_mean_R": float(op[:, 0].mean()) if len(op) else float("nan"),
        "opaque_mean_G": float(op[:, 1].mean()) if len(op) else float("nan"),
        "opaque_mean_B": float(op[:, 2].mean()) if len(op) else float("nan"),
        "opaque_n": int(len(op)),
    })

def agg(key):
    v = [x[key] for x in asset if x[key] == x[key]]
    return stat(v)

asset_stat = {k: agg(k) for k in ("w", "h", "alpha0_frac_pct", "alpha255_frac_pct",
                                  "alpha_mid_frac_pct", "transparent_white_pct",
                                  "lowalpha_white_pct", "opaque_mean_R", "opaque_mean_G", "opaque_mean_B")}
# Outlier: Frames nach Groesse und alpha0
small = [(x["frame"], x["w"], x["h"]) for x in asset if x["w"] < 100]
big = [(x["frame"], x["w"], x["h"]) for x in asset if x["w"] >= 2000]
f19 = next(x for x in asset if x["frame"] == 19)

out = {
    "n_rows": len(rows),
    "content_alignment_corr_luma_vs_fog_presence": content_corr,
    "luma_fix": luma_fix_stat,
    "luma_mit": luma_mit_stat,
    "weiss_fix_pct": weiss_fix_stat,
    "mean_abs_step_luma_fix": step_fix,
    "jump_threshold_median_plus_3mad": {"median": med, "mad": mad, "threshold": thr, "n_diffs": len(diffs)},
    "jumps": {"n": n_j, "with_cel_change": n_cel, "with_pos_or_blit_change": n_posblit,
              "with_both": n_both, "only_cel": n_only_cel, "only_pos_or_blit": n_only_pos,
              "neither": n_neither, "cels_at_jumps": cels_at_jumps,
              "list": jumps},
    "luma_mit_jumps": {"median": med_m, "mad": mad_m, "threshold": thr_m, "n": n_j_mit},
    "asset": {"n": len(asset), "stats": asset_stat,
              "small_frames_lt100px": small, "big_frames_ge2000px": big,
              "frame19": f19},
    "asset_rows": asset,
}
with open(os.path.join(BASE, "analysis.json"), "w") as f:
    json.dump(out, f, indent=1)

print("LUMA_FIX mean=%.2f std=%.2f min=%.2f max=%.2f" % (luma_fix_stat["mean"], luma_fix_stat["std"], luma_fix_stat["min"], luma_fix_stat["max"]))
print("LUMA_MIT mean=%.2f std=%.2f n=%d" % (luma_mit_stat["mean"], luma_mit_stat["std"], luma_mit_stat["n"]))
print("MEAN|STEP| luma_fix=%.3f" % step_fix)
print("THR median=%.4f mad=%.4f thr=%.4f" % (med, mad, thr))
print("JUMPS n=%d cel=%d pos/blit=%d both=%d only_cel=%d only_pos=%d neither=%d" % (n_j, n_cel, n_posblit, n_both, n_only_cel, n_only_pos, n_neither))
print("CELS_AT_JUMPS", cels_at_jumps)
print("LUMA_MIT jumps n=%d thr=%.3f" % (n_j_mit, thr_m))
print("ASSET")
for k, v in asset_stat.items():
    print("  %-22s mean=%.3f std=%.3f min=%.3f max=%.3f" % (k, v["mean"], v["std"], v["min"], v["max"]))
print("SMALL<100px", len(small), small)
print("BIG>=2000px", len(big))
print("FRAME19", f19)
