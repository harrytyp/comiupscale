#!/usr/bin/env python3
"""Ebenen-15: Sichtpaar (erster offener Frame) + Brett-Ueberdeckung zaehlen.

Aufruf: measure_board.py <dumps_dir> <out_dir> <board_tex_png>
Festgelegt vor dem B-Lauf:
- Offen = Frame, bei dem die Bretttextur im deckenden Bereich
  (Alpha>=128, Position (0,0)) ausserhalb der Symbolboxen an
  <= 50000 px um mehr als 40 (RGB-Summe) abweicht. Geschlossen ~3,6 Mio.
- Gewaehlter Frame = erster offener Frame (wie #37: h00003).
- Ueberdeckung = Pixel im deckenden Brettbereich mit Summenabweichung
  > 40 gegen die HD-Bretttextur, ausserhalb der fuenf Symbolboxen
  (HD: x=(100,190,280,370,460)*4, y=180*4, 320x224, vgl. INV-BLAST
  gfx.cpp:4241) und ausserhalb der Cursorbox (hdPos (280,124), 320x224,
  CURSOR_HD-Log). Beide Zwischensummen werden ausgegeben.
- Paar-Zahlen wie sicht.sh/audit.py: r auf h-Groesse (LANCZOS),
  Korrelation Graustufen, abweichung_pixel = Pixel mit Summen-Diff > 25,
  diff_share = Anteil dieser Pixel.
"""
import glob
import sys
from pathlib import Path

import numpy as np
from PIL import Image

dumps, out, texp = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)

tex = np.asarray(Image.open(texp).convert("RGBA"))
th, tw = tex.shape[:2]
opaque = tex[:, :, 3] >= 128
sym = np.zeros((1920, 2560), bool)
for x in (100, 190, 280, 370, 460):
    sym[720:720 + 224, x * 4:x * 4 + 320] = True
cur = np.zeros((1920, 2560), bool)
cur[124:124 + 224, 280:280 + 320] = True


def board_stats(frame_rgb):
    f = frame_rgb[:th, :tw].astype(int)
    d = np.abs(f - tex[:, :, :3].astype(int)).sum(2)
    m = (d > 40) & opaque
    outside_sym = m & ~sym[:th, :tw]
    outside_both = outside_sym & ~cur[:th, :tw]
    ys, xs = np.nonzero(outside_both)
    bbox = (f"x {xs.min()}..{xs.max()} y {ys.min()}..{ys.max()}" if len(ys) else "leer")
    keep = opaque & ~sym[:th, :tw] & ~cur[:th, :tw]
    return {
        "opaque_px": int(opaque.sum()),
        "diff40_total": int(m.sum()),
        "diff40_outside_symbols": int(outside_sym.sum()),
        "diff40_outside_symbols_cursor": int(outside_both.sum()),
        "bbox_outside_both": bbox,
        "mean_abs_outside": float(d[keep].mean()),
    }


hs = sorted(glob.glob(str(dumps / "h*.ppm")))
chosen = None
for hp in hs:
    st = board_stats(np.asarray(Image.open(hp).convert("RGB")))
    print(f"{Path(hp).name} outside_sym={st['diff40_outside_symbols']}")
    if st["diff40_outside_symbols"] <= 50000:
        chosen = (hp, st)
        break
if chosen is None:
    print("FEHLER: kein offener Frame gefunden")
    sys.exit(1)
hp, st = chosen
rp = str(dumps / Path(hp).name.replace("h", "r", 1))
h = Image.open(hp).convert("RGB")
r = Image.open(rp).convert("RGB")
r_s = r.resize(h.size, Image.LANCZOS)
korr = float(np.corrcoef(np.asarray(r_s.convert("L"), float).ravel(),
                         np.asarray(h.convert("L"), float).ravel())[0, 1])
d = np.abs(np.asarray(r_s).astype(int) - np.asarray(h).astype(int)).sum(2)
m = d > 25
h.save(out / "hd.png")
r_s.save(out / "8bit.png")
r.save(out / "8bit_nativ.png")
rgb = np.zeros((*d.shape, 3), dtype=np.uint8)
rgb[m] = (255, 60, 60)
rgb[~m] = (np.asarray(h)[~m] * 0.25).astype(np.uint8)
Image.fromarray(rgb).save(out / "diff.png")
lines = [
    f"basis={Path(hp).name}/{Path(rp).name}",
    f"korrelation={korr:.3f}",
    f"abweichung_pixel={int(m.sum())}",
    f"diff_share={float(m.mean()):.6f}",
    f"brett_opaque_px={st['opaque_px']}",
    f"brett_diff40_gesamt={st['diff40_total']}",
    f"brett_diff40_ausserhalb_symbole={st['diff40_outside_symbols']}",
    f"brett_diff40_ausserhalb_symbole_cursor={st['diff40_outside_symbols_cursor']}",
    f"brett_bbox_ausserhalb={st['bbox_outside_both']}",
    f"brett_mittlere_abw_ausserhalb={st['mean_abs_outside']:.3f}",
]
(out / "messung.txt").write_text("\n".join(lines) + "\n")
sicher = korr >= 0.75 and float(d.mean()) >= 2.0
(out / "ausrichtung.txt").write_text(
    ("sicher\n" if sicher else "unsicher\n")
    + f"gleicher Frame {Path(hp).name}/{Path(rp).name}, Korrelation {korr:.3f}, "
    + f"mittlere Differenz {float(d.mean()):.2f}\n")
print("\n".join(lines))
