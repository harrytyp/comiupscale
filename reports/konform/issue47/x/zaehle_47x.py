#!/usr/bin/env python3
# Issue #47x: zaehlt die "costume HIT"-Zeilen aus hd_state.log je Frame.
# Semantik (gfx.cpp:4341): Die Zeile steht im Eintrags-Loop von Step 2.6,
# also einmal je gezeichnetem HD-Kostuem-Eintrag (Glied oder Komplettfigur),
# und wird nur alle 30 Frames ausgeben (_hdFrameCount % 30 == 0).
# Das Log ist ein Append ueber viele Prozesslaeufe: F springt auf 0 zurueck,
# jeder Ruecksprung beginnt eine neue Sitzung.
import re
import sys
from collections import defaultdict, Counter

LOG = sys.argv[1] if len(sys.argv) > 1 else ".agent-runs/new47/hd_state.log"

fre = re.compile(r"^F=(\d+)")
hit = re.compile(
    r"costume HIT: actor=(\d+) costume=(\d+) cel=(\d+) "
    r"pos=\((-?\d+),(-?\d+)\) surf=(\d+)x(\d+) sort=(-?\d+) "
    r"scl=(\d+),(\d+) blit=(\d+)x(\d+)")
room = re.compile(r"^F=(\d+) ROOM CHANGE: entering room (\d+)")

session = -1
last_frame = -1
rooms = {}
frames = defaultdict(list)          # (session, frame) -> list of hit tuples
actors_per_frame = defaultdict(set)
frame_list = defaultdict(set)       # session -> set of sampled frames with HIT
room_changes = defaultdict(list)    # session -> list of (frame, room)

with open(LOG, "r", errors="replace") as fh:
    for line in fh:
        m = fre.match(line)
        if not m:
            continue
        fr = int(m.group(1))
        if fr < last_frame:
            session += 1
            frames.setdefault((session, -1), [])
        last_frame = fr
        rm = room.match(line)
        if rm:
            room_changes[session].append((int(rm.group(1)), int(rm.group(2))))
        h = hit.search(line)
        if h:
            ai, cos, cel, x, y, sw, sh, sort, sx, sy, bw, bh = map(int, h.groups())
            frames[(session, fr)].append((ai, cos, cel, x, y, sw, sh, sort, sx, sy, bw, bh))
            actors_per_frame[(session, fr)].add(ai)
            frame_list[session].add(fr)

# Nur nach Sampled-Frames ist gefragt; costume HIT existiert ohnehin nur dort.
def stats_for(actor, costume):
    total_frames = 0
    multi_frames = 0
    same_cel_multi = 0
    hist = Counter()
    per_session = Counter()
    examples = []
    for (s, fr), hits in sorted(frames.items()):
        if fr < 0:
            continue
        sel = [h for h in hits if h[0] == actor and h[1] == costume]
        if not sel:
            continue
        total_frames += 1
        per_session[s] += 1
        n = len(sel)
        hist[n] += 1
        if n > 1:
            multi_frames += 1
            cels = Counter(h[2] for h in sel)
            if any(v > 1 for v in cels.values()):
                same_cel_multi += 1
                if len(examples) < 12:
                    examples.append((s, fr, sel))
    return dict(total_frames=total_frames, multi_frames=multi_frames,
                same_cel_multi=same_cel_multi, hist=hist,
                per_session=per_session, examples=examples)

def print_stats(label, st):
    print(f"== {label} ==")
    print(f"  Sampled-Frames mit Treffer: {st['total_frames']}")
    print(f"  davon >1 Zeile im selben Frame: {st['multi_frames']}")
    print(f"  davon >1 Zeile mit gleicher cel: {st['same_cel_multi']}")
    print(f"  Verteilung Zeilen/Frame: {dict(sorted(st['hist'].items()))}")
    print(f"  betroffene Sitzungen (Index: Frames): {dict(sorted(st['per_session'].items()))}")
    for s, fr, sel in st['examples']:
        room = room_at(room_changes, s, fr)
        print(f"    Sitzung {s} F={fr} room={room}: " +
              "; ".join(f"cel={h[2]} pos=({h[3]},{h[4]}) sort={h[7]} scl={h[8]},{h[9]}" for h in sel))

def room_at(rc, s, fr):
    r = None
    for f, rm in rc.get(s, []):
        if f <= fr:
            r = rm
    return r

print(f"Log: {LOG}")
print(f"erkannte Sitzungen: {session + 1}")
print(f"Sampled-Frames mit mindestens einer costume-HIT-Zeile: "
      f"{sum(len(v) for v in frame_list.values())}")
for actor, cos in ((24, 67), (24, 70), (1, 2)):
    print_stats(f"actor={actor} costume={cos:04d}", stats_for(actor, cos))

# Zusatz: Frames, in denen Kostuem 0067 unter irgendeinem Actor mehrfach
# gezeichnet wird (unabhaengig von der Actor-Nummer).
print("== costume=0067, alle Actors ==")
byframe = Counter()
samecel = Counter()
for (s, fr), hits in frames.items():
    if fr < 0:
        continue
    sel = [h for h in hits if h[1] == 67]
    if not sel:
        continue
    byframe[len(sel)] += 1
    cels = Counter(h[2] for h in sel)
    if any(v > 1 for v in cels.values()):
        samecel[(s, fr)] += 1
print(f"  Verteilung Zeilen/Frame: {dict(sorted(byframe.items()))}")
print(f"  Frames mit doppelter gleicher cel: {len(samecel)}")
for (s, fr), _ in list(sorted(samecel.items()))[:20]:
    ts = [h for h in frames[(s, fr)] if h[1] == 67]
    print(f"    Sitzung {s} F={fr} room={room_at(room_changes, s, fr)}: " +
          "; ".join(f"a{h[0]} cel={h[2]} pos=({h[3]},{h[4]})" for h in ts))
