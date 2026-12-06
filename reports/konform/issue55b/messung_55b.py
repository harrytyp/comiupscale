#!/usr/bin/env python3
# Issue #55b: Zaehlung der Verb-Spuren und Sichtpaar aus einem Frame des Laufs.
# Aufruf: venv/bin/python messung_55b.py [run]
import sys, os, re
from pathlib import Path
import numpy as np
from PIL import Image, ImageChops

BASE = Path(__file__).resolve().parent
LANE = BASE.parent.parent.parent
run = sys.argv[1] if len(sys.argv) > 1 else "run1"
state = BASE / f"{run}_hd_state.log"
log = BASE / f"{run}.log"
dumps = BASE / f"{run}_dumps"

def count(path, pat):
    if not path.exists():
        return 0
    return len(re.findall(pat, path.read_bytes()))

print(f"run={run}")
for label, pat in [
    ("drawVerb CALL", rb"drawVerb CALL"),
    ("drawVerbBitmap CALL", rb"drawVerbBitmap CALL"),
    ("drawVerbBitmap:", rb"drawVerbBitmap:"),
    ("step2.8 verb-overlay", rb"step2.8 verb-overlay"),
    ("step2.8b verb-items", rb"step2.8b verb-items"),
    ("INVBOARD overlay deferred=1", rb"INVBOARD overlay deferred=1"),
    ("FRAMESTATE verb!=0x0", rb"FRAMESTATE[^\n]*verb=0x(?!0\b)"),
]:
    print(f"{label:32s} {count(state, pat)}")

def nf(path, pat):
    if not path.exists():
        return 0
    return len(re.findall(pat, path.read_bytes()))
for label, pat in [("RPRESS", rb"RPRESS"), ("RRELEASE", rb"RRELEASE"),
                   ("RHOLD queued", rb"RHOLD queued"),
                   ("findObject", rb"findObject\(")]:
    print(f"{label:32s} {nf(log, pat)}")

# Frame aus dem Inventarzustand (Raum 9), aus frames.txt.
target_frame = int(os.environ.get("FRAME", "760"))
frames = {}
for line in (dumps / "frames.txt").read_text().splitlines():
    m = re.match(r"(\d+) frame=(\d+)", line)
    if m:
        frames[int(m.group(2))] = int(m.group(1))
idx = frames.get(target_frame)
print(f"frame={target_frame} dump_index={idx}")

if idx is not None:
    h = Image.open(dumps / f"h{idx:05d}.ppm").convert("RGB")
    r = Image.open(dumps / f"r{idx:05d}.ppm").convert("RGB")
    print(f"hd={h.size} 8bit={r.size}")
    W, H = 1280, 960
    hd = h.resize((W, H), Image.LANCZOS)
    r8 = r.resize((W, H), Image.NEAREST)
    d = ImageChops.difference(hd, r8)
    out = LANE / "reports/sicht/55"
    out.mkdir(parents=True, exist_ok=True)
    hd.save(out / "hd.png")
    r8.save(out / "8bit.png")
    d.save(out / "diff.png")
    a = np.asarray(d).astype(np.int32)
    print(f"pixel: mean_abs={a.mean():.2f} nonzero={(a.max(2)>0).mean()*100:.2f}%")
    # Brettbereich y=180..236 (8-Bit) auf HD-Sichtskala abbilden.
    def ys(y): return int(y * H / h.size[1])
    y0, y1 = ys(180), ys(236)
    band = a[y0:y1, :, :]
    print(f"brettband y={y0}..{y1} mean_abs={band.mean():.2f}")
