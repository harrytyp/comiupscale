#!/usr/bin/env python3
"""Issue #60: h/r-Paare aus einem Lauf fuer die Frames F88-F100 vergleichen.

Vor dem Auswerten festgelegt:
- Fenster: frame=88..100 (inklusive) laut frames.txt.
- Vergleich: r (640x480 bzw. bei scrollenden Raeumen nur das im Puffer
  gueltige Fenster cw x 480) mit LANCZOS auf 2x skalieren; h ist die
  Komposition in 2x (1280x960) und wird links auf dieselbe Breite
  beschnitten (r entspricht h-Spalten 0..cw*2-1, vgl. gfx.cpp:6308-6314,
  cam.txt Spalte cw).
- RGB-Summendifferenz je Pixel = |Rr-Rh| + |Gr-Gh| + |Br-Bh|.
- Schwelle: 40 (Summendifferenz > 40 zaehlt als abweichendes Pixel).
- Mindestflaeche: 200 px (darunter gilt der Frame als unauffaellig).
- Maximaldifferenz = groesste RGB-Summendifferenz ueber alle verglichenen Pixel.

Aufruf: messung_60wechsel.py <dumps_dir> [out_csv] [out_txt]
Default-Ausgabe: messung_60wechsel.csv / messung_60wechsel.txt neben dem Skript.
"""
import hashlib
import sys
from pathlib import Path

import numpy as np
from PIL import Image

SCHWELLE = 40
MINDESTFLAECHE = 200
FRAME_VON = 88
FRAME_BIS = 100
SKALIERUNG = 2

here = Path(__file__).resolve().parent
dumps = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
    "/opt/data/worktrees/comi-b/_measure_archive/huhn41/null60_nach1/dumps")
out_csv = Path(sys.argv[2]) if len(sys.argv) > 2 else here / "messung_60wechsel.csv"
out_txt = Path(sys.argv[3]) if len(sys.argv) > 3 else here / "messung_60wechsel.txt"

frames = {}
for line in (dumps / "frames.txt").read_text().splitlines():
    parts = line.split()
    if len(parts) < 2 or not parts[1].startswith("frame="):
        continue
    frames[int(parts[0])] = int(parts[1].split("=", 1)[1])


def messe(idx):
    hp = dumps / ("h%05d.ppm" % idx)
    rp = dumps / ("r%05d.ppm" % idx)
    if not (hp.exists() and rp.exists()):
        return None
    hi = Image.open(hp).convert("RGB")
    ri = Image.open(rp).convert("RGB")
    rw, rh = ri.size
    cw = min(hi.size[0], rw * SKALIERUNG)
    ch = min(hi.size[1], rh * SKALIERUNG)
    rs = ri.resize((rw * SKALIERUNG, rh * SKALIERUNG), Image.LANCZOS)
    a = np.asarray(hi.crop((0, 0, cw, ch)), dtype=np.int16)
    b = np.asarray(rs.crop((0, 0, cw, ch)), dtype=np.int16)
    diff = np.abs(a - b).sum(2)
    anzahl = int((diff > SCHWELLE).sum())
    maximum = int(diff.max())
    urteil = "ABWEICHUNG" if anzahl >= MINDESTFLAECHE else "ok"
    return {
        "frame": frames[idx], "idx": idx, "rw": rw, "px": int(diff.size),
        "anzahl": anzahl, "maximum": maximum, "urteil": urteil,
    }


def md5(path):
    return hashlib.md5(path.read_bytes()).hexdigest()[:8]


rows = []
for idx in sorted(frames):
    frame = frames[idx]
    if not (FRAME_VON <= frame <= FRAME_BIS):
        continue
    st = messe(idx)
    if st is None:
        rows.append({"frame": frame, "idx": idx, "rw": None, "px": None,
                     "anzahl": None, "maximum": None, "urteil": "fehlt"})
    else:
        rows.append(st)

csv_lines = [
    "frame,h_idx,r_idx,r_breite,vergleich_px,pixel_gt_%d,max_diff,urteil" % SCHWELLE,
]
for r in rows:
    if r["anzahl"] is None:
        csv_lines.append("%d,%05d,%05d,FEHLT,FEHLT,FEHLT,FEHLT,fehlt" % (
            r["frame"], r["idx"], r["idx"]))
    else:
        csv_lines.append("%d,%05d,%05d,%d,%d,%d,%d,%s" % (
            r["frame"], r["idx"], r["idx"], r["rw"], r["px"],
            r["anzahl"], r["maximum"], r["urteil"]))

txt_lines = [
    "fenster=F%d-F%d schwelle=%d mindestflaeche=%d skalierung=%d" % (
        FRAME_VON, FRAME_BIS, SCHWELLE, MINDESTFLAECHE, SKALIERUNG),
    "vergleich=r auf 2x LANCZOS, h links auf r-breite*2 beschnitten (scrollendes Fenster cw)",
] + csv_lines + ["", "kontext (ausserhalb des Fensters, gleiche Methode):"]
for idx in sorted(frames):
    frame = frames[idx]
    if FRAME_VON <= frame <= FRAME_BIS or idx < 20:
        continue
    if frame < FRAME_VON - 12 or frame > FRAME_BIS + 12:
        continue
    st = messe(idx)
    if st is None:
        continue
    txt_lines.append("%d,%05d,%05d,%d,%d,%d,%d,%s" % (
        st["frame"], st["idx"], st["idx"], st["rw"], st["px"],
        st["anzahl"], st["maximum"], st["urteil"]))

txt_lines += ["", "md5 der h/r-Dumps im Kontext:"]
for idx in sorted(frames):
    frame = frames[idx]
    if not (FRAME_VON - 12 <= frame <= FRAME_BIS + 12):
        continue
    hp = dumps / ("h%05d.ppm" % idx)
    rp = dumps / ("r%05d.ppm" % idx)
    if hp.exists() and rp.exists():
        txt_lines.append("frame=%d idx=%05d h=%s r=%s" % (
            frame, idx, md5(hp), md5(rp)))

out_csv.write_text("\n".join(csv_lines) + "\n")
out_txt.write_text("\n".join(txt_lines) + "\n")
print("\n".join(txt_lines))
