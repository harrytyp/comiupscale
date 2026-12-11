#!/usr/bin/env python3
"""Issue #67 measure: actor2 (Schauspieler, costume 0101) cel sequences + hand pixels.

Inputs (paths relative to lane root /opt/data/worktrees/comi-b):
  reports/konform/issue67/run_before/hd_state_before.log   (HD_TRACE_DRAW/LIMBS)
  reports/konform/issue67/run_after/hd_state_after.log
  reports/konform/issue67/run_before/run.log              (debug(1) HDDBG LIMB, 8-bit)
  reports/konform/issue67/run_after/run.log
  hd/costumes/LFLF_0019_AKOS_0101_aframe_{1,127}.png       (body cel1, hand/script cel127)
  reports/konform/issue67/run_{before,after}/dumps/h00000.ppm (composite, optional)
Run: python3 reports/konform/issue67/measure_67.py
"""
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path("/opt/data/worktrees/comi-b")
ACTOR = 2          # Schauspieler Mitte, costume 0101
BODY = 1           # limb0 cel1
HAND = 127         # limb3 cel127 (Arm+Hand+Skript, w63 h37 in 8-bit logic)


def draw_seqs(log):
    seqs = defaultdict(list)
    pos = {}
    for ln in Path(log).read_text(errors="ignore").splitlines():
        m = re.match(r"F=(\d+) DRAW kostuem actor=2 costume=0101 cel=(\d+) hd=\((-?\d+),(-?\d+)\)", ln)
        if m:
            f, cel, x, y = int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4))
            seqs[f].append(cel)
            pos.setdefault(f, {})[cel] = (x, y)
    return seqs, pos


def limb_seqs(log):
    seqs = defaultdict(list)
    info = {}
    for ln in Path(log).read_text(errors="ignore").splitlines():
        m = re.search(r"HDDBG LIMB: F=(\d+) actor=2 limb=(\d+) subCel=(\d+) "
                      r"drawX=(-?\d+) drawY=(-?\d+) w=(\d+) h=(\d+)", ln)
        if m:
            f, limb, cel = int(m.group(1)), int(m.group(2)), int(m.group(3))
            seqs[f].append(cel)
            info[(f, cel)] = (limb, int(m.group(4)), int(m.group(5)), int(m.group(6)), int(m.group(7)))
    return seqs, info


def stats(label, seqs):
    both = before = 0
    pos = Counter()
    for f, s in seqs.items():
        if HAND in s and BODY in s:
            both += 1
            pos[(s.index(HAND), s.index(BODY))] += 1
            if s.index(HAND) < s.index(BODY):
                before += 1
    print(f"{label}: frames={len(seqs)} both_cel127+cel1={both} "
          f"cel127_before_body={before} cel127_after_body={both - before}")
    print(f"  pos(cel127,cel1) top: {pos.most_common(4)}")
    print(f"  F0 sequence: {seqs.get(0)}  (pos127={seqs[0].index(HAND)}, posBody={seqs[0].index(BODY)})")


before_draw, before_pos = draw_seqs(ROOT / "reports/konform/issue67/run_before/hd_state_before.log")
after_draw, _ = draw_seqs(ROOT / "reports/konform/issue67/run_after/hd_state_after.log")
before_8, info8 = limb_seqs(ROOT / "reports/konform/issue67/run_before/run.log")
after_8, _ = limb_seqs(ROOT / "reports/konform/issue67/run_after/run.log")

print("== HD order (DRAW kostuem actor=2) ==")
stats("before", before_draw)
stats("after ", after_draw)
print("== 8-bit order (HDDBG LIMB actor=2, akos paint order) ==")
stats("before", before_8)
stats("after ", after_8)
print("F0 limb info (limb,drawX,drawY,w,h):",
      {c: info8[(0, c)] for c in before_8[0]})

# --- texture-space visibility of cel127 at F0 positions ---
from PIL import Image  # noqa: E402
import numpy as np  # noqa: E402


def load(cel):
    return np.array(Image.open(ROOT / f"hd/costumes/LFLF_0019_AKOS_0101_aframe_{cel}.png")
                    .convert("RGBA")).astype(int)


t127, t1 = load(HAND), load(BODY)
x127, y127 = before_pos[0][HAND]   # (908,752) F0
x1, y1 = before_pos[0][BODY]       # (836,748) F0
dx, dy = x127 - x1, y127 - y1      # cel1 index = cel127 index + (72,4)
op127, op1 = t127[:, :, 3] > 10, t1[:, :, 3] > 10
cov = np.zeros(op127.shape, bool)
x0, x1b = max(0, -dx), min(op127.shape[1], op1.shape[1] - dx)
y0, y1b = max(0, -dy), min(op127.shape[0], op1.shape[0] - dy)
cov[y0:y1b, x0:x1b] = op127[y0:y1b, x0:x1b] & op1[y0 + dy:y1b + dy, x0 + dx:x1b + dx]
r, g, b = t127[:, :, 0], t127[:, :, 1], t127[:, :, 2]
skin = op127 & (r > 150) & (g > 70) & (g < 185) & (b < 130) & ((r - g) > 35)
paper = op127 & (r > 180) & (g > 140) & (b > 90) & ((r - b) > 40)
print(f"== texture space F0: cel127@{x127},{y127} cel1@{x1},{y1} ==")
for name, mask in [("opaque127 (Arm+Hand+Skript)", op127), ("skin hand/arm", skin), ("paper", paper)]:
    print(f"  {name}: total={int(mask.sum())} covered_by_body_before={int((mask & cov).sum())} "
          f"visible_before={int((mask & ~cov).sum())} visible_after={int(mask.sum())}")

# --- composite ppm counts (1280x960, cel127 box = blit/2) ---
hb_p = ROOT / "reports/konform/issue67/run_before/dumps/h00000.ppm"
ha_p = ROOT / "reports/konform/issue67/run_after/dumps/h00000.ppm"
if hb_p.exists() and ha_p.exists():
    hb = np.array(Image.open(hb_p).convert("RGB")).astype(int)
    ha = np.array(Image.open(ha_p).convert("RGB")).astype(int)
    bx, by, bw, bh = x127 // 2, y127 // 2, t127.shape[1] // 2, t127.shape[0] // 2

    def count(im, kind):
        sub = im[by:by + bh, bx:bx + bw]
        if kind == "paper":
            m = (sub[:, :, 0] > 180) & (sub[:, :, 1] > 140) & (sub[:, :, 2] > 90) & ((sub[:, :, 0] - sub[:, :, 2]) > 40)
        else:
            m = (sub[:, :, 0] > 150) & (sub[:, :, 1] > 70) & (sub[:, :, 1] < 185) & (sub[:, :, 2] < 130) & ((sub[:, :, 0] - sub[:, :, 1]) > 35)
        return int(m.sum())

    print(f"== composite h00000 box x{bx} y{by} {bw}x{bh} ==")
    print(f"  paper-beige: before={count(hb, 'paper')} after={count(ha, 'paper')}")
    print(f"  skin-orange: before={count(hb, 'skin')} after={count(ha, 'skin')}")
    print(f"  differing pixels whole image: {int((np.abs(ha - hb).sum(axis=2) > 0).sum())}")
