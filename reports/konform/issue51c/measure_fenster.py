#!/usr/bin/env python3
# Issue 51c (Schlussmessung 51): Fenster-Luma HD vs. 8-Bit im frischen
# Raum-13-Dump des heutigen Produktionspacks. Methode und Geometrie
# unveraendert aus issue51p/measure_fenster.py (Luma 0.299R+0.587G+0.114B,
# Fenster HD x[608,736) y[455,591), 8-Bit flaechengewichtet).
#
# Aufruf (Lane-Wurzel):
#   python3 reports/konform/issue51c/measure_fenster.py \
#     --dumpdir <dumps> --log <hd_state.log> --out <fenster.csv>
# -> fenster.csv (nach Differenz aufsteigend sortiert) plus Kennzahlen.
#
# Geometrie (gemessen, nicht geraten; Groessen werden unten aus den
# PPM-Headern geprueft):
#   h-Dump 1280x960, r-Dump 640x480 -> Faktor exakt 2 in beiden Achsen.
#   Fenster aus BEFUND_51h (dort als 128x136 im 1280x960-Dump umgesetzt,
#   halboffen): HD x [608,736), y [455,591).
#   Im 8-Bit-Bild ist dieselbe Flaeche kontinuierlich
#     x [304,368), y [227.5,295.5)
#   (608/2=304, 736/2=368 ganzzahlig; 455/2=227.5, 591/2=295.5 nicht).
#   Ein ganzzahliges r-Rechteck kann diese Flaeche daher nicht exakt
#   treffen. Primaer wird das r-Mittel flaechengewichtet ueber exakt
#   dieses kontinuierliche Rechteck gebildet (Randzeilen 227 und 295
#   mit Gewicht 0.5, Zeilen 228..294 mit Gewicht 1, Spalten 304..367
#   mit Gewicht 1; Gewichtssumme = 64*68). Zusaetzlich werden zwei
#   ganzzahlige r-Rechtecke als Empfindlichkeit mitgefuehrt:
#   abdeckend y [227,296) (69 Zeilen) und innen y [228,295) (67 Zeilen),
#   jeweils x [304,368). Die Abweichung der Differenzen wird unten
#   ausgegeben und ist klein gegen die gemeldete Differenz.
#
# Zuordnung Dump -> Log-F (inhaltlich, nicht frames.txt-Nummer):
#   In renderHDComposite wird die DRAW-Zeile mit _hdFrameCount vor dem
#   Inkrement geschrieben (gfx.cpp:4478 hdPrintf; Prefix aus
#   _hdFrameCount, gfx.cpp:6122), dann _hdFrameCount++ (gfx.cpp:5627),
#   erst danach der Dump geschrieben (gfx.cpp:5829 hdSeqNo<200,
#   :5897 frames.txt mit dem inkrementierten Wert). frames.txt meldet
#   fuer Dump 0 "frame=1 arm=0": Der Inhalt von Dump d gehoert zur
#   Log-Zeile F=d (wie in BEFUND_51f/51h fuer denselben Treiber belegt).
#   Gegenprobe im Skript: Die Bildfolge ist byte-identisch periodisch
#   mit Periode 48 Dumps (Log-Cel-Folge ebenfalls Periode 48 Frames),
#   also Schritt 1 Dump = 1 Log-Frame; nur die ersten 200 Log-Frames
#   haben Dumps (hdSeqNo<200), F>=200 ist aus den Dumps nicht messbar.
#
# Luma wie in BEFUND_51h/51o: 0.299*R + 0.587*G + 0.114*B.

import argparse
import csv
import hashlib
import os
import re
import statistics
import sys

import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
LANE = os.path.normpath(os.path.join(BASE, "..", "..", ".."))
DUMPS = os.path.join(BASE, "dumps")
ALT_DUMPS = os.path.normpath(os.path.join(BASE, "..", "issue51f", "dumps"))
LOG = os.path.join(LANE, "run", "hd_state.log")
OUT_CSV = os.path.join(BASE, "fenster.csv")

HD_SIZE = (1280, 960)
R_SIZE = (640, 480)
HD_RECT = (608, 455, 736, 591)  # x0, y0, x1, y1, halboffen, im h-Dump


def luma(rgb):
    return 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]


def load_luma(path, expect_size):
    with Image.open(path) as im:
        if im.size != expect_size:
            raise AssertionError(f"{path}: Groesse {im.size} != {expect_size}")
        return luma(np.asarray(im.convert("RGB"), dtype=np.float64))


def weighted_mean(img, x0, y0, x1, y1):
    """Mittel ueber kontinuierliches Rechteck [x0,x1)x[y0,y1) mit
    Flaechen-Ueberlappungsgewichten (Pixel = Einheitsquadrat)."""
    total = 0.0
    wsum = 0.0
    for yy in range(int(np.floor(y0)), int(np.ceil(y1))):
        oy = min(y1, yy + 1) - max(y0, yy)
        if oy <= 0:
            continue
        for xx in range(int(np.floor(x0)), int(np.ceil(x1))):
            ox = min(x1, xx + 1) - max(x0, xx)
            if ox <= 0:
                continue
            w = ox * oy
            total += w * img[yy, xx]
            wsum += w
    return total / wsum, wsum


def fenster_werte(dumpdir, idx):
    """Fenster-Lumen fuer ein h/r-Paar. Gibt (hd, r_gewichtet,
    r_abdeckend, r_innen) zurueck."""
    hd = load_luma(os.path.join(dumpdir, f"h{idx:05d}.ppm"), HD_SIZE)
    r = load_luma(os.path.join(dumpdir, f"r{idx:05d}.ppm"), R_SIZE)
    x0, y0, x1, y1 = HD_RECT
    l_hd = float(hd[y0:y1, x0:x1].mean())
    # Faktor aus den geprueften Bildgroessen: 1280/640 = 960/480 = 2.
    fx = HD_SIZE[0] / R_SIZE[0]
    fy = HD_SIZE[1] / R_SIZE[1]
    assert fx == fy == 2.0
    rx0, ry0, rx1, ry1 = x0 / fx, y0 / fy, x1 / fx, y1 / fy
    l_r_w, wsum = weighted_mean(r, rx0, ry0, rx1, ry1)
    assert abs(wsum - (rx1 - rx0) * (ry1 - ry0)) < 1e-9, wsum
    # Ganzzahlige Empfindlichkeits-Rechtecke (x ist exakt teilbar).
    ix0, ix1 = int(rx0), int(rx1)
    l_r_cover = float(r[int(np.floor(ry0)):int(np.ceil(ry1)), ix0:ix1].mean())
    l_r_inner = float(r[int(np.ceil(ry0)):int(np.floor(ry1)), ix0:ix1].mean())
    return l_hd, float(l_r_w), l_r_cover, l_r_inner


def parse_draw0063():
    rx = re.compile(
        r"^F=(\d+) DRAW kostuem actor=17 costume=0063 cel=(\d+) "
        r"hd=\((-?\d+),(-?\d+)\) 8bit=\((-?\d+),(-?\d+)\) blit=(\d+)x(\d+)")
    out = {}
    counts = {}
    for line in open(LOG, errors="replace"):
        m = rx.search(line)
        if not m:
            continue
        f = int(m.group(1))
        counts[f] = counts.get(f, 0) + 1
        out[f] = {"cel": int(m.group(2)), "blit": f"{m.group(7)}x{m.group(8)}"}
    return out, counts


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as fp:
        h.update(fp.read())
    return h.hexdigest()


def main():
    global DUMPS, LOG, OUT_CSV
    ap = argparse.ArgumentParser()
    ap.add_argument("--dumpdir", default=None)
    ap.add_argument("--log", default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    if args.dumpdir: DUMPS = args.dumpdir
    if args.log: LOG = args.log
    if args.out: OUT_CSV = args.out
    # --- Datenpruefung: Paare, cam.txt, frames.txt ---
    h_files = sorted(f for f in os.listdir(DUMPS) if re.fullmatch(r"h\d{5}\.ppm", f))
    r_files = sorted(f for f in os.listdir(DUMPS) if re.fullmatch(r"r\d{5}\.ppm", f))
    N = len(h_files)
    assert N >= 60 and len(r_files) == N, (N, len(r_files))
    assert [f[1:] for f in h_files] == [f[1:] for f in r_files]
    cam = open(os.path.join(DUMPS, "cam.txt")).read().splitlines()
    assert len(cam) == N
    for ln in cam:
        p = ln.split()
        assert p[1] == "0" and p[2] == "0" and p[3] == "640" and p[4] == "480", ln
    frames = open(os.path.join(DUMPS, "frames.txt")).read().splitlines()
    assert len(frames) == N
    for i, ln in enumerate(frames):
        m = re.fullmatch(r"(\d{5}) frame=(\d+) arm=(\d+) t=(-?\d+)", ln)
        assert m and int(m.group(1)) == i and int(m.group(2)) == i + 1 \
            and int(m.group(3)) == 0, ln

    draw, counts = parse_draw0063()
    # Genau eine DRAW-Zeile (Actor 17, Kostuem 0063) je Log-Frame 0..N-1.
    assert set(draw) == set(range(N)) and all(v == 1 for v in counts.values()), \
        (min(counts), max(counts), len(counts))
    # Log-Cel-Folge: Periode 48, soweit N reicht.
    assert all(draw[f]["cel"] == draw[f + 48]["cel"] for f in range(N - 48))

    # --- Messung je Paar: Dump d <-> Log-F=d (s. Kopfkommentar) ---
    rows = []
    for idx in range(N):
        l_hd, l_r_w, l_r_cov, l_r_in = fenster_werte(DUMPS, idx)
        d = draw[idx]  # F = idx
        rows.append({
            "index": idx,
            "h_ppm": f"h{idx:05d}.ppm",
            "r_ppm": f"r{idx:05d}.ppm",
            "log_f": idx,
            "cel_0063": d["cel"],
            "blit_0063": d["blit"],
            "luma_hd": l_hd,
            "luma_r_gewicht": l_r_w,
            "luma_r_abdeckend": l_r_cov,
            "luma_r_innen": l_r_in,
            "differenz": l_hd - l_r_w,
            "differenz_abdeckend": l_hd - l_r_cov,
            "differenz_innen": l_hd - l_r_in,
        })

    rows_sorted = sorted(rows, key=lambda r: r["differenz"])
    fields = ["index", "h_ppm", "r_ppm", "log_f", "cel_0063", "blit_0063",
              "luma_hd", "luma_r_gewicht", "luma_r_abdeckend", "luma_r_innen",
              "differenz", "differenz_abdeckend", "differenz_innen"]
    with open(OUT_CSV, "w", newline="") as fp:
        w = csv.writer(fp)
        w.writerow(fields)
        for r in rows_sorted:
            w.writerow([r["index"], r["h_ppm"], r["r_ppm"], r["log_f"],
                        r["cel_0063"], r["blit_0063"],
                        f'{r["luma_hd"]:.6f}', f'{r["luma_r_gewicht"]:.6f}',
                        f'{r["luma_r_abdeckend"]:.6f}', f'{r["luma_r_innen"]:.6f}',
                        f'{r["differenz"]:.6f}', f'{r["differenz_abdeckend"]:.6f}',
                        f'{r["differenz_innen"]:.6f}'])

    # --- Periodizitaet der Dump-Dateien (Schritt-1-Gegenprobe) ---
    hh = [md5(os.path.join(DUMPS, f)) for f in h_files]
    rr = [md5(os.path.join(DUMPS, f)) for f in r_files]
    per48_h = sum(hh[i] == hh[i + 48] for i in range(N - 48))
    per48_r = sum(rr[i] == rr[i + 48] for i in range(N - 48))
    per24_h = sum(hh[i] == hh[i + 24] for i in range(N - 24))

    # --- Kennzahlen ---
    diffs = [r["differenz"] for r in rows]
    print(f"fenster.csv geschrieben: {OUT_CSV}")
    print(f"Paare: n={len(rows)} (h={len(h_files)}, r={len(r_files)}), "
          f"cam alle 0 0 640x480, frames.txt dump d -> frame=d+1 arm=0")
    print(f"Rechtecke: HD x[608,736) y[455,591) (128x136); "
          f"8-Bit gewichtet x[304,368) y[227.5,295.5) "
          f"(effektiv 64x68, Gewichtssumme {64*68})")
    print(f"Periodizitaet: h byte-identisch +48: {per48_h}/{N-48}, "
          f"r byte-identisch +48: {per48_r}/{N-48}, h byte-identisch +24: {per24_h}/{N-24}")
    print(f"Differenz HD-r (gewichtet): min={min(diffs):.3f} "
          f"max={max(diffs):.3f} median={statistics.median(diffs):.3f} "
          f"|diff|>25: {sum(abs(d) > 25 for d in diffs)}")
    dmin = min(rows, key=lambda r: r["differenz"])
    dmax = max(rows, key=lambda r: r["differenz"])
    print(f"  min bei index={dmin['index']} cel={dmin['cel_0063']}, "
          f"max bei index={dmax['index']} cel={dmax['cel_0063']}")
    sens_cov = max(abs(r["differenz"] - r["differenz_abdeckend"]) for r in rows)
    sens_in = max(abs(r["differenz"] - r["differenz_innen"]) for r in rows)
    print(f"Empfindlichkeit: |diff_gewichtet-diff_abdeckend69| max={sens_cov:.3f}, "
          f"|diff_gewichtet-diff_innen67| max={sens_in:.3f}")

    for cel in (67, 57, 19):
        sel = [r for r in rows if r["cel_0063"] == cel]
        idxs = [r["index"] for r in sel]
        print(f"Cel {cel}: n={len(sel)} Dump-Indizes={idxs}")
        for r in sel:
            print(f"  idx={r['index']} logF={r['log_f']} blit={r['blit_0063']} "
                  f"luma_hd={r['luma_hd']:.3f} luma_r={r['luma_r_gewicht']:.3f} "
                  f"diff={r['differenz']:.3f}")

    # Zeitliche HD-Fenster-Spruenge an denselben Uebergaengen wie in
    # BEFUND_51f (67->19 bei Dump 5->6, 19->57 bei Dump 8->9; im
    # 48er-Zyklus identisch wiederholt).
    print(f"HD-Fenster-Uebergang idx5->6 (cel67->19): "
          f"{rows[6]['luma_hd'] - rows[5]['luma_hd']:+.3f}")
    print(f"HD-Fenster-Uebergang idx8->9 (cel19->57): "
          f"{rows[9]['luma_hd'] - rows[8]['luma_hd']:+.3f}")

    # --- Gleiche Methode auf den 51f-Dumps (nur Lesezugriff), Indizes
    #     5/6/9 = Cel 67/19/57 aus BEFUND_51h. Zum direkten Vergleich
    #     derselben Fenster-Metrik alt vs. heute. ---
    if os.path.isdir(ALT_DUMPS):
        print(f"Altvergleich issue51f/dumps (dieselbe Methode):")
        for idx, lab in ((5, "cel67"), (6, "cel19"), (9, "cel57")):
            l_hd, l_r_w, _, _ = fenster_werte(ALT_DUMPS, idx)
            print(f"  alt idx={idx} {lab}: luma_hd={l_hd:.3f} "
                  f"luma_r={l_r_w:.3f} diff={l_hd - l_r_w:.3f}")
    else:
        print(f"Altvergleich uebersprungen: {ALT_DUMPS} nicht vorhanden")
    # Vorher-Werte derselben Methode aus dem committeten 51p-Ergebnis.
    p51 = os.path.normpath(os.path.join(BASE, "..", "issue51p", "fenster.csv"))
    if os.path.exists(p51):
        with open(p51) as fp:
            old = list(csv.DictReader(fp))
        oldcel = {int(r["cel_0063"]): float(r["differenz"]) for r in old}
        print(f"Vorher 51p (200 Paare): 67={oldcel.get(67):.3f}, "
              f"57={oldcel.get(57):.3f}, 19={oldcel.get(19):.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
