#!/usr/bin/env python3
"""Issue 8 Runde 5: Sichtpaar Raum 28 aus EINEM Lauf/Frame bauen.

Quelle: reports/konform/issue8/run28_r5_after/dumps/h00000.ppm (HD-Komposit)
und r00000.ppm (8-Bit-Vorlage desselben Frames). Ziel: reports/sicht/8/
  8bit.png 8-Bit-Frame 2x NEAREST, Schattenfenster markiert
  hd.png   HD-Komposit, dasselbe Fenster markiert
  diff.png Zoom des Fensters 8-Bit | HD, 3x NEAREST mit Beschriftung
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

SICHT = Path("/opt/data/local/comi-hd-repo/reports/sicht/8")
DUMPS = Path("/opt/data/local/comi-hd-repo/reports/konform/issue8/run28_r5_after/dumps")
WIN_HD = (969, 650, 1056, 727)          # x0,y0,x1,y1 im HD-Bild
ZOOM = (900, 600, 1150, 790)
FARBE = (255, 0, 255)


def rahmen(im: Image.Image, box, skala: int = 1) -> Image.Image:
    im = im.copy()
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = [v * skala for v in box]
    d.rectangle([x0 - 1, y0 - 1, x1, y1], outline=FARBE, width=2)
    return im


def main() -> int:
    hd = Image.open(DUMPS / "h00000.ppm").convert("RGB")
    r8 = Image.open(DUMPS / "r00000.ppm").convert("RGB")
    print("hd", hd.size, "8bit", r8.size)
    gross = r8.resize((hd.width, hd.height), Image.NEAREST)

    rahmen(gross, WIN_HD).save(SICHT / "8bit.png")
    rahmen(hd, WIN_HD).save(SICHT / "hd.png")

    z8 = gross.crop(ZOOM).resize(((ZOOM[2] - ZOOM[0]) * 3, (ZOOM[3] - ZOOM[1]) * 3), Image.NEAREST)
    zh = hd.crop(ZOOM).resize(((ZOOM[2] - ZOOM[0]) * 3, (ZOOM[3] - ZOOM[1]) * 3), Image.NEAREST)
    breite = z8.width + zh.width + 12
    seite = Image.new("RGB", (breite, z8.height + 26), (24, 24, 24))
    seite.paste(z8, (0, 26))
    seite.paste(zh, (z8.width + 12, 26))
    d = ImageDraw.Draw(seite)
    d.text((6, 6), "8-BIT", fill=(255, 255, 255))
    d.text((z8.width + 18, 6), "HD (Fix Runde 5)", fill=(255, 255, 255))
    seite.save(SICHT / "diff.png")

    a = np.asarray(Image.open(SICHT / "hd.png").convert("RGB"), dtype=float)
    b = np.asarray(Image.open(SICHT / "8bit.png").convert("RGB"), dtype=float)
    print("geschrieben: 8bit.png hd.png diff.png", a.shape, b.shape)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
