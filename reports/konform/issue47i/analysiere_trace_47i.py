#!/usr/bin/env python3
# Issue #47i: wertet das angehaengte hd_state.log (Statusfenster des Melders)
# sitzungsbewusst aus. Es enthaelt HD_STATE_LOG-Zeilen und, alle 30 Frames,
# "costume HIT". Keine DRAW-raumobj-Zeilen; die stammen aus dem eigenen Lauf.
import argparse
import collections
import re
import sys

START = re.compile(r"^F=0 room=\d+ hdRoom=\d+")
CHANGE = re.compile(r"^F=(\d+) ROOM CHANGE: entering room (\d+)")
HIT = re.compile(
    r"^F=(\d+) costume HIT: actor=(\d+) costume=(\d+) cel=(\d+) "
    r"pos=\((-?\d+),(-?\d+)\) surf=(\d+)x(\d+)"
)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", required=True)
    ap.add_argument("--room", type=int, default=26)
    a = ap.parse_args()

    sess = -1
    cur_room = None
    hit = collections.defaultdict(list)   # (sess, frame) -> records
    room_at = {}                          # (sess, frame) -> room
    rooms = collections.defaultdict(set)

    with open(a.state, errors="replace") as f:
        for line in f:
            if START.match(line):
                sess += 1
                cur_room = None
                continue
            m = CHANGE.match(line)
            if m:
                fr = int(m.group(1))
                cur_room = int(m.group(2))
                rooms[sess].add(cur_room)
                if fr:
                    room_at[(sess, fr)] = cur_room
                continue
            m = HIT.match(line)
            if m:
                fr = int(m.group(1))
                room_at[(sess, fr)] = cur_room
                hit[(sess, fr)].append((
                    int(m.group(2)), int(m.group(3)), int(m.group(4)),
                    (int(m.group(5)), int(m.group(6))),
                    int(m.group(7)), int(m.group(8)),
                ))

    print(f"sessions={sess + 1} room={a.room}")
    for s in sorted(rooms):
        if a.room not in rooms[s]:
            continue
        frames = sorted({fr for (ss, fr) in hit if ss == s and room_at.get((ss, fr)) == a.room})
        if not frames:
            print(f"  Sitzung {s}: Raum {a.room} betreten, aber keine HIT-Zeile")
            continue
        ids = collections.Counter()
        per_key = collections.defaultdict(list)
        for fr in frames:
            for r in hit[(s, fr)]:
                ids[(r[0], r[1])] += 1
                per_key[(fr, r[0], r[1])].append(r)
        multi = {k: v for k, v in per_key.items() if len(v) > 1}
        same_cel_diff_pos = 0
        exact = 0
        for k, v in per_key.items():
            c = collections.Counter((r[2], r[3]) for r in v)
            exact += sum(1 for n in c.values() if n > 1)
            bycel = collections.defaultdict(set)
            for r in v:
                bycel[r[2]].add(r[3])
            same_cel_diff_pos += sum(1 for poss in bycel.values() if len(poss) > 1)
        fr_range = f"{frames[0]}..{frames[-1]}"
        print(f"  Sitzung {s}: Raum {a.room}, HIT-Frames={len(frames)} ({fr_range})")
        print(f"    Akteur/Kostuem-Zeilen: " +
              ", ".join(f"actor={k[0]} costume={k[1]:04d}: {n}"
                        for k, n in sorted(ids.items())))
        print(f"    (Frame,Akteur,Kostuem)-Paare mit >1 Zeile: {len(multi)}")
        print(f"    gleiche Cel an mehreren Positionen: {same_cel_diff_pos}")
        print(f"    exakt gleiche Cel+Position mehrfach: {exact}")


if __name__ == "__main__":
    sys.exit(main())
