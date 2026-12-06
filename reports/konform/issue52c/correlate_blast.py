#!/usr/bin/env python3
import re, collections

LOG = ".agent-runs/melder_hd_state_20261206.log"
fid = 0
prevF = None
cur = {}
stats = collections.Counter()
examples = collections.defaultdict(list)
room = None
cnt = None
inv = None
for ln, line in enumerate(open(LOG, errors="replace"), 1):
    m = re.search(r"^F=(\d+)", line)
    if m:
        f = int(m.group(1))
        if f != prevF:
            fid += 1
            prevF = f
            cur = {}
    if "ROOM CHANGE: entering room" in line:
        mm = re.search(r"entering room (\d+)", line)
        if mm: room = int(mm.group(1)); cur["room"] = room
    if "INVTICK: count=" in line:
        mm = re.search(r"count=(\d+)", line)
        if mm: cnt = int(mm.group(1)); cur["cnt"] = cnt
    if line.startswith("FRAMESTATE"):
        mm = re.search(r"\binv=(\d+)", line)
        if mm: inv = int(mm.group(1)); cur["inv"] = inv
    if "INV-BLAST obj=114 " in line:
        cur["blast114"] = True
    if "step2.6c inv-board" in line:
        cur["board"] = True
        b = cur.get("blast114", False)
        key = (b, cur.get("cnt"), cur.get("inv"), cur.get("room"))
        stats[key] += 1
        if len(examples[key]) < 2:
            examples[key].append((ln, line.rstrip()))

print("board frames grouped by (blast114, INVTICK count, inv, room):")
for k, n in sorted(stats.items(), key=lambda x: (-x[1], str(x[0]))):
    print(f"{n:6d}  blast114={k[0]} count={k[1]} inv={k[2]} room={k[3]}")
    for lnn, s in examples[k]:
        print(f"         L{lnn}: {s[:140]}")
