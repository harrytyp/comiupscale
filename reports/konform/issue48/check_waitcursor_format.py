#!/usr/bin/env python3
# Issue #48: zeigt offline, was der OpenGL-Cursor-Upload aus dem HD-Wartesymbol
# macht, wenn dessen echtes RGBA als CLUT8 gelesen wird.
#
# Aufruf:
#   /opt/data/local/comi-hd-repo/venv/bin/python \
#     reports/konform/issue48/check_waitcursor_format.py
#
# Kein Spielstart, kein OpenGL. Nur die installierte HD-PNG.

from PIL import Image
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
PNG = os.path.join(ROOT, "hd", "objects", "0003_system-wait-icon_0000.png")
OUT = os.path.dirname(os.path.abspath(__file__))


def main():
    im = Image.open(PNG)
    print("asset=%s" % PNG)
    print("mode=%s size=%dx%d" % (im.mode, im.size[0], im.size[1]))

    rgba = im.convert("RGBA")
    w, h = rgba.size
    data = rgba.tobytes()

    alpha = data[3::4]
    opaque = sum(1 for a in alpha if a > 0)
    distinct_alpha = len(set(alpha))

    # Der OpenGL-Pfad (opengl-graphics.cpp:1103-1104) zwingt dieses RGBA auf
    # CLUT8 und kopiert w*h Bytes (opengl-graphics.cpp:1191). Das sind die
    # ersten w*h Bytes des RGBA-Puffers, als w-breite Indizes gelesen.
    clut = data[:w * h]
    distinct_idx = len(set(clut))
    nonzero = sum(1 for b in clut if b != 0)
    print("echtes_rgba: alpha>0=%d von %d (%.2f%%), verschiedene_alpha=%d"
          % (opaque, w * h, 100.0 * opaque / (w * h), distinct_alpha))
    print("als_clut8: bytes=%d verschiedene_indizes=%d, index!=0=%d (%.2f%%)"
          % (len(clut), distinct_idx, nonzero, 100.0 * nonzero / len(clut)))

    # Diagnosebild: links echtes RGBA (auf weiss), rechts die w*h Bytes als
    # Graustufen-Indizes. Keine Spielpalette, nur Sichtbarmachung der Struktur.
    shown = Image.new("RGB", (w * 2 + 8, h), (255, 255, 255))
    shown.paste(rgba, (0, 0), rgba)
    clut_img = Image.frombytes("L", (w, h), clut).convert("RGB")
    shown.paste(clut_img, (w + 8, 0))
    out_png = os.path.join(OUT, "waitcursor_rgba_vs_clut8.png")
    shown.save(out_png)
    print("bild=%s" % out_png)


if __name__ == "__main__":
    main()
