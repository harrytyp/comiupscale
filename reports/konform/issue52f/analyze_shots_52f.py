#!/usr/bin/env python3
"""Issue #52f: Pixelnachweis, dass das Inventarbrett im offenen Schnappschuss liegt.

Vergleicht `run/shot_offen.png` (offen) mit `run/shot_zu.png` (nach dem zweiten
`key i`) und mit `run/shot_load.png` (Ladeabschnitt). Als Brett-Referenz dient
die HD-Textur `hd/objects/0003_inventory-bg-object_0000.png` (Objekt 114, Raum 3,
state 0). Das Spielfenster wird aus den nicht-schwarzen Pixeln von shot_load
bestimmt; die Brett-Alpha wird auf genau dieses Fenster skaliert.

Aufruf:
  python3 analyze_shots_52f.py [run-verzeichnis] [brett-png]
"""
import sys

import numpy as np
from PIL import Image

RUN = sys.argv[1] if len(sys.argv) > 1 else "run"
TEX = sys.argv[2] if len(sys.argv) > 2 else \
    "/opt/data/local/comi-hd-repo/release/linux/game/hd/objects/0003_inventory-bg-object_0000.png"


def load(name):
    return np.array(Image.open(f"{RUN}/{name}.png").convert("RGB")).astype(int)


def diff_mask(a, b):
    return np.abs(a - b).sum(axis=2) > 30


load_im = load("shot_load")
offen = load("shot_offen")
zu = load("shot_zu")

nonblack = load_im.sum(axis=2) > 10
ys, xs = np.where(nonblack)
x0, x1 = xs.min(), xs.max() + 1
y0, y1 = ys.min(), ys.max() + 1
win_w, win_h = x1 - x0, y1 - y0

d_offen_zu = diff_mask(offen, zu)
d_offen_load = diff_mask(offen, load_im)

alpha = np.array(Image.open(TEX).convert("RGBA"))[:, :, 3]
alpha_win = np.array(Image.fromarray(alpha).resize((win_w, win_h), Image.NEAREST)) >= 128
dm = d_offen_zu[y0:y1, x0:x1]

inter = int((alpha_win & dm).sum())
union = int((alpha_win | dm).sum())
jaccard = inter / union if union else 0.0
alpha_in_diff = 100.0 * inter / max(1, int(alpha_win.sum()))
diff_in_alpha = 100.0 * inter / max(1, int(dm.sum()))

print(f"fenster: x={x0}..{x1 - 1} y={y0}..{y1 - 1} ({win_w}x{win_h})")
print(f"brett-textur: {TEX}")
print(f"aenderung offen-vs-zu im Fenster: {int(dm.sum())} von {win_w * win_h} Pixeln "
      f"({100.0 * dm.sum() / (win_w * win_h):.2f}%)")
print(f"aenderung offen-vs-load im Fenster: {int(d_offen_load[y0:y1, x0:x1].sum())} "
      f"von {win_w * win_h} Pixeln")
print(f"deckende Brett-Pixel im Fenster: {int(alpha_win.sum())}")
print(f"davon geaendert offen-vs-zu: {inter} ({alpha_in_diff:.2f}%)")
print(f"geaenderte Pixel, die auf dem Brett liegen: {diff_in_alpha:.2f}%")
print(f"Jaccard(Brett-Alpha, Aenderung): {jaccard:.3f}")
