#!/usr/bin/env python3
# Issue #57: Vorher/Nachher-Bilder und Pixelvergleich aus den PPM-Dumps.
import os
from PIL import Image, ImageChops, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def load(d, n):
    return Image.open(os.path.join(BASE, d, "h%05d.ppm" % n)).convert("RGB")

def diffstat(a, b):
    d = ImageChops.difference(a, b)
    n = sum(1 for p in d.get_flattened_data() if p != (0, 0, 0)) if hasattr(d, "get_flattened_data") else \
        sum(1 for p in d.getdata() if p != (0, 0, 0))
    return n, d.getbbox()

def crop_zoom(im, box, z):
    c = im.crop(box)
    return c.resize((c.width * z, c.height * z), Image.NEAREST)

def label(img, text, h=44):
    out = Image.new("RGB", (img.width, img.height + h), (255, 255, 255))
    out.paste(img, (0, h))
    dr = ImageDraw.Draw(out)
    dr.text((8, 6), text, fill=(0, 0, 0), font=ImageFont.truetype(FONT, 28))
    return out

def main():
    # Cursor am oberen Rand: hdPos=(184,-100), sichtbar ab Zeile 100.
    # Dump ist halbiert (scale/2), also hdPos/2=(92,-50). Ausschnitt um den Cursor.
    box = (80, 0, 300, 130)
    z = 4
    before = load("before", 0)
    after = load("after_edge2", 0)
    b = label(crop_zoom(before, box, z), "VORHER  (hdPos y=-100, unbeschnitten)")
    a = label(crop_zoom(after, box, z), "NACHHER (src y=+100, dst y=0, beschnitten)")
    sheet = Image.new("RGB", (max(b.width, a.width), b.height + a.height + 8), (210, 210, 210))
    sheet.paste(b, (0, 0))
    sheet.paste(a, (0, b.height + 8))
    sheet.save(os.path.join(BASE, "BILD_57_vorher_nachher_rand.png"))
    print("Rand-Ausschnitt:", sheet.size)

    # Sichtbarer Cursorbereich (Zeilen 0..62 im Dump) muss vor/nach gleich sein.
    vis_box = (80, 0, 300, 70)
    vb = before.crop(vis_box)
    va = after.crop(vis_box)
    nvis, bboxvis = diffstat(vb, va)
    print("Rand sichtbarer Bereich diffpix=%d bbox=%s" % (nvis, bboxvis))

    # Cursor in Bildmitte: vor und nach pixelgleich?
    for n in range(4):
        bc = load("before_center", n)
        ac = load("after_center", n)
        nfull, bbox = diffstat(bc, ac)
        print("Mitte h%05d diffpix=%d bbox=%s" % (n, nfull, bbox))
    bc = load("before_center", 0)
    ac = load("after_center", 0)
    cbox = (1040, 800, 1320, 960)
    cs = Image.new("RGB", (cbox[2]-cbox[0], (cbox[3]-cbox[1])*2*2 + 60), (210, 210, 210))
    cb = label(crop_zoom(bc, cbox, 2), "VORHER")
    ca = label(crop_zoom(ac, cbox, 2), "NACHHER")
    cs.paste(cb, (0, 0))
    cs.paste(ca, (0, cb.height))
    cs.save(os.path.join(BASE, "BILD_57_mitte_vorher_nachher.png"))
    print("Mitte-Ausschnitt:", cs.size)

if __name__ == "__main__":
    main()
