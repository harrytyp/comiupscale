#!/usr/bin/env python3
"""Klassifiziert step2.6c inv-board-Zeilen im neuen 52d-Melder-Log (zweiphasig)."""
import re, collections

LOG = ".agent-runs/new52/hd_state.log"
fF = re.compile(r"^F=(\d+)\b")
frames = collections.defaultdict(lambda: {
    "blast114": False, "nblast": 0, "count": None, "objs": "",
    "inv": None, "userPut": None, "leftBtn": None, "rclick": False, "room": None,
})
board = []
session = 0; prevF = -1; F = None; room = None

for ln, line in enumerate(open(LOG, errors="replace"), 1):
    m = fF.match(line)
    if m:
        f = int(m.group(1))
        if f < prevF: session += 1
        prevF = f; F = f
    if F is None: continue
    cur = frames[(session, F)]
    if "ROOM CHANGE: entering room" in line:
        mm = re.search(r"entering room (\d+)", line)
        if mm: room = int(mm.group(1))
    cur["room"] = room
    if "INVTICK: count=" in line:
        mm = re.search(r"count=(\d+)", line)
        if mm: cur["count"] = int(mm.group(1))
        mm = re.search(r"objs=(.*)", line)
        if mm: cur["objs"] = mm.group(1).strip()
    if line.startswith("FRAMESTATE"):
        mm = re.search(r"userPut=(\d+)", line)
        if mm: cur["userPut"] = int(mm.group(1))
        mm = re.search(r"\binv=(\d+)", line)
        if mm: cur["inv"] = int(mm.group(1))
    if "JEV INPUT:" in line:
        mm = re.search(r"userPut=(\d+)", line)
        if mm: cur["userPut"] = int(mm.group(1))
        mm = re.search(r"leftBtn=(\d+)", line)
        if mm: cur["leftBtn"] = int(mm.group(1))
    if "MOUSE RCLICK" in line: cur["rclick"] = True
    if "INV-BLAST obj=" in line:
        mm = re.search(r"INV-BLAST obj=(\d+)", line)
        if mm:
            o = int(mm.group(1)); cur["nblast"] += 1
            if o == 114: cur["blast114"] = True
    if "step2.6c inv-board" in line:
        board.append({"ln": ln, "key": (session, F), "F": F})

stats = collections.Counter()
for b in board:
    fr = frames[b["key"]]
    b.update({"blast114": fr["blast114"], "nblast": fr["nblast"],
              "count": fr["count"], "inv": fr["inv"], "userPut": fr["userPut"],
              "rclick": fr["rclick"], "room": fr["room"]})
    stats[(b["blast114"], b["count"], b["inv"], b["room"])] += 1

print("total board lines:", len(board))
print("\n=== board grouped (blast114, count, inv, room) -> n ===")
for k, n in sorted(stats.items(), key=lambda x: (-x[1], str(x[0]))):
    print(f"{n:6d}  blast114={k[0]!s:5s} count={k[1]!s:4s} inv={k[2]!s:4s} room={k[3]}")

print("\n=== Raum-14 board MIT blast114 ===")
for b in board:
    if b["room"] == 14 and b["blast114"]:
        print(f"L{b['ln']} sess={b['key'][0]} F={b['F']} blastN={b['nblast']} "
              f"count={b['count']} inv={b['inv']} userPut={b['userPut']} rclick={b['rclick']}")
print("\n=== Raum-14 board OHNE blast (sess,count,inv) -> n ===")
c = collections.Counter()
for b in board:
    if b["room"] == 14 and not b["blast114"]:
        c[(b["key"][0], b["count"], b["inv"])] += 1
for k, n in sorted(c.items(), key=lambda x: (-x[1], str(x[0]))):
    print(f"{n:5d}  sess={k[0]} count={k[1]} inv={k[2]}")
print("\nRaum-14 mit blast:", sum(1 for b in board if b['room']==14 and b['blast114']))
print("Raum-14 ohne blast:", sum(1 for b in board if b['room']==14 and not b['blast114']))
print("alle board mit blast:", sum(1 for b in board if b['blast114']))
