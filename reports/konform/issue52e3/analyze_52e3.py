#!/usr/bin/env python3
"""Issue #52e3: Brett-Zeilen pro Frame gegen INV-BLAST obj=114 korrelieren.

Abschnitte werden ueber die FIFO-Marker `JEV VAR: 336/337/338` bestimmt:
  336 = Ende Ladeabschnitt (vor dem ersten `key i`),
  337 = Ende Oeffnungsabschnitt (nach `key i`),
  338 = Ende Schliessabschnitt (nach dem zweiten `key i`).
Ein Frame gehoert zu [marker_start, marker_next). Ladeabschnitt ist
[ROOM CHANGE entering room 14, Marker 336). Brett-Zeile = Zeile mit
`INVBOARD overlay deferred=1`. Blast = `INV-BLAST obj=114 ` im selben Frame.

Aufruf: analyze_52e3.py [hd_state.log]
"""
import re
import sys
import collections

LOG = sys.argv[1] if len(sys.argv) > 1 else "run/hd_state.log"

frame_re = re.compile(r"^F=(\d+) ")
board_re = re.compile(r"INVBOARD overlay deferred=1 .*room=(\d+) frame=(\d+)")
blast_re = re.compile(r"INV-BLAST obj=114 ")
room_re = re.compile(r"ROOM CHANGE: entering room (\d+)")
marker_re = re.compile(r"JEV VAR: (33[678]) = ")
tick_re = re.compile(r"INVTICK: count=(\d+)")
fs_inv_re = re.compile(r"^FRAMESTATE .*\binv=(\d+)")

# frame -> flags, je (session, frame)
session = 0
last_frame = None
cur_frame = None
board = collections.Counter()        # (session,frame) -> n
blast = set()                        # (session,frame)
rooms = {}                           # (session,frame) -> room
room14_entry = {}                    # session -> frame
markers = {}                         # (session, var) -> frame
tick_frames = set()
tick_count0 = 0
fs_inv_frames = set()
fs_inv1 = 0

for line in open(LOG, errors="replace"):
    m = frame_re.match(line)
    if m:
        f = int(m.group(1))
        if last_frame is not None and f < last_frame:
            session += 1
        last_frame = f
        cur_frame = f
    else:
        f = cur_frame
        if f is None:
            continue
    key = (session, f)

    m = board_re.search(line)
    if m:
        board[key] += 1
        rooms[key] = int(m.group(1))
        continue
    if blast_re.search(line):
        blast.add(key)
    m = room_re.search(line)
    if m:
        room14_entry.setdefault(session, f)
    m = marker_re.search(line)
    if m:
        markers[(session, int(m.group(1)))] = f
    m = tick_re.search(line)
    if m:
        tick_frames.add(key)
        if int(m.group(1)) == 0:
            tick_count0 += 1
    m = fs_inv_re.search(line)
    if m:
        fs_inv_frames.add(key)
        if int(m.group(1)) == 1:
            fs_inv1 += 1

# Abschnitt eines Frames bestimmen.
def section(sess, f):
    a = markers.get((sess, 336))
    b = markers.get((sess, 337))
    c = markers.get((sess, 338))
    entry = room14_entry.get(sess)
    if entry is None:
        return None
    if a is not None and f < a:
        return "load" if f >= entry else None
    if a is not None and b is not None and a <= f < b:
        return "offen"
    if b is not None and c is not None and b <= f < c:
        return "zu"
    if a is not None and f >= a and b is None:
        return "offen"
    return None

agg = collections.defaultdict(lambda: [0, 0, 0])  # section -> [board, with, without]
for key, n in board.items():
    sess, f = key
    sec = section(sess, f)
    if sec is None:
        continue
    agg[sec][0] += n
    if key in blast:
        agg[sec][1] += n
    else:
        agg[sec][2] += n

order = ["load", "offen", "zu"]
print("abschnitt, brett_zeilen, davon_mit_blast, davon_ohne_blast")
for sec in order:
    b, w, wo = agg.get(sec, [0, 0, 0])
    print(f"{sec}, {b}, {w}, {wo}")
print()
print(f"INVTICK count= Zeilen: {len(tick_frames)} (davon count=0: {tick_count0})")
print(f"FRAMESTATE inv= Zeilen: {len(fs_inv_frames)} (davon inv=1: {fs_inv1})")
print(f"Marker: {sorted(markers.items())}")
print(f"Raum-14-Eintritte: {sorted(room14_entry.items())}")
print(f"Frames mit Brett: {len(board)}; Frames mit INV-BLAST 114: {len(blast)}")
overlap = [k for k in board if k in blast]
print(f"Frames mit Brett UND Blast114: {len(overlap)}")
