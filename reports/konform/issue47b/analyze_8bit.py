#!/usr/bin/env python3
"""Issue #47b: 8-bit layer view of chicken draws per frame and costume.

Counts, per frame and costume on the 8-bit plane:
  N  = number of DRAW lines (drawings)
  M8 = number of distinct 8bit=(x,y) positions
  K  = number of distinct actor= values
  dup8  = frames where one 8bit position is drawn more than once
  n_gt_m8 = frames where N > M8 (a drawing without its own 8bit position)
Also reports same-actor (24, costume 0067) double draws with both 8bit positions.
"""
import argparse
import collections
import re

DRAW = re.compile(
    r"^F=(\d+) DRAW kostuem actor=(\d+) costume=(\d+) cel=(\d+) "
    r"hd=\((-?\d+),(-?\d+)\) 8bit=\((-?\d+),(-?\d+)\) blit=(\d+)x(\d+)"
)
COSTUMES = ("0067", "0068", "0069", "0070")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", required=True)
    ap.add_argument("--first-end", type=int, required=True)
    ap.add_argument("--return-start", type=int, default=None)
    ap.add_argument("--dup-actor", type=int, default=24)
    ap.add_argument("--dup-costume", default="0067")
    a = ap.parse_args()

    draws = collections.defaultdict(list)
    maxf = 0
    with open(a.state, errors="replace") as f:
        for line in f:
            m = DRAW.match(line)
            if not m:
                continue
            fno = int(m.group(1))
            maxf = max(maxf, fno)
            draws[fno].append((int(m.group(2)), m.group(3),
                               (int(m.group(7)), int(m.group(8))), int(m.group(4))))

    phases = [("first_stay", range(14, a.first_end + 1))]
    if a.return_start is not None:
        phases.append(("map", range(a.first_end + 1, a.return_start)))
        phases.append(("after_return", range(a.return_start, maxf + 1)))

    print(f"state={a.state}\nframes_with_any_draw={len(draws)} max_F={maxf}")
    for name, frames in phases:
        print(f"\n== {name} F={frames[0]}..{frames[-1]} ==")
        for c in COSTUMES:
            per = []
            for f in frames:
                vs = [x for x in draws.get(f, []) if x[1] == c]
                if vs:
                    per.append(vs)
            if not per:
                print(f"  {c}: no draws")
                continue
            n = [len(v) for v in per]
            m8 = [len({x[2] for x in v}) for v in per]
            k = [len({x[0] for x in v}) for v in per]
            dup8 = sum(
                1 for v in per
                if any(cnt > 1 for cnt in collections.Counter(x[2] for x in v).values())
            )
            ngtm = sum(1 for nn, mm in zip(n, m8) if nn > mm)
            ngtk = sum(1 for nn, kk in zip(n, k) if nn > kk)
            actors = sorted({x[0] for v in per for x in v})
            print(f"  {c}: frames={len(per)} N={dict(collections.Counter(n))} "
                  f"M8={dict(collections.Counter(m8))} "
                  f"K={dict(collections.Counter(k))} dup8_frames={dup8} "
                  f"n_gt_m8_frames={ngtm} n_gt_k_frames={ngtk} actors={actors}")

    # duplicate actor/costume draws: list frames and both 8bit positions
    frames = phases[-1][1]
    dframes = []
    same_pos = 0
    diff_pos = 0
    for f in frames:
        vs = [x for x in draws.get(f, [])
              if x[0] == a.dup_actor and x[1] == a.dup_costume]
        if len(vs) > 1:
            dframes.append(f)
            if len({x[2] for x in vs}) < len(vs):
                same_pos += 1
            else:
                diff_pos += 1
    print(f"\n== actor={a.dup_actor} costume={a.dup_costume} drawn >1 in one frame "
          f"({phases[-1][0]}) ==")
    print(f"dup_frames={len(dframes)} first={dframes[:1]} last={dframes[-1:]} "
          f"all_distinct_8bit={diff_pos} has_same_8bit={same_pos}")
    print(f"frame_list={','.join(map(str, dframes))}")
    for f in dframes[:3]:
        vs = [x for x in draws[f] if x[0] == a.dup_actor and x[1] == a.dup_costume]
        print(f"  F={f}: " + "; ".join(f"cel={x[3]} 8bit={x[2]}" for x in vs))


if __name__ == "__main__":
    main()
