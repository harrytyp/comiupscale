#!/usr/bin/env python3
"""Issue29 Paarbild eng: Frame40 (h00001/r00001), Fenster um Guybrush-Fuesse.
HD-Fenster x560..740 y520..680 (Diff-Schwerpunkt x590..699 y550..649), NEAREST x4.
Aufruf (Repo-Root): python3 reports/konform/issue29/pair29.py"""
from PIL import Image, ImageDraw
B = "/opt/data/worktrees/comi-b/reports/konform/issue29"
cur = Image.open(f"{B}/run_current/dumps/h00001.ppm").convert("RGB")
alt = Image.open(f"{B}/run_alt/dumps/h00001.ppm").convert("RGB")
ref = Image.open(f"{B}/run_current/dumps/r00001.ppm").convert("RGB")
box = (560, 520, 740, 680); Z = 4
sx, sy = cur.width / ref.width, cur.height / ref.height
def panel(im, label, isref=False):
    b = (round(box[0]/sx), round(box[1]/sy), round(box[2]/sx), round(box[3]/sy)) if isref else box
    c = im.crop(b).resize(((box[2]-box[0])*Z, (box[3]-box[1])*Z), Image.NEAREST)
    return label, c
panels = [panel(ref, "VORHER 8-Bit Original (r00001, Frame40)", True),
          panel(alt, "HD ALT (HD_NO_SHADOWBLEND=1)"),
          panel(cur, "HD AKTUELL (ShadowBlend an)")]
W = panels[0][1].width; Htot = sum(p.height + 26 for _, p in panels)
out = Image.new("RGB", (W, Htot), (30, 30, 30)); d = ImageDraw.Draw(out); y = 0
for label, p in panels:
    d.text((8, y + 7), label, fill=(255, 255, 0)); y += 26; out.paste(p, (0, y)); y += p.height
out.save(f"{B}/paar_schatten_raum44_eng.png")
print("saved", out.size)
def stats(im, b):
    px = list(im.crop(b).getdata())
    lum = sum(.299*r + .587*g + .114*b2 for r, g, b2 in px) / len(px)
    return tuple(round(sum(p[i] for p in px)/len(px), 1) for i in range(3)), round(lum, 1), len(set(px))
win = (590, 560, 700, 640)
print("HD aktuell fenster590-700/560-640:", stats(cur, win))
print("HD alt      fenster590-700/560-640:", stats(alt, win))
print("8bit        fenster(skaliert)    :", stats(ref, (round(590/sx), round(560/sy), round(700/sx), round(640/sy))))
