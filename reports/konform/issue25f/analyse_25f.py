#!/usr/bin/env python3
"""Issue #25f: die 2 px waagerechte Verschiebung in Raum 79 nachrechnen.

Liest ausschliesslich stage25f/scan/s0NN_raum79_cam320.ppm (1280x960) und
stage25f/ref/r0NN_raum79_cam320.ppm (640x480), NN = 066..080.

Der Scan wird mit Faktor 2 und BOX (Mittelwert je 2x2-Block) auf 640x480
verkleinert. NEAREST ist an dieser Stelle eine Alias-Probe: sie nimmt nur jedes
zweite HD-Pixel und macht dx 0 und 1 fast gleich; BOX ist die flaechentreue
2:1-Verkleinerung. Dieselbe Rechnung laeuft zusaetzlich in HD-Aufloesung, damit
die Zahlen direkt gegen den FFT-Best-Shift aus harness/ab_scroll.py stehen.
Ausgegeben werden SAD-Werte fuer dx = -3..3, dy = 0, je Bildnummer auch die
Einzelwerte dx = 0, 1, 2. Die Verschiebung rechnet ohne np.roll nur auf dem
gueltigen Ueberlappungsbereich, damit keine Randspalte auf die andere Seite
laeuft. Zusaetzlich dieselbe Rechnung in HD-Aufloesung, damit die Zahlen direkt
gegen den FFT-Best-Shift aus harness/ab_scroll.py stehen.

Aufruf: python3 reports/konform/issue25f/analyse_25f.py
"""
import glob
import hashlib
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
REF = os.path.join(ROOT, "stage25f", "ref")
SCAN = os.path.join(ROOT, "stage25f", "scan")
BG = os.path.join(ROOT, "hd", "backgrounds", "0079_clifface.png")

sys.path.insert(0, os.path.join(ROOT, "harness"))
from ab_compare import best_shift  # noqa: E402


def load(path):
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.int16)


def pairs():
    def no(path):
        return int(re.match(r"[rs](\d+)", os.path.basename(path)).group(1))
    refs = {no(p): p for p in glob.glob(os.path.join(REF, "*.ppm"))}
    scans = {no(p): p for p in glob.glob(os.path.join(SCAN, "*.ppm"))}
    return [(n, refs[n], scans[n]) for n in sorted(set(refs) & set(scans))]


def down(n, path):
    return np.asarray(Image.open(path).convert("RGB").resize((640, 480), Image.BOX), dtype=np.int16)


def sad(scan, ref, dx, box):
    """SAD in RGB-Punkten, Scan um dx nach rechts verschoben, nur gueltiger Ueberlapp.

    Kein np.roll: dx > 0 vergleicht ref[:, :-dx] mit scan[:, dx:], dx < 0
    vergleicht ref[:, -dx:] mit scan[:, :dx]. Der Ausschnitt box=(x0,y0,x1,y1)
    wird auf den gueltigen x-Bereich beschnitten, damit keine Randspalte auf
    die andere Seite laeuft.
    """
    x0, y0, x1, y1 = box
    w = scan.shape[1]
    vx0 = max(x0, max(0, -dx))
    vx1 = min(x1, min(w, w - dx))
    return float(np.abs(ref[y0:y1, vx0:vx1] - scan[y0:y1, vx0 + dx:vx1 + dx]).mean())


def table(scan, ref, box, shifts=range(-3, 4)):
    vals = {d: sad(scan, ref, d, box) for d in shifts}
    best = min(vals, key=vals.get)
    return vals, best


def bbox(mask):
    ys, xs = np.where(mask)
    if not len(xs):
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def fft_peak(ref_up, hd):
    """Rohwerte der Kreuzkorrelation bei dx = 0, 1, 2 und das FFT-Ergebnis."""
    def gray(a):
        return 0.299 * a[:, :, 0] + 0.587 * a[:, :, 1] + 0.114 * a[:, :, 2]
    ga, gb = gray(ref_up), gray(hd)
    ga = ga - ga.mean()
    gb = gb - gb.mean()
    cc = np.fft.fftshift(np.fft.irfft2(np.fft.rfft2(ga) * np.conj(np.fft.rfft2(gb)), s=ga.shape))
    cy, cx = cc.shape[0] // 2, cc.shape[1] // 2
    peaks = {d: float(cc[cy, cx + d]) for d in (0, 1, 2)}
    dx, dy, q = best_shift(ref_up, hd)
    return peaks, dx, dy, q


REGIONS = [
    ("ohne Figur", (420, 160, 620, 440)),
    ("Figur/Objekt", (88, 38, 122, 72)),
    ("Detail Leiter", (126, 0, 196, 48)),
]


def main():
    rows = []
    md5 = hashlib.md5(open(os.path.join(REF, "r074_raum79_cam320.ppm"), "rb").read()).hexdigest()
    print("md5 r074: %s" % md5)
    print("== 640x480, Scan per BOX/2, SAD (RGB-Mittel), dy = 0 ==")
    print("bild dx-3 dx-2 dx-1 dx0 dx1 dx2 dx3 best")
    for n, rp, sp in pairs():
        ref = load(rp)
        scan = down(n, sp)
        vals, best = table(scan, ref, (0, 0, 640, 480))
        rows.append((n, ref, scan))
        print("%3d " % n + " ".join("%7.4f" % vals[d] for d in range(-3, 4)) + " %+d" % best)

    print()
    print("== 1280x960, SAD gegen die mit NEAREST hochgezogene Vorlage, dy = 0 ==")
    print("bild dx0 dx1 dx2 best | FFT dx,dy Guete | Korr dx0 dx1 dx2")
    for n, rp, sp in pairs():
        ref = load(rp)
        hd = load(sp)
        ref_up = np.asarray(Image.fromarray(ref.astype(np.uint8)).resize((1280, 960), Image.NEAREST), dtype=np.int16)
        box = (6, 6, 1274, 954)
        vals = {d: sad(hd, ref_up, d, box) for d in range(-3, 4)}
        best = min(vals, key=vals.get)
        peaks, fdx, fdy, q = fft_peak(ref_up, hd)
        print("%3d %.4f %.4f %.4f %+d | %+d,%+d %.2f | %.5g %.5g %.5g"
              % (n, vals[0], vals[1], vals[2], best, fdx, fdy, q, peaks[0], peaks[1], peaks[2]))

    print()
    print("== Bereiche, 640x480, SAD dx -2..2 und Minimum ==")
    for name, box in REGIONS:
        print("-- %s, box %s" % (name, box))
        for n, ref, scan in rows:
            vals, best = table(scan, ref, box)
            print("  %3d " % n + " ".join("dx%+d %.4f" % (d, vals[d]) for d in range(-2, 3))
                  + " best %+d (%.4f)" % (best, vals[best]))

    print()
    print("== Randspalte x = 639 (Scan aus HD x 1278..1279, x1279 ist schwarz) ==")
    print("bild spalte639_dx0 | voll dx-1 dx0 min | ohne x639 dx-1 dx0 min")
    for n, ref, scan in rows:
        col = float(np.abs(ref[:, 639] - scan[:, 639]).mean())
        full = {d: sad(scan, ref, d, (0, 0, 640, 480)) for d in (-1, 0)}
        cut = {d: sad(scan, ref, d, (0, 0, 639, 480)) for d in (-1, 0)}
        print("%3d %13.4f | %.4f %.4f %+d | %.4f %.4f %+d"
              % (n, col, full[-1], full[0], min(full, key=full.get),
                 cut[-1], cut[0], min(cut, key=cut.get)))

    print()
    print("== Zerlegung: Mittel ueber alle 15 Bilder, SAD dx-1 minus SAD dx0 ==")
    bands = [
        ("oben 0..40", (0, 0, 640, 40)),
        ("unten 441..479", (0, 441, 640, 480)),
        ("links x 0..40", (0, 0, 40, 480)),
        ("rechts x 601..638", (601, 0, 639, 480)),
        ("rechts x 630..638", (630, 0, 639, 480)),
        ("nur Spalte x 639", (639, 0, 640, 480)),
        ("alles ohne x 639", (0, 0, 639, 480)),
    ]
    for name, box in bands:
        deltas = [sad(sc, rf, -1, box) - sad(sc, rf, 0, box) for n, rf, sc in rows]
        print("  %-20s %+.4f  (min %+.4f, max %+.4f)"
              % (name, float(np.mean(deltas)), min(deltas), max(deltas)))
    r74 = next(ref for n, ref, scan in rows if n == 74)
    s74 = next(scan for n, ref, scan in rows if n == 74)
    print("  Bild 74 Spalten x 630..638 dx0: %.4f, Spalte x 639 dx0: %.4f"
          % (float(np.abs(r74[:, 630:639] - s74[:, 630:639]).mean()),
             float(np.abs(r74[:, 639] - s74[:, 639]).mean())))
    print("  Bild 74 Spalte x 639 Mittel ref %.1f/%.1f/%.1f scan %.1f/%.1f/%.1f"
          % (tuple(r74[:, 639].mean(axis=0)) + tuple(s74[:, 639].mean(axis=0))))
    r66 = next(ref for n, ref, scan in rows if n == 66)
    s66 = next(scan for n, ref, scan in rows if n == 66)
    print("  Bild 66 dx-1 minus dx0 volle Flaeche: %+.4f"
          % (sad(s66, r66, -1, (0, 0, 640, 480)) - sad(s66, r66, 0, (0, 0, 640, 480))))

    print()
    print("== Differenz 71 gegen 74 und senkrechte Ausrichtung ==")
    r71, s71 = load(os.path.join(REF, "r071_raum79_cam320.ppm")), down(71, os.path.join(SCAN, "s071_raum79_cam320.ppm"))
    r74, s74 = load(os.path.join(REF, "r074_raum79_cam320.ppm")), down(74, os.path.join(SCAN, "s074_raum79_cam320.ppm"))
    d = np.abs(r74 - r71).max(2)
    for th in (8, 16, 32):
        m = d > th
        print("  ref 71/74  th %2d : %5d px = %.2f %%  bbox %s"
              % (th, int(m.sum()), 100.0 * m.mean(), bbox(m)))
    for name, a, b in (("ref", r71, r74), ("scan", s71, s74)):
        best = None
        for dy in range(-30, 31):
            aa, bb = (a[dy:], b[:480 - dy]) if dy >= 0 else (a[:dy], b[-dy:])
            v = float(np.abs(aa - bb).mean())
            if best is None or v < best[0]:
                best = (v, dy)
        v, dy = best
        aa, bb = (a[dy:], b[:480 - dy]) if dy >= 0 else (a[:dy], b[-dy:])
        dd = np.abs(aa - bb).max(2)
        m = dd > 16
        print("  %s 71/74 senkrecht dy %+d, SAD %.4f, Rest >16: %d px %.3f %% bbox %s"
              % (name, dy, v, int(m.sum()), 100.0 * m.mean(), bbox(m)))
    print("  senkrechte Verschiebung der Vorlage zwischen Bildnummern:")
    for a, b in ((71, 72), (72, 73), (73, 74), (66, 80)):
        A = load(os.path.join(REF, "r%03d_raum79_cam320.ppm" % a))
        B = load(os.path.join(REF, "r%03d_raum79_cam320.ppm" % b))
        best = None
        for dy in range(-100, 101):
            aa, bb = (A[dy:], B[:480 - dy]) if dy >= 0 else (A[:dy], B[-dy:])
            v = float(np.abs(aa - bb).mean())
            if best is None or v < best[0]:
                best = (v, dy)
        print("    %3d -> %3d  dy %+d  SAD %.4f" % (a, b, best[1], best[0]))

    print()
    print("== Objekte vor dem sauberen HD-Hintergrund (frame 71) ==")
    if os.path.exists(BG):
        bg = np.asarray(Image.open(BG).convert("RGB").resize((1280, 4088), Image.LANCZOS), dtype=np.int16)
        y8 = 140  # aus dem Luminanzvergleich r071 gegen den Hintergrund, 640er-Skala
        bgc = bg[2 * y8:2 * y8 + 960]
        s71hd = load(os.path.join(SCAN, "s071_raum79_cam320.ppm"))
        dd = np.abs(s71hd - bgc).max(2)
        m = (dd > 48).astype(np.uint8)
        try:
            import cv2
            ncc, lab, stats, cent = cv2.connectedComponentsWithStats(m, 8)
            comps = []
            for i in range(1, ncc):
                x, y, w, h, area = stats[i]
                if area >= 100:
                    comps.append((int(area), int(x), int(y), int(w), int(h)))
            comps.sort(reverse=True)
            print("  Hintergrund-Crop HD y %d, Unterschied >48: %.2f %%, Komponenten >=100 px:"
                  % (2 * y8, 100.0 * m.mean()))
            for c in comps:
                print("    area %4d  x %3d..%3d  y %3d..%3d" % (c[0], c[1], c[1] + c[3], c[2], c[2] + c[4]))
        except ImportError:
            print("  (cv2 fehlt, nur Gesamtanteil)", 100.0 * m.mean())
    else:
        print("  hd/backgrounds/0079_clifface.png nicht vorhanden")

    # Kontaktbild nur aus den Pflichtdaten: 71, 74, Differenz, Bereiche.
    out = Image.new("RGB", (1280, 250), (255, 255, 255))
    draw = ImageDraw.Draw(out)
    panels = []
    a = Image.fromarray(r71.astype(np.uint8)).resize((320, 240), Image.LANCZOS)
    b = Image.fromarray(r74.astype(np.uint8)).resize((320, 240), Image.LANCZOS)
    heat = np.clip(d.astype(np.int16) * 4, 0, 255).astype(np.uint8)
    c = Image.fromarray(heat).resize((320, 240), Image.LANCZOS)
    mark = Image.fromarray(r71.astype(np.uint8)).resize((640, 480), Image.LANCZOS)
    md = ImageDraw.Draw(mark)
    for name, box in REGIONS:
        md.rectangle(box, outline=(255, 255, 0), width=2)
        md.text((box[0] + 3, box[1] + 3), name, fill=(255, 255, 0))
    e = mark.resize((320, 240), Image.LANCZOS)
    for i, (img, label) in enumerate(((a, "ref 71"), (b, "ref 74"), (c, "|71-74| x4"), (e, "Bereiche in 71"))):
        out.paste(img, (i * 320, 10))
        draw.text((i * 320 + 4, 0), label, fill=(0, 0, 0))
    out.save(os.path.join(HERE, "uebersicht_25f.png"))
    print()
    print("Kontaktbild: reports/konform/issue25f/uebersicht_25f.png")


if __name__ == "__main__":
    main()
