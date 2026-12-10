#!/usr/bin/env python3
"""Issue29 Textur-Alpha-Zaehler. Aufruf (Repo-Root):
   python3 reports/konform/issue29/count29.py
Zaehlt fuer AKOS_0002 aframe_22/aframe_0: Alpha-Histogramm und die
Schatten-Braun-Praedikat-Flaeche (Bereiche wie gfx.cpp:4682, nur Farbwerte)."""
from PIL import Image
import collections, sys
paths = sys.argv[1:] or [
    "run/game/hd/costumes/LFLF_0001_AKOS_0002_aframe_22.png",
    "run/game/hd/costumes/LFLF_0001_AKOS_0002_aframe_0.png"]
def brown(r, g, b): return 140 <= r <= 205 and 30 <= g <= 80 and b <= 15
for p in paths:
    im = Image.open(p).convert("RGBA"); W, H = im.size; px = im.load()
    hist = im.getchannel("A").histogram(); tot = W * H
    b_all = b_opaque = b_trans = b_mid = 0
    b_last64 = b_top3 = 0
    for y in range(H):
        for x in range(W):
            r, g, b, a = px[x, y]
            if brown(r, g, b):
                b_all += 1
                if a == 255:
                    b_opaque += 1
                    if y >= H - 64: b_last64 += 1
                    if y < H // 3: b_top3 += 1
                elif a == 0: b_trans += 1
                else: b_mid += 1
    print(f"{p} mode=RGBA size={W}x{H} total={tot}")
    print(f"  alpha0={hist[0]} ({100*hist[0]/tot:.2f}%) alpha255={hist[255]} alphaMitte={tot-hist[0]-hist[255]}")
    print(f"  braunPraedikat(Farbe)={b_all} davon alpha255={b_opaque} alpha0={b_trans} alphaMitte={b_mid}")
    if b_all: print(f"  -> transparenter Anteil in Braunflaeche: {100*b_trans/b_all:.2f}% ; deckend: {100*b_opaque/b_all:.2f}%")
    print(f"  braun+deckend letzte64Zeilen={b_last64} oberesDrittel={b_top3}")
