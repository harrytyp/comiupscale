#!/usr/bin/env python3
# Issue #47i: zaehlt die HD-Zeichenaufrufe je Frame und je ID.
# Doppelung im Sinn der Frage: dieselbe ID wird im selben Frame mehrfach
# gezeichnet (N > K). Zusaetzlich wird die schaerfere Variante gezaehlt:
# dieselbe ID mit derselben Cel an derselben HD-Box mehrfach.
import argparse
import collections
import csv
import re
import sys

DRAW = re.compile(
    r"^F=(\d+) DRAW kostuem actor=(\d+) costume=(\d+) cel=(\d+) "
    r"hd=\((-?\d+),(-?\d+)\) 8bit=\((-?\d+),(-?\d+)\) blit=(\d+)x(\d+) sort=(-?\d+)"
)
RAUMOBJ = re.compile(
    r"^F=(\d+) DRAW raumobj obj=(\d+) room=(\d+) state=(-?\d+) "
    r"hd=\((-?\d+),(-?\d+)\) 8bit=\((-?\d+),(-?\d+)\) sz=(\d+)x(\d+)"
)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", required=True)
    ap.add_argument("--room", type=int, default=26)
    ap.add_argument("--csv", required=True)
    ap.add_argument("--summary", required=True)
    a = ap.parse_args()

    # frame -> kind -> id -> list of draw records
    draws = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(list)))
    cur_room = None
    room_change = re.compile(r"^F=(\d+) ROOM CHANGE: entering room (\d+)")

    with open(a.state, errors="replace") as f:
        for line in f:
            m = room_change.match(line)
            if m:
                cur_room = int(m.group(2))
                continue
            if cur_room != a.room:
                continue
            m = DRAW.match(line)
            if m:
                fno = int(m.group(1))
                actor = int(m.group(2))
                costume = int(m.group(3))
                cel = int(m.group(4))
                hd = (int(m.group(5)), int(m.group(6)))
                b8 = (int(m.group(7)), int(m.group(8)))
                draws[fno]["kostuem"][costume].append(
                    (actor, cel, hd, b8, int(m.group(9)), int(m.group(10)), int(m.group(11)))
                )
                continue
            m = RAUMOBJ.match(line)
            if m:
                fno = int(m.group(1))
                obj = int(m.group(2))
                state = int(m.group(4))
                hd = (int(m.group(5)), int(m.group(6)))
                b8 = (int(m.group(7)), int(m.group(8)))
                draws[fno]["raumobj"][obj].append(
                    (obj, state, hd, b8, int(m.group(9)), int(m.group(10)))
                )

    frames = sorted(draws)
    rows = []
    for fno in frames:
        for kind in ("kostuem", "raumobj"):
            for ident, recs in sorted(draws[fno][kind].items()):
                hd_boxes = [r[2] for r in recs]
                b8_boxes = [r[3] for r in recs]
                owners = {r[0] for r in recs}
                # schaerfere Doppelung: gleicher Eigentuemer + gleiche Cel/State
                # an gleicher HD-Box mehrfach.
                key = [(r[0], r[1], r[2]) for r in recs]
                dup_exact = sum(1 for n in collections.Counter(key).values() if n > 1)
                rows.append({
                    "kind": kind,
                    "id": ident,
                    "frame": fno,
                    "n": len(recs),
                    "m_hd": len(set(hd_boxes)),
                    "m_8bit": len(set(b8_boxes)),
                    "k_eigentuemer": len(owners),
                    "n_gt_k": int(len(recs) > len(owners)),
                    "exakte_doppelung": dup_exact,
                    "hd_boxes": " ".join(f"{x},{y}" for x, y in hd_boxes),
                    "8bit_boxes": " ".join(f"{x},{y}" for x, y in b8_boxes),
                    "eigentuemer": " ".join(str(x) for x in sorted(owners)),
                })

    with open(a.csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    lines = []
    lines.append(f"state={a.state} room={a.room}")
    lines.append(f"frames_mit_draw={len(frames)} range={frames[0]}..{frames[-1]}")
    for kind in ("kostuem", "raumobj"):
        rs = [r for r in rows if r["kind"] == kind]
        ids = sorted({r["id"] for r in rs})
        n_gt_k = sum(1 for r in rs if r["n_gt_k"])
        exact = sum(r["exakte_doppelung"] for r in rs)
        hd_ne_b8 = sum(1 for r in rs if r["m_hd"] != r["m_8bit"])
        lines.append(
            f"{kind}: ids={ids} zeilen={len(rs)} "
            f"frames_mit_n_gt_k={n_gt_k} exakte_doppelungen={exact} "
            f"frames_m_hd_ungleich_m_8bit={hd_ne_b8}"
        )
        for ident in ids:
            irs = [r for r in rs if r["id"] == ident]
            n_dist = collections.Counter(r["n"] for r in irs)
            m_dist = collections.Counter(r["m_hd"] for r in irs)
            m8_dist = collections.Counter(r["m_8bit"] for r in irs)
            k_dist = collections.Counter(r["k_eigentuemer"] for r in irs)
            lines.append(
                f"  id {ident:04d}: frames={len(irs)} n_verteilung={dict(sorted(n_dist.items()))} "
                f"m_hd_verteilung={dict(sorted(m_dist.items()))} "
                f"m_8bit_verteilung={dict(sorted(m8_dist.items()))} "
                f"k_verteilung={dict(sorted(k_dist.items()))} "
                f"n_gt_k_frames={sum(1 for r in irs if r['n_gt_k'])} "
                f"exakte_doppelung={sum(r['exakte_doppelung'] for r in irs)}"
            )
    with open(a.summary, "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    sys.exit(main())
