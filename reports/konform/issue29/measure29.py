#!/usr/bin/env python3
"""Issue29: Alt(HD_NO_SHADOWBLEND=1) vs Aktuell Diff + Schattenfenster-Luma + Paarbild.
Aufruf (Repo-Root): python3 reports/konform/issue29/measure29.py
"""
from PIL import Image, ImageDraw
import os
B = "/opt/data/worktrees/comi-b/reports/konform/issue29"
def load(p): return Image.open(os.path.join(B, p)).convert("RGB")
frames = []
for i in range(5):
    cur = load(f"run_current/dumps/h{i:05d}.ppm")
    alt = load(f"run_alt/dumps/h{i:05d}.ppm")
    ref = load(f"run_current/dumps/r{i:05d}.ppm")
    if i == 0: print("sizes cur", cur.size, "alt", alt.size, "ref8bit", ref.size)
    W, H = cur.size
    pc, pa = cur.load(), alt.load()
    diff = [(x, y) for y in range(H) for x in range(W) if pc[x, y] != pa[x, y]]
    frames.append((len(diff), diff, cur, alt, ref))
    if diff:
        xs = [d[0] for d in diff]; ys = [d[1] for d in diff]
        print(f"frame{i}: diff={len(diff)} bbox x{min(xs)}..{max(xs)} y{min(ys)}..{max(ys)}")
    else:
        print(f"frame{i}: diff=0")
diff_all = [d for _, dl, *_ in frames for d in dl]
xs = [d[0] for d in diff_all]; ys = [d[1] for d in diff_all]
x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
print(f"ALL diff={len(diff_all)} bbox x{x0}..{x1} y{y0}..{y1} w={x1-x0+1} h={y1-y0+1}")
# luma im Schattenfenster (Frame 1 = frame40), HD-Koordinaten
def luma_stats(im, box):
    c = im.crop(box); px = list(c.getdata())
    lum = sum(0.299*r + 0.587*g + 0.114*b for r, g, b in px) / len(px)
    mean = tuple(round(sum(p[i] for p in px) / len(px), 1) for i in range(3))
    return mean, round(lum, 1), len(set(px))
_, _, cur, alt, ref = frames[1]
box = (x0, y0, x1 + 1, y1 + 1)
for name, im in [("HD aktuell", cur), ("HD alt(noShadowBlend)", alt)]:
    print(name, "fenster mean/luma/nfarben:", luma_stats(im, box))
# 8bit: r ist 594 breit statt 640 -> Skalierung auf HD-Fenster per Verhaeltnis (nur Anzeige/Luma-Naeherung)
sx, sy = cur.width / ref.width, cur.height / ref.height
rbox = (round(x0 / sx), round(y0 / sy), round((x1 + 1) / sx), round((y1 + 1) / sy))
print("8bit fenster mean/luma/nfarben:", "box", rbox, luma_stats(ref, rbox))
# Paarbild: Ausschnitt um Schattenfenster mit Rand, NEAREST x4, beschriftet
m = 60
bx0, by0 = max(0, x0 - m), max(0, y0 - m); bx1, by1 = min(cur.width, x1 + 1 + m), min(cur.height, y1 + 1 + m)
Z = 4
panels = []
for name, im in [("VORHER 8-Bit (r00001, Original)", ref.resize((bx1 - bx0, by1 - by0), Image.NEAREST) if False else None)]:
    pass
def hd_crop(im):
    c = im.crop((bx0, by0, bx1, by1)).resize(((bx1 - bx0) * Z, (by1 - by0) * Z), Image.NEAREST)
    d = ImageDraw.Draw(c)
    d.rectangle([(x0 - bx0) * Z, (y0 - by0) * Z, (x1 - bx0 + 1) * Z - 1, (y1 - by0 + 1) * Z - 1], outline=(255, 0, 0), width=3)
    d.rectangle([0, 0, c.width, 22], fill=(0, 0, 0)); return c
def r_crop():
    c = ref.crop((round(bx0 / sx), round(by0 / sy), round(bx1 / sx), round(by1 / sy)))
    c = c.resize(((bx1 - bx0) * Z, (by1 - by0) * Z), Image.NEAREST)
    d = ImageDraw.Draw(c); d.rectangle([0, 0, c.width, 22], fill=(0, 0, 0)); return c
panels = [("VORHER 8-Bit Original", r_crop()), ("HD ALT (HD_NO_SHADOWBLEND=1)", hd_crop(alt)), ("HD AKTUELL", hd_crop(cur))]
W = panels[0][1].width; Htot = sum(p[1].height + 24 for p in panels)
out = Image.new("RGB", (W, Htot), (40, 40, 40)); d = ImageDraw.Draw(out); y = 0
for label, p in panels:
    d.text((6, y + 5), label, fill=(255, 255, 0)); y += 24; out.paste(p, (0, y)); y += p.height
out.save(os.path.join(B, "paar_schatten_raum44.png"))
print("paarbild:", out.size, "fenster HD", box, "rand", (bx0, by0, bx1, by1))
