#!/usr/bin/env python3
"""Misst Flimmern und Streifen-Versatz aus einer h/r-Bildfolge.

Aufruf: python3 harness/seq_metrics.py <run-ordner>

Liest h*.ppm/r*.ppm direkt aus <run-ordner> oder aus <run-ordner>/seq und
schreibt <run-ordner>/seq_metrics.csv und seq_metrics.json.

Flicker: Pixel, die sich zwischen h[i-1] und h[i] um mehr als 25 in einem
Kanal aendern, waehrend r[i-1] und r[i] an derselben Stelle gleich sind.
Die HD-Folge wird wie in harness/dumps.py (scale_to) auf die 640er-Breite
heruntergenommen und links auf die r-Breite zugeschnitten.

Streifen: je horizontale Gruppe von 16 Zeilen wird der beste dx gegen r
gesucht, mit demselben luma-Mittelabstand und Suchraster wie in
harness/shift_probe.py (dx in -24..24, Schritt 2, mindestens halbe Breite
Ueberlappung).
"""
import csv
import glob
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dumps import load_ppm  # noqa: E402

STRIP_H = 16
MAX_DX = 24


def lum(img):
    return img[..., :3].astype(np.int16).mean(axis=2)


def hd_to_ref(img, ref_w, ref_h):
    """HD-Bild auf Referenzbreite bringen (ganzzahliger Faktor wie scale_to)."""
    f = img.shape[1] // 640
    if f > 1 and img.shape[1] == 640 * f and img.shape[0] == 480 * f:
        out = img[::f, ::f]
    else:
        out = img
    if out.shape[0] != ref_h:
        raise ValueError("HD-Hoehe %d passt nicht zu r-Hoehe %d" % (out.shape[0], ref_h))
    if out.shape[1] < ref_w:
        raise ValueError("HD-Breite %d kleiner als r-Breite %d" % (out.shape[1], ref_w))
    return out[:, :ref_w]


def best_strip_dx(ref_strip, hd_strip):
    a = lum(ref_strip)
    b = lum(hd_strip)
    h, w = a.shape
    beste = (1e9, 0)
    for dx in range(-MAX_DX, MAX_DX + 1, 2):
        x0, x1 = max(0, dx), min(w, w + dx)
        y0, y1 = max(0, 0), min(h, h)
        if x1 - x0 < w // 2:
            continue
        d = np.abs(a[y0:y1, x0:x1] - b[y0 - 0:y1 - 0, x0 - dx:x1 - dx])
        m = float(d.mean())
        if m < beste[0]:
            beste = (m, dx)
    return beste[1]


def find_dir(run_dir):
    if glob.glob(os.path.join(run_dir, "h*.ppm")):
        return run_dir
    seq = os.path.join(run_dir, "seq")
    if glob.glob(os.path.join(seq, "h*.ppm")):
        return seq
    raise SystemExit("keine h*.ppm in %s oder %s/seq" % (run_dir, run_dir))


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Aufruf: seq_metrics.py <run-ordner>")
    run_dir = os.path.abspath(sys.argv[1])
    src = find_dir(run_dir)
    hp = sorted(glob.glob(os.path.join(src, "h*.ppm")))
    rp = sorted(glob.glob(os.path.join(src, "r*.ppm")))
    if not hp or len(hp) != len(rp):
        raise SystemExit("h/r-Folge unvollstaendig: %d h, %d r" % (len(hp), len(rp)))

    frames = []
    prev_h = prev_r = None
    strip_dx_frames = []
    for i, (hpath, rpath) in enumerate(zip(hp, rp)):
        r_full = load_ppm(rpath)
        rh, rw = r_full.shape[0], r_full.shape[1]
        h_img = hd_to_ref(load_ppm(hpath), rw, rh)

        strips = []
        for y in range(0, rh, STRIP_H):
            y1 = min(rh, y + STRIP_H)
            if y1 - y <= 0:
                continue
            strips.append(best_strip_dx(r_full[y:y1], h_img[y:y1]))
        strip_dx_frames.append(strips)
        strip_std = float(np.std(strips)) if strips else 0.0

        flicker = 0
        if prev_h is not None:
            w = min(rw, prev_r.shape[1])
            same_r = (r_full[:, :w] == prev_r[:, :w]).all(axis=2)
            delta = np.abs(h_img[:, :w].astype(np.int16) - prev_h[:, :w].astype(np.int16)).max(axis=2)
            flicker = int(((delta > 25) & same_r).sum())

        frames.append({
            "index": i,
            "h": os.path.basename(hpath),
            "r": os.path.basename(rpath),
            "flicker_px": flicker,
            "strip_dx": strips,
            "strip_dx_std": round(strip_std, 4),
        })
        prev_h, prev_r = h_img, r_full

    vals = [f["flicker_px"] for f in frames]
    nstrips = len(strip_dx_frames[0]) if strip_dx_frames else 0
    per_strip_median = []
    per_strip_std = []
    for s in range(nstrips):
        col = [fd[s] for fd in strip_dx_frames if s < len(fd)]
        per_strip_median.append(int(np.median(col)) if col else 0)
        per_strip_std.append(round(float(np.std(col)), 4) if col else 0.0)

    summary = {
        "source": src,
        "frames": len(frames),
        "strip_height": STRIP_H,
        "strips": nstrips,
        "flicker_px_sum": int(sum(vals)),
        "flicker_px_max": int(max(vals)) if vals else 0,
        "strip_dx_vector_median": per_strip_median,
        "strip_dx_vector_std": per_strip_std,
        "strip_dx_vector_spread": round(float(np.std(per_strip_median)), 4),
    }

    csv_path = os.path.join(run_dir, "seq_metrics.csv")
    with open(csv_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["index", "h", "r", "flicker_px", "strip_dx_std", "strip_dx"])
        for fr in frames:
            w.writerow([fr["index"], fr["h"], fr["r"], fr["flicker_px"],
                        "%.4f" % fr["strip_dx_std"],
                        " ".join(str(v) for v in fr["strip_dx"])])

    json_path = os.path.join(run_dir, "seq_metrics.json")
    with open(json_path, "w") as f:
        json.dump({"summary": summary, "frames": frames}, f, indent=2, sort_keys=True)
        f.write("\n")

    print("frames=%d flicker_sum=%d flicker_max=%d strips=%d strip_dx_median=%s spread=%.2f" % (
        summary["frames"], summary["flicker_px_sum"], summary["flicker_px_max"],
        summary["strips"], summary["strip_dx_vector_median"], summary["strip_dx_vector_spread"]))


if __name__ == "__main__":
    main()
