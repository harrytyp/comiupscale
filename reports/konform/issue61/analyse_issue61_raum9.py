#!/usr/bin/env python3
"""Issue #61: 8-Bit-Bereich hinter dem offenen Inventar (Raum 9) messen.

Liest die Vollbild-Dumps (h*.png/ppm) eines Laufs mit HD_TINT_8BIT=1 und
zaehlt die Magenta-Pixel (= Pixel aus der 8-Bit-Ebene) getrennt nach
- gesamtem Bild,
- deckender Flaeche des HD-Inventarbretts (Alpha >= 128),
- durchsichtigem Rand des HD-Inventarbretts (Alpha < 128),
- Streifen unter dem Brett.

Aufruf:
  python3 analyse_issue61_raum9.py [RUN_DIR]
Ohne Argument: RUN_DIR = <Skriptordner>/raum9_run.
"""
import glob
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
HD = "/opt/data/local/comi-hd-repo/comi-hd-final/hd"
BOARD = os.path.join(HD, "objects", "0003_inventory-bg-object_0000.png")
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONTB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def load_rgb(path):
    if path.endswith(".ppm") and not os.path.exists(path):
        path = path[:-4] + ".png"
    return np.asarray(Image.open(path).convert("RGB")).astype(np.int16)


def magenta_mask(a):
    return (a[..., 0] > 250) & (a[..., 1] < 40) & (a[..., 2] > 250)


def board_masks():
    b = np.asarray(Image.open(BOARD).convert("RGBA"))
    alpha = b[..., 3]
    return alpha >= 128, alpha < 128, alpha.shape


def measure(run):
    op, br, (H, W) = board_masks()
    frames = sorted(glob.glob(os.path.join(run, "dumps", "h*.ppm")) +
                    glob.glob(os.path.join(run, "dumps", "h*.png")))
    if not frames:
        raise SystemExit("keine h*.ppm/png in %s/dumps" % run)
    rows = []
    for p in frames:
        h = load_rgb(p)
        mag = magenta_mask(h)
        hb = mag[:H, :W]
        rows.append({
            "name": os.path.basename(p).rsplit(".", 1)[0],
            "whole": int(mag.sum()),
            "op": int((hb & op).sum()),
            "br": int((hb & br).sum()),
            "below": int(mag[H:, :].sum()),
            "total": int(mag.size),
        })
    return rows, op, br, (H, W), frames


def fmt(n):
    return f"{n:,}".replace(",", ".")


def report(run, rows, op, br, shape):
    H, W = shape
    lines = []
    lines.append(f"HD-Brett {W}x{H}: deckend(Alpha>=128) {fmt(int(op.sum()))} px "
                 f"({100*op.mean():.2f}%), durchsichtig(Alpha<128) {fmt(int(br.sum()))} px "
                 f"({100*br.mean():.2f}%)")
    lines.append("")
    lines.append(f"{'Frame':8s} {'Magenta ges.':>14s} {'% Bild':>8s} {'davon Rand':>12s} "
                 f"{'% Rand':>8s} {'deckend':>10s} {'unter Brett':>12s}")
    for r in rows:
        pct = 100.0 * r["whole"] / r["total"]
        pctbr = 100.0 * r["br"] / int(br.sum())
        lines.append(f"{r['name']:8s} {fmt(r['whole']):>14s} {pct:7.2f}% "
                     f"{fmt(r['br']):>12s} {pctbr:7.2f}% {fmt(r['op']):>10s} {fmt(r['below']):>12s}")
    # offener Frame = meiste Magenta-Pixel, geschlossener = wenigste
    offen = max(rows, key=lambda r: r["whole"])
    zu = min(rows, key=lambda r: r["whole"])
    lines.append("")
    lines.append(f"Offen: {offen['name']}  Magenta {fmt(offen['whole'])} px = "
                 f"{100*offen['whole']/offen['total']:.2f}% des Bildes; "
                 f"{100*offen['br']/int(br.sum()):.2f}% des Brettrands, "
                 f"{fmt(offen['br'])} px = {100*offen['br']/offen['total']:.2f}% des Bildes")
    lines.append(f"Geschlossen: {zu['name']}  Magenta {fmt(zu['whole'])} px = "
                 f"{100*zu['whole']/zu['total']:.2f}% des Bildes")
    return "\n".join(lines), offen, zu


def make_image(run, frames, offen, zu, path):
    op, br, (H, W) = board_masks()
    name_to_path = {os.path.basename(p).rsplit(".", 1)[0]: p for p in frames}
    hz = load_rgb(name_to_path[zu["name"]])
    ho = load_rgb(name_to_path[offen["name"]])
    PW, PH = 1280, 960
    pad = 18
    title_h = 74
    cap_h = 92
    canvas = Image.new("RGB", (2 * PW + 3 * pad, PH + title_h + cap_h + 2 * pad), (18, 18, 18))
    d = ImageDraw.Draw(canvas)
    f1 = ImageFont.truetype(FONTB, 24)
    f2 = ImageFont.truetype(FONT, 20)
    f3 = ImageFont.truetype(FONT, 17)

    def panel(arr, x0, title, color):
        im = Image.fromarray(arr.astype(np.uint8)).resize((PW, PH), Image.BOX)
        canvas.paste(im, (x0, title_h + pad))
        d.text((x0, pad + 6), title, font=f1, fill=color)
        # Brettrand rot umranden: Randmaske auf Panelgroesse, dilatiert, Differenz.
        bm = Image.fromarray((br.astype(np.uint8) * 255)).resize((PW, PH), Image.NEAREST)
        bm = bm.point(lambda v: 255 if v > 0 else 0)
        dil = bm.filter(ImageFilter.MaxFilter(5))
        edge = np.asarray(dil).astype(int) - np.asarray(bm).astype(int)
        e = Image.fromarray(np.where(edge > 0, 255, 0).astype(np.uint8))
        red = Image.new("RGB", (PW, PH), (255, 40, 40))
        canvas.paste(red, (x0, title_h + pad), e)
        # Brett-Rechteck
        d.rectangle([x0, title_h + pad, x0 + PW - 1, title_h + pad + int(PH * H / W)],
                    outline=(0, 255, 255), width=2)

    from PIL import ImageFilter
    panel(hz, pad, f"Geschlossen ({zu['name']}): {fmt(zu['whole'])} Magenta-px "
                   f"= {100*zu['whole']/zu['total']:.2f}%", (200, 200, 200))
    panel(ho, 2 * pad + PW, f"Offen ({offen['name']}): {fmt(offen['whole'])} Magenta-px "
                            f"= {100*offen['whole']/offen['total']:.2f}%", (255, 120, 120))
    # Beschriftung
    y = title_h + pad + PH + 14
    d.text((pad, y), "Rot umrandet: durchsichtiger Rand des HD-Bretts "
                     "(Alpha < 128, 14,43% der Brettflaeche). Cyan: Brett-Rechteck.",
           font=f2, fill=(230, 230, 230))
    d.text((pad, y + 26),
           f"Im offenen Zustand liegen {100*offen['br']/int(br.sum()):.1f}% dieses Randes "
           f"({fmt(offen['br'])} px) als 8-Bit-Ebene vor (Magenta durch HD_TINT_8BIT=1); "
           f"deckende Brettflaeche: {fmt(offen['op'])} px Magenta.",
           font=f3, fill=(210, 210, 210))
    d.text((pad, y + 50),
           "Das HD-Brett existiert (0003_inventory-bg-object_0000.png, 2560x1888, 85,57% deckend). "
           "Ursache ist die zu grosse 8-Bit-Vordergrund-/Inventarmaske, nicht eine fehlende HD-Textur.",
           font=f3, fill=(210, 210, 210))
    canvas.save(path)
    return path


if __name__ == "__main__":
    run = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "raum9_run")
    rows, op, br, shape, frames = measure(run)
    text, offen, zu = report(run, rows, op, br, shape)
    print(text)
    outtxt = os.path.join(run, "measurement.txt")
    with open(outtxt, "w") as f:
        f.write(text + "\n")
    img = make_image(run, frames, offen, zu, os.path.join(run, "BILD_61_raum9_markierung.png"))
    print("Bild:", img)
