#!/usr/bin/env python3
"""Issue #25 Befund 3: senkrechten Versatz je Raum messen.

Importiert analyse_pair aus harness/ab_scroll.py (gleiche best_shift-Logik wie der
getrackte Harness), zusaetzlich werden dx und dy getrennt sowie ihr Verlauf
ausgegeben. Kein Engine-Eingriff.

Aufruf: measure_y.py <raumordner> <csv>
"""
import os
import re
import sys

HARNESS = "/opt/data/worktrees/comi-c/harness"
sys.path.insert(0, HARNESS)
from ab_scroll import analyse_pair  # noqa: E402


def main():
    roomdir, csv = sys.argv[1], sys.argv[2]
    refdir, hddir = os.path.join(roomdir, "hd_refscan"), os.path.join(roomdir, "hd_scan")

    def frame_no(p):
        m = re.match(r"[a-z](\d+)", os.path.basename(p))
        return int(m.group(1)) if m else -1

    refs = {frame_no(p): p for p in os.listdir(refdir) if p.endswith(".ppm")} if os.path.isdir(refdir) else {}
    hds = {frame_no(p): p for p in os.listdir(hddir) if p.endswith(".ppm")} if os.path.isdir(hddir) else {}
    pairs = sorted(set(refs) & set(hds))
    rows = []
    for n in pairs:
        m, _ = analyse_pair(os.path.join(refdir, refs[n]), os.path.join(hddir, hds[n]))
        rows.append((n, m["dx"], m["dy"], m["guete"]))

    room = os.path.basename(roomdir.rstrip("/")).replace("room", "")
    if len(rows) < 3:
        print(f"Raum {room}: {len(rows)} Paare -> nicht gemessen")
        line = f"{room};{len(rows)};nicht_gemessen;;;;;;"
    else:
        dys = [abs(r[2]) for r in rows]
        dxs = [abs(r[1]) for r in rows]
        # Drift: letzter minus erster (Vorzeichen wie ab_scroll.py slope_y, hier exakt).
        drift_y = rows[-1][2] - rows[0][2]
        drift_x = rows[-1][1] - rows[0][1]
        mean_q = sum(r[3] for r in rows) / len(rows)
        line = (f"{room};{len(rows)};gemessen;{max(dys)};{max(dxs)};"
                f"{drift_y};{drift_x};{rows[0][2]};{rows[-1][2]};{mean_q:.2f}")
        print(f"Raum {room}: {len(rows)} Paare, |dy|max={max(dys)}, |dx|max={max(dxs)}, "
              f"dy_erst={rows[0][2]} dy_letzt={rows[-1][2]} drift_y={drift_y}, "
              f"mittlere Guete={mean_q:.2f}")
        print("  Verlauf (nr, dx, dy): " + ", ".join(f"{r[0]}:{r[1]},{r[2]}" for r in rows))
    head = not os.path.exists(csv)
    with open(csv, "a", encoding="utf-8") as f:
        if head:
            f.write("raum;paare;status;dy_abs_max;dx_abs_max;drift_y;drift_x;dy_erst;dy_letzt;guete_mit\n")
        f.write(line + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
