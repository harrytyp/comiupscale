#!/usr/bin/env python3
"""Issue #38 criterion 1: package layout of hd/costumes.

200 reproducible files: sorted(os.listdir('hd/costumes'))[::127]
(25302 files -> exactly 200). Per file:
  - IHDR colour type (byte 25 of the PNG) == 6 (RGBA)
  - PIL mode == 'RGBA'
  - raw RGBA bytes byte 3 (index 3::4) == PIL alpha channel, per pixel
Output: package_layout_b38.txt (next to this script).
Run from repository root:
  /opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue38/measure_package_b38.py
"""
import os
import struct
import sys

try:
    from PIL import Image
except ImportError:
    print("PIL missing", file=sys.stderr)
    raise

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
COSTUMES = os.path.join(ROOT, "hd", "costumes")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "package_layout_b38.txt")

names = sorted(os.listdir(COSTUMES))
selected = names[::127][:200]
lines = []
lines.append("issue38 criterion 1: package layout hd/costumes")
lines.append(f"total files in hd/costumes: {len(names)}")
lines.append(f"selection: sorted(os.listdir)[::127][:200] -> {len(selected)} files")
lines.append(f"first: {selected[0]}  last: {selected[-1]}")

n_type6 = 0
n_mode_rgba = 0
total_pixels = 0
total_deviating = 0
deviating_files = []

for name in selected:
    path = os.path.join(COSTUMES, name)
    with open(path, "rb") as fh:
        head = fh.read(26)
    assert head[:8] == b"\x89PNG\r\n\x1a\n", name
    assert head[12:16] == b"IHDR", name
    colour_type = head[25]
    if colour_type == 6:
        n_type6 += 1
    else:
        deviating_files.append(f"{name}: IHDR colour type {colour_type} != 6")

    im = Image.open(path)
    if im.mode == "RGBA":
        n_mode_rgba += 1
    else:
        deviating_files.append(f"{name}: PIL mode {im.mode} != RGBA")
    raw = im.tobytes()                      # R,G,B,A per pixel
    alpha = im.getchannel("A").tobytes()    # decoder alpha plane
    byte3 = raw[3::4]
    dev = sum(1 for a, b in zip(byte3, alpha) if a != b)
    total_deviating += dev
    total_pixels += len(alpha)
    if dev:
        deviating_files.append(f"{name}: {dev} pixels byte3 != alpha plane")

n_all_type6 = 0
for name in names:
    with open(os.path.join(COSTUMES, name), "rb") as fh:
        head = fh.read(26)
    if head[25] == 6:
        n_all_type6 += 1
lines.append(f"IHDR colour type 6 (whole package): {n_all_type6}/{len(names)}")
lines.append(f"IHDR colour type 6: {n_type6}/{len(selected)}")
lines.append(f"PIL mode RGBA: {n_mode_rgba}/{len(selected)}")
lines.append(f"pixels checked: {total_pixels}")
lines.append(f"pixels with byte3 != decoder alpha plane: {total_deviating}")
if deviating_files:
    lines.append("deviations:")
    lines.extend("  " + d for d in deviating_files)
else:
    lines.append("deviations: none")
text = "\n".join(lines) + "\n"
with open(OUT, "w") as fh:
    fh.write(text)
print(text, end="")
