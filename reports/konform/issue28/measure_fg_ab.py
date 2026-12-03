#!/usr/bin/env python3
"""Vergleicht je Frame die Wasser-Vordergrundpunkte zweier HD_Laeufe.

Aufruf: measure_fg_ab.py <fix-verzeichnis> <always-verzeichnis> [von] [bis]
Erwartet cam.txt und fg_region.log aus einem Lauf mit HD_DUMP_SEQ=1,
HD_CAPTURE_FRAME=1 HD_CAPTURE_STEP=1 und HD_TRACE_FG=<fenster>.
Prueft, dass beide Laeufe an jedem Frame denselben Kamerastand haben.
"""
import os
import sys


def load(d):
    cam = {}
    with open(os.path.join(d, "cam.txt"), encoding="utf-8") as f:
        for line in f:
            p = line.split()
            if len(p) >= 3:
                cam[int(p[0])] = (int(p[1]), int(p[2]))
    fg = {}
    with open(os.path.join(d, "fg_region.log"), encoding="utf-8") as f:
        for line in f:
            if not line.startswith("frame="):
                continue
            kv = dict(x.split("=") for x in line.split())
            fg[int(kv["frame"])] = int(kv["fg"])
    return cam, fg


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 1
    fc, ff = load(sys.argv[1])
    ac, af = load(sys.argv[2])
    lo = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    hi = int(sys.argv[4]) if len(sys.argv) > 4 else 10 ** 9
    frames = [k for k in sorted(set(ff) & set(af) & set(fc) & set(ac)) if lo <= k <= hi]
    mism = [k for k in frames if fc[k] != ac[k]]
    print("frame,camera_x,camera_top,fix_fg,always_fg,difference")
    for k in frames:
        print("%d,%d,%d,%d,%d,%d" % (k, fc[k][0], fc[k][1], ff[k], af[k], af[k] - ff[k]))
    print("frames=%d kamerastand_abweichungen=%d" % (len(frames), len(mism)))
    if frames:
        fs = sum(ff[k] for k in frames) / len(frames)
        as_ = sum(af[k] for k in frames) / len(frames)
        print("mittel fix=%.1f always=%.1f differenz=%.1f" % (fs, as_, as_ - fs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
