#!/usr/bin/env python3
"""Nachrechnung BEFUND 46b aus den Logs und Dumps des Lanes.

Kein h/r-Paar fuer Raum 25: der Normalweg-Ladevorgang setzt _currentRoom=25,
laesst aber _hdCurrentRoom=87 stehen. Deshalb wird hier gezaehlt, was wirklich
vorliegt (Raum25-Logzeilen, HD-Raum, Vordergrundanteil, Kostuem 0146) und
welche Paare der vorhandene HD_AUTO_SHOTS-Pfad geschrieben hat (alle Raum 87).
"""
import glob
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

LANE = Path("/opt/data/worktrees/comi-c")
ISSUE = LANE / "reports/konform/issue46b"


def room25_lines(path):
    rows = []
    for line in path.read_text(errors="replace").splitlines():
        if "room=25 hdRoom=" in line:
            rows.append(line.strip())
    return rows


def ego_room25(path):
    fs = []
    for line in path.read_text(errors="replace").splitlines():
        m = re.search(r"F=(\d+).*JEV EGO:.*room=25", line)
        if m:
            fs.append(int(m.group(1)))
    return fs


def costume0146(path):
    out = []
    for line in path.read_text(errors="replace").splitlines():
        if "costume HIT: actor=5 costume=0146" in line:
            out.append(line.strip())
    return out


def pair_count(autoshots):
    pairs = {}
    for s in sorted(glob.glob(str(autoshots / "s*.ppm"))):
        name = Path(s).name
        r = autoshots / name.replace("s", "r", 1)
        if not r.exists():
            continue
        m = re.search(r"raum(\d+)_cam(\d+)", name)
        key = (int(m.group(1)), int(m.group(2))) if m else (-1, -1)
        pairs.setdefault(key, []).append((Path(s), r))
    return pairs


def best_corr(hi, ri):
    ws = ri.width * hi.width
    _ = ws / 640.0
    spanne = hi.width - int(ri.width * (hi.width / 640.0))
    if spanne <= 0:
        return float(np.corrcoef(np.asarray(ri.resize(hi.size, Image.LANCZOS), dtype=float).ravel(),
                                 np.asarray(hi, dtype=float).ravel())[0, 1]), 0
    beste = (-1.0, 0)
    breite = int(ri.width * (hi.width / 640.0))
    for x0 in range(0, spanne + 1, 8):
        hc = hi.crop((x0, 0, x0 + breite, hi.height)).resize(ri.size, Image.LANCZOS)
        k = float(np.corrcoef(np.asarray(hc, dtype=float).ravel(),
                              np.asarray(ri, dtype=float).ravel())[0, 1])
        if k > beste[0]:
            beste = (k, x0)
    return beste


def main():
    normal = ISSUE / "run/hd_state.log"
    auto = ISSUE / "run_autoshots/hd_state.log"
    print("== Normalweg-Lauf (HD_DUMP_SEQ, run/hd_state.log) ==")
    lines = room25_lines(normal)
    f = ego_room25(normal)
    print("Raum25-Zeilen room=25 hdRoom=87: %d" % len(lines))
    print("EGO room=25 Frames: F=%d..F=%d (%d Messpunkte)" % (min(f), max(f), len(f)))
    hdrooms = sorted({re.search(r"hdRoom=(\d+)", l).group(1) for l in lines})
    print("hdRoom-Werte in Raum25: %s" % ",".join(hdrooms))
    fg = sorted({re.search(r"fg=\d+/\d+ \(([\d.]+)%\)", l).group(1)
                 for l in normal.read_text(errors="replace").splitlines()
                 if "step2 invArea" in l and "curRoom=25" in l})
    print("Vordergrundanteil fg in Raum25: %s Prozent" % ",".join(fg))
    c = costume0146(normal)
    print("Kostuem-0146-Treffer: %d" % len(c))
    if c:
        print("  erster: %s" % c[0])
        print("  letzter: %s" % c[-1])

    print("\n== Laengerer Kontrolllauf (run_autoshots, 320 Frames) ==")
    fa = ego_room25(auto)
    print("EGO room=25 Frames: F=%d..F=%d (%d Messpunkte)" % (min(fa), max(fa), len(fa)))
    ca = costume0146(auto)
    print("Kostuem-0146-Treffer: %d, letzter: %s" % (len(ca), ca[-1] if ca else "-"))
    fga = sorted({re.search(r"fg=\d+/\d+ \(([\d.]+)%\)", l).group(1)
                  for l in auto.read_text(errors="replace").splitlines()
                  if "step2 invArea" in l and "curRoom=25" in l})
    print("Vordergrundanteil fg in Raum25: %s Prozent" % ",".join(fga))

    print("\n== Ersatzlauf mit vorhandenem HD_AUTO_SHOTS-Pfad ==")
    pairs = pair_count(ISSUE / "autoshots")
    for (room, cam), lst in sorted(pairs.items()):
        print("Raum %d cam %d: %d Paare" % (room, cam, len(lst)))
    room25pairs = sum(len(v) for (r, _), v in pairs.items() if r == 25)
    print("Paare mit Raum 25: %d" % room25pairs)

    if pairs:
        (room, cam), lst = sorted(pairs.items())[0]
        h, r = lst[0]
        hi = Image.open(h).convert("L")
        ri = Image.open(r).convert("L")
        k, x0 = best_corr(hi, ri)
        hc = Image.open(h).convert("RGB")
        rc = Image.open(r).convert("RGB")
        breite = int(rc.width * (hc.width / 640.0))
        cut = hc.crop((x0, 0, x0 + breite, hc.height)) if x0 + breite <= hc.width else hc
        rs = rc.resize(cut.size, Image.LANCZOS)
        d = np.abs(np.asarray(rs).astype(int) - np.asarray(cut).astype(int)).sum(2)
        print("Kontrolle %s/%s: Korrelation %.3f, Abweichung>25 %d/%d (%.2f%%)"
              % (h.name, r.name, k, int((d > 25).sum()), d.size, 100.0 * (d > 25).sum() / d.size))

    print("\n== Sichtprobe normaler Ladevorgang (Fenster 640x480, screens/full_s1.png) ==")
    shot = Image.open(ISSUE / "screens/full_s1.png").convert("RGB").crop((960, 720, 1600, 1200))
    for ref in [LANE / "reports/konform/issue46/room25-8bit.png",
                LANE / "reports/konform/issue46/room25-hd.png"]:
        a = np.asarray(shot).astype(float)
        b = np.asarray(Image.open(ref).convert("RGB").resize(shot.size, Image.LANCZOS)).astype(float)
        corr = [np.corrcoef(a[..., ch].ravel(), b[..., ch].ravel())[0, 1] for ch in range(3)]
        print("%s: Korrelation R %.3f G %.3f B %.3f; Mittel R %.1f G %.1f B %.1f"
              % (ref.name, corr[0], corr[1], corr[2], a[..., 0].mean(), a[..., 1].mean(), a[..., 2].mean()))
    print("Sichtprobe-Mittel R %.1f G %.1f B %.1f"
          % tuple(np.asarray(shot).astype(float).mean(axis=(0, 1))))


if __name__ == "__main__":
    sys.exit(main())
