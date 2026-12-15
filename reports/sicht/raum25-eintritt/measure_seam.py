#!/usr/bin/env python3
"""Raum-25-Naht: nur r-Frames (8-Bit), Naht zwischen x=295 und x=296 (640 Breite).

Vor den Laeufen festgelegt (Briefing):
- Sprung je Zeile = Summe |RGB(x=296)-RGB(x=295)| ueber die 3 Kanaele.
- Zeilenanteil = Anteil der Zeilen mit Sprung > 75. (E4-Methode, dort auf
  1280er-Massstab Spalten 591->592: 578/960 = 0,602, Mittel 216,8; hier auf
  nativem 640er-r-Frame nachgerechnet, s. --e4.)
- Primaerwert je Lauf = Median des Zeilenanteils ueber alle r-Frames mit
  Mittel>20 (schwarze Uebergangsframes zaehlen nicht). Repraesentativer
  Frame = nicht-schwarzer Frame mit Anteil am naechsten am Median.
- Zusatz (nur Befund): Top-Nahtspalte des Repraesentativ-Frames ueber alle
  Spaltenpaare (Anteil >75), Kamerax aus cam.txt, Min/Max ueber alle Frames.

Aufruf: measure_seam.py <dumps_dir> [repr_png_out]
        measure_seam.py --e4 <8bit.png>   (E4-Validierung, nativ entpackt)
"""
import glob
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def share_at(arr, a, b):
    jump = np.abs(arr[:, b].astype(int) - arr[:, a].astype(int)).sum(axis=1)
    return float((jump > 75).mean()), float(jump.mean())


def top_col(arr):
    jumps = np.abs(np.diff(arr.astype(int), axis=1)).sum(axis=2)
    shares = (jumps > 75).mean(axis=0)
    c = int(np.argmax(shares))
    return c, float(shares[c]), float(jumps[:, c].mean())


def analyse(path, camx=None):
    im = Image.open(path).convert("RGB")
    arr = np.asarray(im)
    h, w = arr.shape[:2]
    rec = {"file": Path(path).name, "w": w, "h": h,
           "mean": round(float(arr.mean()), 2), "camx": camx}
    if w >= 297:
        s, m = share_at(arr, 295, 296)
        rec["share296"] = round(s, 6)
        rec["mean296"] = round(m, 1)
    else:
        rec["share296"] = None
    return rec, arr


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "--e4":
        arr = np.asarray(Image.open(sys.argv[2]).convert("RGB"))
        nat = arr[::2, ::2]  # linker oberer Pixel je 2x2-Block = natives 640er-Bild
        s, m = share_at(nat, 295, 296)
        rows = int(round(s * nat.shape[0]))
        print(f"E4-Validierung {sys.argv[2]}: nativ {nat.shape[1]}x{nat.shape[0]}, "
              f"Naht 295->296 Zeilen>75 = {rows}/{nat.shape[0]} share={s:.6f} mittel={m:.1f}")
        print("erwartet (E4 messung.txt): 289/480 share=0,602083 mittel=216,8")
        return

    dumps = Path(sys.argv[1])
    out_png = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    cam = {}
    cams = dumps / "cam.txt"
    if cams.exists():
        for line in cams.read_text().splitlines():
            t = line.split()
            if len(t) >= 2 and t[0].isdigit():
                cam[t[0]] = t[1]
    recs = []
    for rp in sorted(glob.glob(str(dumps / "r*.ppm"))):
        no = Path(rp).stem[1:]
        rec, arr = analyse(rp, cam.get(no))
        rec["_arr_shape"] = list(arr.shape)
        recs.append(rec)
    good = [r for r in recs if r["share296"] is not None and r["mean"] > 20]
    shares = sorted(r["share296"] for r in good)
    median = shares[len(shares) // 2] if len(shares) % 2 else (
        0.5 * (shares[len(shares) // 2 - 1] + shares[len(shares) // 2]) if shares else None)
    repr_rec = None
    if good and median is not None:
        repr_rec = min(good, key=lambda r: (abs(r["share296"] - median), r["file"]))
        arr = np.asarray(Image.open(dumps / repr_rec["file"]).convert("RGB"))
        c, cs, cm = top_col(arr)
        repr_rec["topcol_between"] = c
        repr_rec["topcol_share"] = round(cs, 6)
        repr_rec["topcol_mean"] = round(cm, 1)
        if out_png:
            Image.open(dumps / repr_rec["file"]).convert("RGB").save(out_png)
    summary = {
        "n_r": len(recs),
        "n_good_mean_gt20_with_share296": len(good),
        "sizes": sorted({f'{r["w"]}x{r["h"]}' for r in recs}),
        "median_share296": (round(median, 6) if median is not None else None),
        "min_share296": (min(shares) if shares else None),
        "max_share296": (max(shares) if shares else None),
        "repr": {k: v for k, v in (repr_rec or {}).items() if not k.startswith("_")},
        "frames": [{k: v for k, v in r.items() if not k.startswith("_")} for r in recs],
    }
    print(json.dumps(summary, indent=1))
    print(f"MEDIAN share296={summary['median_share296']} n_good={len(good)}/{len(recs)} "
          f"repr={summary['repr'].get('file')} mean={summary['repr'].get('mean')} "
          f"camx={summary['repr'].get('camx')} topcol={summary['repr'].get('topcol_between')} "
          f"topshare={summary['repr'].get('topcol_share')}")


if __name__ == "__main__":
    main()
