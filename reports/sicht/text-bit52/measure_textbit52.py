#!/usr/bin/env python3
"""#36/text-bit52: A/B (Bit52 aus/an) + diff_share gegen 8-Bit, je Frame.

Vor den Laeufen festgelegt (18:2x UTC, vor B-Lauf):
- Diff = Pixel mit Summe |dRGB| > 25 (wie sicht.sh/E2), HD 1280x960, r 640x480.
- Raum19-Dialogband (HD): x 0..320, y 640..960 (E2-BBox x10..238/y673..899
  liegt darin); zusaetzlich E2-BBox als Teilband.
- Raum9: ganzes Bild + achsenscharfes Brettmass wie ebenen15 separat.
- verdeckte Textpixel (maximal, dump-basiert): A/B-diff im Band bei
  r-diff (Kontrolle, gleiche Szene) = 0. Sichtbarkeit des Textes in beiden
  Haelften per Crop pruefen; step2.7-Zaehlers (chars/glyphs/drawn) aus
  hd_state.log erganzend (gfx.cpp:5645, nur F%30==0 geloggt).
- diff_share: r per LANCZOS auf h-Groesse, Anteil diff>25, gesamt + Band.
Aufruf: measure_textbit52.py <seq_aus> <seq_an> <band x0 x1 y0 y1> <frame...>
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def load(p):
    return np.asarray(Image.open(p).convert("RGB")).astype(int)


def dmask(a, b):
    return np.abs(a - b).sum(2) > 25


seq_aus, seq_an = Path(sys.argv[1]), Path(sys.argv[2])
x0, x1, y0, y1 = (int(v) for v in sys.argv[3:7])
frames = sys.argv[7:] or [f"h{i:05d}" for i in range(63)]


def share_vs_r(hp, rp):
    h = load(hp)
    r = Image.open(rp).convert("RGB").resize((h.shape[1], h.shape[0]), Image.LANCZOS)
    m = dmask(h, np.asarray(r).astype(int))
    band = m[y0:y1, x0:x1]
    return float(m.mean()), int(m.sum()), float(band.mean()), int(band.sum())


for fr in frames:
    aus_h, an_h = seq_aus / f"{fr}.ppm", seq_an / f"{fr}.ppm"
    if not aus_h.exists() or not an_h.exists():
        print(f"{fr} FEHLT aus={aus_h.exists()} an={an_h.exists()}")
        continue
    rname = "r" + fr[1:]
    ha, hn = load(aus_h), load(an_h)
    dab = dmask(hs_aus := ha, hn)
    band_ab = dab[y0:y1, x0:x1]
    line = (f"{fr} ABdiff_gesamt={int(dab.sum())} ABdiff_band={int(band_ab.sum())} "
            f"band_px={band_ab.size}")
    ra_p, rn_p = seq_aus / f"{rname}.ppm", seq_an / f"{rname}.ppm"
    if ra_p.exists() and rn_p.exists():
        dr = dmask(load(ra_p), load(rn_p))
        # r-Band in 640x480 skaliert (halbe HD-Koordinaten)
        rb = dr[y0 // 2:y1 // 2, x0 // 2:x1 // 2]
        line += f" rAB_gesamt={int(dr.sum())} rAB_band={int(rb.sum())}"
        sa = share_vs_r(aus_h, ra_p)
        sn = share_vs_r(an_h, rn_p)
        line += (f" diffshare_aus={sa[0]:.6f}({sa[1]}) band={sa[2]:.6f}({sa[3]})"
                 f" an={sn[0]:.6f}({sn[1]}) band={sn[2]:.6f}({sn[3]})")
        if len(dab.nonzero()[0]):
            ys, xs = dab.nonzero()
            line += f" ABbbox=x{xs.min()}..{xs.max()} y{ys.min()}..{ys.max()}"
    print(line)
