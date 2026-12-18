#!/usr/bin/env python3
"""Wertet eine Bildfolge aus h-/r-Dumps aus: Flimmern und Streifenversatz.

Aufruf: python3 harness/bildfolge.py <ordner> [--csv <pfad>] [--json <pfad>]
       [--max-versatz N]

<ordner> enthaelt h*.ppm/r*.ppm; alternativ wird <ordner>/seq genommen. Zu jedem
Frame (h/r gleicher Nummer) werden Flimmer-Mass und bester Versatz je horizontalem
Streifen bestimmt. --json schreibt zusaetzlich die Frame-Liste (index, flimmer_px,
flimmer_share, versatz_dx, versatz_dy, versatz_uneinheitlich, strip_dx,
strip_dx_std, h, r, md5_h, md5_r) samt Zusammenfassung. seq_metrics.py ist ein
duenner Wrapper um werte_aus und nutzt dieselbe Rechnung.

Flimmern: Pixel, an denen das 8-Bit-Bild r zwischen Frame i-1 und i unveraendert
bleibt, das HD-Bild h dort aber in der Luma um mehr als SCHWELLE=25 wechselt.
Verglichen wird nur das gueltige Fenster (gemeinsame Breite beider r-Bilder,
Hoehe aus r; vgl. reports/konform/issue60/messung_60wechsel.py). flimmer_share ist
flimmer_px geteilt durch die Zahl der so verglichenen Pixel (Anteil 0..1).
Frame 0 hat keinen Vorgaenger und steht mit flimmer_px=0 in der Ausgabe.

Streifenversatz: Das HD-Bild wird wie in harness/dumps.py (scale_to) ganzzahlig
auf die 8-Bit-Hoehe heruntergenommen und links auf die r-Breite beschnitten. Die
Hoehe wird in bis zu 16 horizontale Streifen geteilt (mindestens 4 Zeilen je
Streifen, bei 480 Zeilen also 16 Streifen zu 30 Zeilen). Je Streifen wird der
beste Versatz (dx, dy) gegen r mit demselben Luma-Mittelabstand und Suchraster wie
in harness/shift_probe.py gesucht: dx/dy in -max-versatz..max-versatz in
Zweierschritten, mindestens halbe Ueberlappung. versatz_dx/versatz_dy sind der
Median ueber die Streifen; versatz_uneinheitlich ist true, wenn nicht alle
Streifen denselben besten Versatz haben.

Fehlende h- oder r-Dateien werden gezaehlt und einzeln genannt, nicht still
uebersprungen.
"""
import argparse
import csv
import glob
import hashlib
import json
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dumps import DumpError, load_ppm, scale_to  # noqa: E402
from shift_probe import lum  # noqa: E402

SCHWELLE = 25
STREIFEN = 16
MIN_STRF_H = 4
MAX_VERSATZ = 24
SCHRITT = 2

SPALTE = [
    "idx", "frame", "flimmer_px", "flimmer_share",
    "versatz_dx", "versatz_dy", "versatz_uneinheitlich",
    "strip_dx", "strip_dx_std", "md5_h", "md5_r",
]


def finde_ordner(pfad):
    pfad = os.path.abspath(pfad)
    if glob.glob(os.path.join(pfad, "h*.ppm")):
        return pfad
    seq = os.path.join(pfad, "seq")
    if glob.glob(os.path.join(seq, "h*.ppm")):
        return seq
    raise SystemExit("keine h*.ppm in %s oder %s/seq" % (pfad, pfad))


def dateien(pfad, praefix):
    """Nummer -> Pfad fuer <praefix><nummer>.ppm."""
    muster = re.compile(r"^%s(\d+)\.ppm$" % praefix)
    out = {}
    for p in glob.glob(os.path.join(pfad, praefix + "*.ppm")):
        m = muster.match(os.path.basename(p))
        if m:
            out[int(m.group(1))] = p
    return out


def md5(pfad):
    h = hashlib.md5()
    with open(pfad, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def hd_zu_ref(hd, ref_w, ref_h):
    """HD-Bild per dumps.scale_to auf r-Hoehe bringen und links auf r-Breite schneiden."""
    if hd.shape[0] % ref_h:
        raise ValueError("HD-Hoehe %d ist kein Vielfaches von r-Hoehe %d"
                         % (hd.shape[0], ref_h))
    f = hd.shape[0] // ref_h
    if f < 1 or hd.shape[1] % f:
        raise ValueError("HD-Breite %d passt nicht zum Faktor %d" % (hd.shape[1], f))
    breit = hd.shape[1] // f
    out = scale_to(hd, breit, ref_h)
    if out.shape[0] != ref_h or out.shape[1] != breit:
        raise ValueError("scale_to liefert %s statt (%d, %d)"
                         % (out.shape, ref_h, breit))
    if out.shape[1] < ref_w:
        raise ValueError("HD-Breite %d kleiner als r-Breite %d" % (out.shape[1], ref_w))
    return out[:, :ref_w]


def streifen_grenzen(ref_h):
    n = min(STREIFEN, max(1, ref_h // MIN_STRF_H))
    return [(s * ref_h // n, (s + 1) * ref_h // n) for s in range(n)]


def bester_streifen_versatz(ref_streifen, hd_streifen, maxv):
    """Wie shift_probe: Luma-Mittelabstand, Raster -maxv..maxv, Schritt 2."""
    a = lum(ref_streifen)
    b = lum(hd_streifen)
    h, w = a.shape
    beste = (float("inf"), 0, 0)
    for dy in range(-maxv, maxv + 1, SCHRITT):
        for dx in range(-maxv, maxv + 1, SCHRITT):
            y0, y1 = max(0, dy), min(h, h + dy)
            x0, x1 = max(0, dx), min(w, w + dx)
            if y1 - y0 <= 0 or x1 - x0 <= 0:
                continue
            if y1 - y0 < h // 2 or x1 - x0 < w // 2:
                continue
            d = np.abs(a[y0:y1, x0:x1] - b[y0 - dy:y1 - dy, x0 - dx:x1 - dx])
            m = float(d.mean())
            gleich = abs(m - beste[0]) <= 1e-12
            if m < beste[0] - 1e-12 or (gleich and abs(dx) + abs(dy) < abs(beste[1]) + abs(beste[2])):
                beste = (m, dx, dy)
    return beste[1], beste[2]


def lade_frame_nummern(pfad):
    frames = {}
    fp = os.path.join(pfad, "frames.txt")
    if not os.path.exists(fp):
        return frames
    with open(fp, encoding="utf-8", errors="replace") as f:
        for zeile in f:
            teile = zeile.split()
            if len(teile) < 2 or not teile[0].isdigit():
                continue
            for t in teile:
                if t.startswith("frame="):
                    try:
                        frames[int(teile[0])] = int(t.split("=", 1)[1])
                    except ValueError:
                        pass
                    break
    return frames


def mittel_median(werte):
    if not werte:
        return 0
    return int(round(float(np.median(werte))))


def werte_aus(pfad, maxv, csv_pfad, json_pfad=None):
    src = finde_ordner(pfad)
    hd_dateien = dateien(src, "h")
    r_dateien = dateien(src, "r")
    frames = lade_frame_nummern(src)

    nummern = sorted(set(hd_dateien) | set(r_dateien) | set(frames))
    fehlend = []
    for n in nummern:
        if n not in hd_dateien or n not in r_dateien:
            teile = []
            if n not in hd_dateien:
                teile.append("h%05d.ppm" % n)
            if n not in r_dateien:
                teile.append("r%05d.ppm" % n)
            fehlend.append((n, ", ".join(teile)))

    print("ordner=%s paare=%d fehlende_paare=%d"
          % (src, len(nummern) - len(fehlend), len(fehlend)), flush=True)
    for n, namen in fehlend:
        print("  fehlend idx=%05d: %s" % (n, namen), flush=True)

    zeilen = []
    json_frames = []
    prev_h = prev_r = None
    for n in nummern:
        if n not in hd_dateien or n not in r_dateien:
            continue
        h_p, r_p = hd_dateien[n], r_dateien[n]
        try:
            r_bild = load_ppm(r_p)
            h_bild = load_ppm(h_p)
            ref_h, ref_w = r_bild.shape[0], r_bild.shape[1]
            h_ref = hd_zu_ref(h_bild, ref_w, ref_h)
        except (DumpError, ValueError) as exc:
            print("  unlesbar idx=%05d: %s" % (n, exc), flush=True)
            continue

        flimmer_px = 0
        flimmer_share = 0.0
        if prev_h is not None:
            hh = min(ref_h, prev_r.shape[0])
            ww = min(ref_w, prev_r.shape[1])
            same_r = (r_bild[:hh, :ww] == prev_r[:hh, :ww]).all(axis=2)
            delta = np.abs(lum(h_ref[:hh, :ww]) - lum(prev_h[:hh, :ww]))
            flimmer_px = int(((delta > SCHWELLE) & same_r).sum())
            flimmer_share = flimmer_px / float(hh * ww) if hh * ww else 0.0

        versatz = []
        for y0, y1 in streifen_grenzen(ref_h):
            versatz.append(bester_streifen_versatz(
                r_bild[y0:y1], h_ref[y0:y1], maxv))
        dxs = [v[0] for v in versatz]
        dys = [v[1] for v in versatz]
        dx = mittel_median(dxs)
        dy = mittel_median(dys)
        uneinheitlich = len(set(versatz)) > 1
        strip_dx_std = round(float(np.std(dxs)), 4) if dxs else 0.0

        zeile = {
            "idx": "%05d" % n,
            "frame": frames.get(n, n),
            "flimmer_px": flimmer_px,
            "flimmer_share": "%.6f" % flimmer_share,
            "versatz_dx": dx,
            "versatz_dy": dy,
            "versatz_uneinheitlich": "true" if uneinheitlich else "false",
            "strip_dx": " ".join(str(v) for v in dxs),
            "strip_dx_std": "%.4f" % strip_dx_std,
            "md5_h": md5(h_p),
            "md5_r": md5(r_p),
        }
        zeilen.append(zeile)
        json_frames.append({
            "index": n,
            "frame": frames.get(n, n),
            "flimmer_px": flimmer_px,
            "flimmer_share": flimmer_share,
            "versatz_dx": dx,
            "versatz_dy": dy,
            "versatz_uneinheitlich": uneinheitlich,
            "strip_dx": dxs,
            "strip_dx_std": strip_dx_std,
            "h": os.path.basename(h_p),
            "r": os.path.basename(r_p),
            "md5_h": zeile["md5_h"],
            "md5_r": zeile["md5_r"],
        })
        print("%s %d %d %s %d %d %s %s %s" % (
            zeile["idx"], zeile["frame"], flimmer_px, zeile["flimmer_share"],
            dx, dy, zeile["versatz_uneinheitlich"],
            zeile["md5_h"], zeile["md5_r"]), flush=True)

        prev_h, prev_r = h_ref, r_bild

    if csv_pfad:
        ordner = os.path.dirname(os.path.abspath(csv_pfad))
        if ordner:
            os.makedirs(ordner, exist_ok=True)
        with open(csv_pfad, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=SPALTE)
            w.writeheader()
            for z in zeilen:
                w.writerow(z)

    if json_pfad:
        vals = [f["flimmer_px"] for f in json_frames]
        nstrips = len(json_frames[0]["strip_dx"]) if json_frames else 0
        per_strip_median = []
        per_strip_std = []
        for s in range(nstrips):
            col = [f["strip_dx"][s] for f in json_frames if s < len(f["strip_dx"])]
            per_strip_median.append(int(np.median(col)) if col else 0)
            per_strip_std.append(round(float(np.std(col)), 4) if col else 0.0)
        summary = {
            "source": src,
            "frames": len(json_frames),
            "strips": nstrips,
            "flimmer_px_sum": int(sum(vals)),
            "flimmer_px_max": int(max(vals)) if vals else 0,
            "strip_dx_vector_median": per_strip_median,
            "strip_dx_vector_std": per_strip_std,
            "strip_dx_vector_spread": (round(float(np.std(per_strip_median)), 4)
                                       if per_strip_median else 0.0),
        }
        ordner = os.path.dirname(os.path.abspath(json_pfad))
        if ordner:
            os.makedirs(ordner, exist_ok=True)
        with open(json_pfad, "w") as f:
            json.dump({"summary": summary, "frames": json_frames}, f, indent=2, sort_keys=True)
            f.write("\n")
    return zeilen, fehlend


def main():
    p = argparse.ArgumentParser(description="Flimmern und Streifenversatz einer Bildfolge messen")
    p.add_argument("ordner")
    p.add_argument("--csv", dest="csv_pfad")
    p.add_argument("--json", dest="json_pfad")
    p.add_argument("--max-versatz", type=int, default=MAX_VERSATZ)
    a = p.parse_args()
    if a.max_versatz < 0:
        raise SystemExit("--max-versatz darf nicht negativ sein")
    werte_aus(a.ordner, a.max_versatz, a.csv_pfad, a.json_pfad)


if __name__ == "__main__":
    main()
