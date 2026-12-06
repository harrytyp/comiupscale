#!/usr/bin/env python3
import re, collections, sys

LOG = ".agent-runs/melder_hd_state_20261206.log"
cnt = None
objs = ""
inv = None
userPut = None
room = None
session = 0
lastF = None
agg = collections.Counter()
samples = collections.defaultdict(list)
board_total = 0
empty_board = 0
for ln, line in enumerate(open(LOG, errors="replace"), 1):
    if "INVTICK: count=" in line:
        m = re.search(r"count=(\d+)", line)
        if m: cnt = int(m.group(1))
        m = re.search(r"objs=(.*)", line)
        objs = m.group(1).strip() if m else ""
        m = re.search(r"F=(\d+)", line)
        if m:
            f = int(m.group(1))
            if lastF is not None and f < lastF:
                session += 1
            lastF = f
    elif line.startswith("FRAMESTATE"):
        m = re.search(r"userPut=(\d+)", line)
        if m: userPut = int(m.group(1))
        m = re.search(r"\binv=(\d+)", line)
        if m: inv = int(m.group(1))
    elif "ROOM CHANGE: entering room" in line:
        m = re.search(r"entering room (\d+)", line)
        if m: room = int(m.group(1))
    elif "step2.6c inv-board" in line:
        board_total += 1
        key = (cnt, inv, userPut, room, session)
        agg[key] += 1
        if len(samples[key]) < 3:
            samples[key].append((ln, line.rstrip()))
        if cnt == 0:
            empty_board += 1

print("=== inv-board aggregate (count, inv, userPut, room, session) -> n ===")
for k, n in sorted(agg.items(), key=lambda x: (-x[1], x[0])):
    print(f"{n:6d}  count={k[0]} inv={k[1]} userPut={k[2]} room={k[3]} session={k[4]}")
    for lnn, s in samples[k]:
        print(f"         L{lnn}: {s}")
print()
print(f"total inv-board lines: {board_total}; during INVTICK count==0: {empty_board}")
