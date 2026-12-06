#!/usr/bin/env python3
"""Issue #52e3: Brett-Zeilen pro Frame gegen den 8-Bit-Blast-Eintrag 114 korrelieren.

Abschnitte ueber die FIFO-Marker `JEV VAR: 336/337/338`:
  336 = Ende Ladeabschnitt (vor dem ersten `key i`),
  337 = Ende Oeffnungsabschnitt,
  338 = Ende Schliessabschnitt.

Brett-Zeile = `INVBOARD overlay deferred=1`.
Blast-Nachweis hat zwei Quellen:
  - `INV-BLAST obj=114 `  (wird erst nach dem Inventar-Gate geloggt, kann fehlen),
  - `INVBOARD blast obj114 idx=<n> count=<m>` mit idx>=0 (Objekt 114 liegt in
    der 8-Bit-Blast-Queue, auch wenn der HD-Pfad den Eintrag spaeter ueberspringt).

Aufruf: analyze_52e3.py [hd_state.log]
"""
import re
import sys
import collections

LOG = sys.argv[1] if len(sys.argv) > 1 else "run/hd_state.log"

frame_re = re.compile(r"^F=(\d+) ")
board_re = re.compile(r"INVBOARD overlay deferred=1 .*room=(\d+) frame=(\d+)")
blastline_re = re.compile(r"INV-BLAST obj=114 ")
blastq_re = re.compile(r"INVBOARD blast obj114 idx=(-?\d+) count=(\d+)")
room_re = re.compile(r"ROOM CHANGE: entering room (\d+)")
marker_re = re.compile(r"JEV VAR: (33[678]) = ")
tick_re = re.compile(r"INVTICK: count=(\d+)")
fs_inv_re = re.compile(r"^FRAMESTATE .*\binv=(\d+)")
key_re = re.compile(r"INVKEY input area=.*path=key")
invactive_re = re.compile(r"INVBOARD obj114 .*invActive=1 ")

session = 0
last_frame = None
cur_frame = None
board = collections.Counter()
blast_line = set()
blast_q = set()
room14_entry = {}
markers = {}
tick_frames = set()
tick_count0 = 0
fs_inv_frames = set()
fs_inv1 = 0
key_frames = []
invactive = set()
rooms = {}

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
    if blastline_re.search(line):
        blast_line.add(key)
    m = blastq_re.search(line)
    if m and int(m.group(1)) >= 0:
        blast_q.add(key)
    m = room_re.search(line)
    if m and int(m.group(1)) == 14:
        if session not in room14_entry:
            room14_entry[session] = f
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
    if key_re.search(line):
        key_frames.append(f)
    if invactive_re.search(line):
        invactive.add(key)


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


agg = collections.defaultdict(lambda: [0, 0, 0])
section_frames = collections.Counter()
for key, n in board.items():
    sec = section(*key)
    if sec is None:
        continue
    agg[sec][0] += n
    if key in blast_line or key in blast_q:
        agg[sec][1] += n
    else:
        agg[sec][2] += n

for key in blast_q:
    sec = section(*key)
    if sec is not None:
        section_frames[sec] += 1

invactive_frames = collections.Counter()
for key in invactive:
    sec = section(*key)
    if sec is not None:
        invactive_frames[sec] += 1

order = ["load", "offen", "zu"]
print("abschnitt, brett_zeilen, davon_mit_blast, davon_ohne_blast")
for sec in order:
    b, w, wo = agg.get(sec, [0, 0, 0])
    print(f"{sec}, {b}, {w}, {wo}")
print()
print(f"INVTICK count= Zeilen: {len(tick_frames)} (davon count=0: {tick_count0})")
print(f"FRAMESTATE inv= Zeilen: {len(fs_inv_frames)} (davon inv=1: {fs_inv1})")
print(f"key-i-Frames (INVKEY input path=key): {key_frames}")
print(f"Marker: {sorted(markers.items())}")
print(f"Raum-14-Eintritte: {sorted(room14_entry.items())}")
print()
print("Nachweis, dass die Lage getroffen ist:")
print(f"  Frames mit 8-Bit-Blast obj114 (INVBOARD blast idx>=0): {len(blast_q)}")
print(f"  Frames mit INV-BLAST obj=114-Zeile: {len(blast_line)}")
print(f"  davon je Abschnitt (Blast-Queue): {dict(section_frames)}")
print(f"  Frames mit INVBOARD obj114 invActive=1 je Abschnitt: {dict(invactive_frames)}")
print(f"  Frames mit Brett-Zeile: {len(board)}")
print(f"  Frames mit Brett UND Blast-Queue-114: {len([k for k in board if k in blast_q])}")
