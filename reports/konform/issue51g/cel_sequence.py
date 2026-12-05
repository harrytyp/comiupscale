#!/usr/bin/env python3
# Issue 51g: cel-Folge aller 400 DRAW-Zeilen actor=17 aus run/hd_state.log.
import os, re, json
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.normpath(os.path.join(BASE, "..", "issue51f", "run", "hd_state.log"))
OUT = os.path.join(BASE, "cel_sequence.json")

rx = re.compile(r"^F=(\d+) DRAW kostuem actor=17 .*?cel=(\d+)")
draw = []
for line in open(LOG, errors="replace"):
    m = rx.search(line)
    if m:
        draw.append((int(m.group(1)), int(m.group(2))))

Fs = [f for f, c in draw]
assert Fs == list(range(400)), "DRAW-Folge nicht lueckenlos 0..399"

runs = []
for f, c in draw:
    if runs and runs[-1]["cel"] == c:
        runs[-1]["n"] += 1
    else:
        runs.append({"cel": c, "n": 1})

# 48er-Periode pruefen (F und F+48 identisch fuer alle moeglichen F)
period48 = all(draw[F][1] == draw[F + 48][1] for F in range(400 - 48))
breaks = [F for F in range(400 - 48) if draw[F][1] != draw[F + 48][1]]

cnt = Counter(c for f, c in draw)
cycle = [c for f, c in draw[:48]]

out = {
    "draw_lines": len(draw),
    "F_min": Fs[0], "F_max": Fs[-1], "contiguous": Fs == list(range(400)),
    "period48_ok": period48,
    "period48_breaks": breaks,
    "distinct_cels": len(cnt),
    "per_cel_counts": dict(sorted(cnt.items())),
    "num_runs": len(runs),
    "cycle_0_47": cycle,
    "cycle_run_lengths": [],
}
# Run-Laengen nur des ersten Zyklus (F=0..47)
for c in cycle:
    if out["cycle_run_lengths"] and out["cycle_run_lengths"][-1]["cel"] == c:
        out["cycle_run_lengths"][-1]["n"] += 1
    else:
        out["cycle_run_lengths"].append({"cel": c, "n": 1})

json.dump(out, open(OUT, "w"), indent=2)

print("DRAW-Zeilen:", len(draw), "F=0..399 lueckenlos:", out["contiguous"])
print("48er-Periode ueber alle F:", period48, "Brueche:", len(breaks))
print("distinct cels:", out["distinct_cels"])
print("Anzahl je Cel:", ", ".join("%d:%d" % (c, n) for c, n in sorted(cnt.items())))
print("Erster 48er-Zyklus als Run-Laengen:")
print(", ".join("%dx%d" % (r["cel"], r["n"]) for r in out["cycle_run_lengths"]))
print("Gesamt-Runs:", len(runs))
