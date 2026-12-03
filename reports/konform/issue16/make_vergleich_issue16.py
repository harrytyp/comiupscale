#!/usr/bin/env python3
"""Erzeugt die beschrifteten Vorher/Nachher-Bilder zu Issue #16.

Aufruf (aus reports/konform/issue16):
  /opt/data/local/comi-hd-repo/venv/bin/python make_vergleich_issue16.py
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PACK = "/opt/data/local/comi-hd-repo/release/linux/game/hd"
BG = os.path.join(PACK, "backgrounds", "bg_0012.png")
OBJ = os.path.join(PACK, "objects")
RING = (192, 328, 216, 352)


def font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/" + name, size)
    except Exception:
        return ImageFont.load_default()


def crop(path, box):
    return Image.open(path).convert("RGB").crop(box)


def diamond_image():
    # h-Dumps sind 2x der 8-Bit-Ebene. Ausschnitt 8bit (150,290)-(250,390).
    box2 = (150 * 2, 290 * 2, 250 * 2, 390 * 2)
    zoom = 4
    panels = []
    for label, root, color in (
            ("VORHER  (ohne Fix)", "neu_before", (170, 0, 0)),
            ("NACHHER (Fix, lane-b16)", "neu_after", (0, 120, 0))):
        im = crop(os.path.join(HERE, root, "dumps", "h00150.ppm"), box2)
        im = im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)
        panels.append((label, im, color))
    # HD-Hintergrund als Kontrollstreifen
    h0 = Image.open(os.path.join(HERE, "neu_after", "dumps", "h00150.ppm"))
    bg = Image.open(BG).convert("RGB").resize(h0.size, Image.BOX)
    bg_crop = bg.crop(box2).resize(((box2[2] - box2[0]) * zoom,
                                    (box2[3] - box2[1]) * zoom), Image.NEAREST)
    panels.append(("HD-HINTERGRUND bg_0012 (Referenz)", bg_crop, (30, 30, 30)))

    f = font(26, True)
    fs = font(19)
    pad = 16
    label_h = 38
    sub_h = 58
    W = panels[0][1].width + 2 * pad
    H = sum(label_h + p[1].height + sub_h + 12 for p in panels) + pad
    canvas = Image.new("RGB", (W, H), (236, 236, 236))
    dr = ImageDraw.Draw(canvas)
    rel = ((RING[0] * 2 - box2[0]) * zoom, (RING[1] * 2 - box2[1]) * zoom,
           (RING[2] * 2 - box2[0]) * zoom, (RING[3] * 2 - box2[1]) * zoom)
    subs = [
        "Nach Aufnehmen: 1627 von 2304 HD-Pixeln im Diamant-Rechteck weichen "
        ">25 vom HD-Hintergrund ab (MAD 139,71).",
        "Nach Aufnehmen: 0 von 2304 HD-Pixeln weichen >25 ab (MAD 2,46); "
        "Rechteck ist wieder Hintergrund.",
        "bg_0012 enthaelt den Diamanten NICHT (Ring-Asset vs bg: MAD 150,44 ueber Alpha).",
    ]
    y = pad
    for (label, im, color), sub in zip(panels, subs):
        dr.text((pad, y), label, fill=color, font=f)
        y2 = y + label_h
        dr.rectangle([pad - 3, y2 - 3, pad + im.width + 3, y2 + im.height + 3],
                     outline=(70, 70, 70), width=2)
        canvas.paste(im, (pad, y2))
        dr.rectangle([pad + rel[0], y2 + rel[1], pad + rel[2] - 1, y2 + rel[3] - 1],
                     outline=(255, 30, 30), width=3)
        dr.text((pad, y2 + im.height + 6), sub, fill=(20, 20, 20), font=fs)
        y = y2 + im.height + sub_h + 12
    canvas.save(os.path.join(HERE, "vorher_nachher_diamant.png"))
    print("vorher_nachher_diamant.png", canvas.size)


def bag_image():
    # 8-Bit-Frame 55 (seq 00018), Beutel noch im Raum.
    x0, y0, x1, y1 = 168, 320, 232, 360
    r = Image.open(os.path.join(HERE, "neu_after", "dumps", "r00018.ppm")).convert("RGB")
    h = Image.open(os.path.join(HERE, "neu_after", "dumps", "h00018.ppm")).convert("RGB")
    eight = r.crop((x0, y0, x1, y1))
    hd = h.crop((x0 * 2, y0 * 2, x1 * 2, y1 * 2))
    asset = Image.open(os.path.join(OBJ, "0012_nickel-bag_0000.png"))
    asset = asset.resize(((x1 - x0) * 2, (y1 - y0) * 2), Image.BOX)
    # gleiche Zielgroesse 512x320
    eight = eight.resize((512, 320), Image.NEAREST)
    hd = hd.resize((512, 320), Image.NEAREST)
    asset = asset.resize((512, 320), Image.NEAREST)
    items = [
        ("8-BIT (r00018), Roh-Cel _0000: MAD 0,00 exakt 1392/1392",
         eight, (30, 30, 140)),
        ("HD-KOMPOSIT (h00018) bei hd=(672,1280), Faktor 4,00",
         hd, (0, 110, 0)),
        ("HD-ASSET objects/0012_nickel-bag_0000.png: bester Versatz dx=0 dy=0 (MAD 3,18)",
         asset, (140, 80, 0)),
    ]
    f = font(21, True)
    fs = font(17)
    pad = 14
    label_h = 32
    sub_h = 30
    W = 512 + 2 * pad
    H = len(items) * (label_h + 320 + sub_h + 10) + pad
    canvas = Image.new("RGB", (W, H), (236, 236, 236))
    dr = ImageDraw.Draw(canvas)
    y = pad
    for label, im, color in items:
        dr.text((pad, y), label, fill=color, font=f)
        y2 = y + label_h
        dr.rectangle([pad - 3, y2 - 3, pad + 512 + 3, y2 + 320 + 3],
                     outline=(70, 70, 70), width=2)
        canvas.paste(im, (pad, y2))
        dr.text((pad, y2 + 322), label.split(":")[-1].strip(), fill=(20, 20, 20), font=fs)
        y = y2 + 320 + sub_h + 10
    canvas.save(os.path.join(HERE, "beutel_vergleich.png"))
    print("beutel_vergleich.png", canvas.size)


if __name__ == "__main__":
    diamond_image()
    bag_image()
