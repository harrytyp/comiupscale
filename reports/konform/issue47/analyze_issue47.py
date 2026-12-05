#!/usr/bin/env python3
import argparse
import collections
import csv
import re
import sys

DRAW = re.compile(
    r"^F=(\d+) DRAW kostuem actor=(\d+) costume=(\d+) cel=(\d+) "
    r"hd=\((-?\d+),(-?\d+)\) 8bit=\((-?\d+),(-?\d+)\) blit=(\d+)x(\d+)"
)
RAUMOBJ = re.compile(r"^F=(\d+) DRAW raumobj obj=(\d+)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", required=True)
    ap.add_argument("--costume", default="0070")
    ap.add_argument("--all-chicken", action="store_true")
    ap.add_argument("--csv", required=True)
    ap.add_argument("--summary", required=True)
    a = ap.parse_args()

    costumes = ["0067", "0068", "0069", "0070"] if a.all_chicken else [a.costume]
    draws = collections.defaultdict(lambda: collections.defaultdict(list))
    obj = collections.defaultdict(int)
    frame_ids = set()

    with open(a.state, errors="replace") as f:
        for line in f:
            m = DRAW.match(line)
            if m:
                fno = int(m.group(1))
                frame_ids.add(fno)
                c = m.group(3)
                if c in costumes:
                    hd = (int(m.group(5)), int(m.group(6)))
                    b8 = (int(m.group(7)), int(m.group(8)))
                    draws[c][fno].append(
                        (int(m.group(2)), hd, b8, int(m.group(9)), int(m.group(10)))
                    )
                continue
            m = RAUMOBJ.match(line)
            if m:
                frame_ids.add(int(m.group(1)))
                obj[int(m.group(1))] += 1

    frames = sorted(frame_ids)
    rows = []
    for c in costumes:
        for fno in frames:
            v = draws[c].get(fno, [])
            boxes = [x[1] for x in v]
            actors = [x[0] for x in v]
            box_count = collections.Counter(boxes)
            rows.append({
                "kostuem": c,
                "frame": fno,
                "zeichnungen_n": len(v),
                "boxen_m": len(set(boxes)),
                "boxen_doppelt": sum(1 for n in box_count.values() if n > 1),
                "akteure_k": len(set(actors)),
                "akteure": " ".join(str(x) for x in sorted(set(actors))),
                "raumobjekte": obj.get(fno, 0),
                "hd_boxes": " ".join(f"{x},{y}" for x, y in boxes),
                "8bit_boxes": " ".join(f"{x},{y}" for x, y in (x[2] for x in v)),
                "blit": " ".join(f"{w}x{h}" for w, h in (x[3:] for x in v)),
            })

    with open(a.csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    lines = []
    lines.append(f"state={a.state}")
    lines.append(f"frames={len(frames)} range={frames[0]}..{frames[-1]}")
    for c in costumes:
        rs = [r for r in rows if r["kostuem"] == c and r["zeichnungen_n"] > 0]
        n_dist = collections.Counter(r["zeichnungen_n"] for r in rs)
        m_dist = collections.Counter(r["boxen_m"] for r in rs)
        k_dist = collections.Counter(r["akteure_k"] for r in rs)
        dup_frames = sum(1 for r in rs if r["boxen_doppelt"] > 0)
        excess_frames = sum(1 for r in rs if r["zeichnungen_n"] > r["akteure_k"])
        actors = sorted({x for r in rs for x in r["akteure"].split()})
        boxes = {b for r in rs for b in r["hd_boxes"].split()}
        lines.append(
            f"kostuem {c}: frames_mit_zeichnung={len(rs)} "
            f"n_verteilung={dict(sorted(n_dist.items()))} "
            f"m_verteilung={dict(sorted(m_dist.items()))} "
            f"k_verteilung={dict(sorted(k_dist.items()))} "
            f"frames_mit_doppelter_box={dup_frames} "
            f"frames_n_gt_k={excess_frames} "
            f"akteure={','.join(actors)} verschiedene_hd_boxen={len(boxes)}"
        )
    with open(a.summary, "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    sys.exit(main())
