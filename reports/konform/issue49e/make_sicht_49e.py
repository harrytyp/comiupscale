#!/usr/bin/env python3
"""Erzeugt aus dem 49e-Nachher-Lauf (Raum 28, Frame h00005/r00005) das Sichtpaar
und die Cursor-Messung. Ein Lauf, ein Frame; CURSOR_HD obj=108 ist in diesem Frame aktiv."""
from pathlib import Path
import numpy as np
from PIL import Image

LANE = Path("/opt/data/worktrees/comi-b")
RUN = LANE / "reports/konform/issue49e/after/dumps"
OUT = LANE / "reports/sicht/49"
OUT.mkdir(parents=True, exist_ok=True)
FRAME = "00005"

hi = Image.open(RUN / f"h{FRAME}.ppm").convert("RGB")
ri = Image.open(RUN / f"r{FRAME}.ppm").convert("RGB")
r_s = ri.resize(hi.size, Image.LANCZOS)
hi.save(OUT / "hd.png")
r_s.save(OUT / "8bit.png")
ri.save(OUT / "8bit_nativ.png")
d = np.abs(np.asarray(r_s).astype(int) - np.asarray(hi).astype(int)).sum(2)
m = d > 25
rgb = np.zeros((*d.shape, 3), dtype=np.uint8)
rgb[m] = (255, 60, 60)
rgb[~m] = (np.asarray(hi)[~m] * 0.25).astype(np.uint8)
Image.fromarray(rgb).save(OUT / "diff.png")
korr = float(np.corrcoef(np.asarray(ri.resize(hi.size, Image.LANCZOS), dtype=float).ravel(),
                         np.asarray(hi, dtype=float).ravel())[0, 1])
(OUT / "messung.txt").write_text(
    f"basis=h{FRAME}.ppm/r{FRAME}.ppm\nkorrelation={korr:.3f}\n"
    f"abweichung_pixel={int(m.sum())}\n")
(OUT / "ausrichtung.txt").write_text(
    "sicher\n"
    f"gleicher Frame h{FRAME}.ppm/r{FRAME}.ppm aus einem Lauf, Korrelation {korr:.3f}, "
    f"mittlere Differenz {float(d.mean()):.2f}\n")

# Cursorflaeche: CURSOR_HD obj=108 mpos=(104,56) hotspot=(39,24)
# HD-Ursprung (260,128), Dump ist HD/2. Deckende BBox des Nordpfeils im Asset
# (object_map: 0003_north-arrow-icon_0000.png) (124,48)-(212,164).
def load(tag):
    return np.asarray(Image.open(LANE / f"reports/konform/issue49e/{tag}/dumps/h{FRAME}.ppm")
                      .convert("RGB")).astype(int)

b = load("before2")
a = load("after")
x0, y0 = (260 + 124) // 2, (128 + 48) // 2
x1, y1 = (260 + 212) // 2 + 1, (128 + 164) // 2 + 1
bb, aa = b[y0:y1, x0:x1], a[y0:y1, x0:x1]

def met(im):
    g = im.astype(int)
    dx = np.abs(np.diff(g, axis=1)).max(axis=2)
    dy = np.abs(np.diff(g, axis=0)).max(axis=2)
    return {
        "farben": int(len(np.unique(im.reshape(-1, 3), axis=0))),
        "kanten128": int((dx > 128).sum() + (dy > 128).sum()),
        "grad": round(float(np.abs(dx).mean() + np.abs(dy).mean()), 2),
    }

bmet, amet = met(bb), met(aa)
mad = round(float(np.abs(aa - bb).mean()), 2)
lines = [
    "# Issue 49e - Cursorflaeche Ausgangspfeil (Raum 28, Frame h00005)",
    f"# BBox = deckende Flaeche des Assets 0003_north-arrow-icon_0000.png, Dump {x0},{y0}-{x1},{y1}",
    f"vorher  CURSOR_SET img=108 ohne CURSOR_ITEM, SD-Rueckfall 80x56 * 4: farben={bmet['farben']} kanten>128={bmet['kanten128']} grad={bmet['grad']}",
    f"nachher CURSOR_HD obj=108 sz=(320x224) Hotspot (39,24):       farben={amet['farben']} kanten>128={amet['kanten128']} grad={amet['grad']}",
    f"MAD vorher/nachher in derselben Flaeche: {mad}",
]
(LANE / "reports/konform/issue49e/messung_49e.txt").write_text("\n".join(lines) + "\n")
Image.fromarray(bb.astype(np.uint8)).resize((bb.shape[1] * 4, bb.shape[0] * 4), Image.NEAREST).save(
    LANE / "reports/konform/issue49e/cursor_before_arrow.png")
Image.fromarray(aa.astype(np.uint8)).resize((aa.shape[1] * 4, aa.shape[0] * 4), Image.NEAREST).save(
    LANE / "reports/konform/issue49e/cursor_after_arrow.png")
print("\n".join(lines))
print("sicht:", korr)
