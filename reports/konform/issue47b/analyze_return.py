#!/usr/bin/env python3
"""Issue #47b: chicken draw/actor counting plus same-actor double draws per phase."""
import argparse
import collections
import re

DRAW = re.compile(
    r"^F=(\d+) DRAW kostuem actor=(\d+) costume=(\d+) cel=(\d+) "
    r"hd=\((-?\d+),(-?\d+)\) 8bit=\((-?\d+),(-?\d+)\) blit=(\d+)x(\d+)"
)
ROOM = re.compile(r"^F=(\d+) ROOM CHANGE: entering room (\d+)")


def stats(draws, frames):
    out = {}
    for c in ("0067", "0068", "0069", "0070"):
        per = [draws[f] for f in frames if f in draws]
        per = [v for v in per if any(x[1] == c for x in v)]
        n = [sum(1 for x in v if x[1] == c) for v in per]
        if not per:
            out[c] = dict(frames=0)
            continue
        boxes = []
        actors = []
        dupbox = 0
        ngtk = 0
        multiactor = 0
        for v in per:
            vs = [x for x in v if x[1] == c]
            bs = [x[2] for x in vs]
            as_ = [x[0] for x in vs]
            boxes.append(len(set(bs)))
            actors.append(len(set(as_)))
            if any(k > 1 for k in collections.Counter(bs).values()):
                dupbox += 1
            if len(vs) > len(set(as_)):
                ngtk += 1
            if any(k > 1 for k in collections.Counter(as_).values()):
                multiactor += 1
        out[c] = dict(
            frames=len(per),
            n_dist=dict(collections.Counter(n)),
            m_dist=dict(collections.Counter(boxes)),
            k_dist=dict(collections.Counter(actors)),
            dup_box_frames=dupbox,
            n_gt_k_frames=ngtk,
            same_actor_multi_frames=multiactor,
            actors=sorted({x[0] for v in per for x in v if x[1] == c}),
        )
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", required=True)
    ap.add_argument("--first-end", type=int, required=True,
                    help="last frame of first stay; map/return follow")
    ap.add_argument("--return-start", type=int, default=None)
    a = ap.parse_args()

    draws = collections.defaultdict(list)
    rooms = []
    maxf = 0
    with open(a.state, errors="replace") as f:
        for line in f:
            m = DRAW.match(line)
            if m:
                fno = int(m.group(1))
                maxf = max(maxf, fno)
                draws[fno].append((
                    int(m.group(2)), m.group(3), (int(m.group(5)), int(m.group(6))),
                    int(m.group(4)), int(m.group(9)), int(m.group(10))
                ))
                continue
            m = ROOM.match(line)
            if m:
                rooms.append((int(m.group(1)), int(m.group(2))))

    phases = [("first_stay", list(range(14, a.first_end + 1)))]
    if a.return_start is not None:
        phases.append(("map", list(range(a.first_end + 1, a.return_start))))
        phases.append(("after_return", list(range(a.return_start, maxf + 1))))

    print(f"state={a.state}")
    print(f"frames_with_any_draw={len(draws)} max_F={maxf} room_changes={rooms}")
    for name, frames in phases:
        st = stats(draws, frames)
        print(f"\n== {name} F={frames[0]}..{frames[-1]} ==")
        for c, s in st.items():
            if s["frames"] == 0:
                print(f"  {c}: no draws")
            else:
                print(f"  {c}: frames={s['frames']} N={s['n_dist']} M={s['m_dist']} "
                      f"K={s['k_dist']} dup_box_frames={s['dup_box_frames']} "
                      f"n_gt_k_frames={s['n_gt_k_frames']} "
                      f"same_actor_multi_frames={s['same_actor_multi_frames']} "
                      f"actors={s['actors']}")

    # explicit same-actor double draws in the last phase (or whole run)
    frames = phases[-1][1]
    examples = []
    dup_frames = 0
    for f in frames:
        by = collections.defaultdict(list)
        for x in draws.get(f, []):
            by[(x[0], x[1])].append(x)
        for (actor, c), v in by.items():
            if len(v) > 1:
                dup_frames += 1
                if len(examples) < 6:
                    examples.append((f, actor, c,
                                     [(x[3], x[2], x[4], x[5]) for x in v]))
    print(f"\n== same actor+costume drawn >1 in one frame ({phases[-1][0]}) ==")
    print(f"frames_with_duplicate_actor_draw={dup_frames}")
    for e in examples:
        print(f"  F={e[0]} actor={e[1]} costume={e[2]} "
              f"(cel,hd_box,blitw,blith)={e[3]}")


if __name__ == "__main__":
    main()
