#!/usr/bin/env python3
"""Issue 51o: Alle 84 Cels von Kostuem 0063 auf den #51i-Luma-Fehler pruefen.

Metrik exakt wie reports/konform/issue51i/measure_stages.py:
  Luma = 0.299*R + 0.587*G + 0.114*B
  Luma Produktion = Mittel ueber die deckenden Pixel (Alpha==255) des
    Produktions-Cels in hd/costumes/  (= luma_on_stage_opaque in #51i;
    Cel 67 -> 138,46, Cel 57 -> 136,47)
  Luma 8-Bit = Mittel ueber die deckenden Pixel (Alpha==255) der frischen
    SD-Extraktion (Raum-Palette, scripts/extract_costumes_fixed.py;
    Cel 67 -> 110,41, Cel 57 -> 109,32)
  Delta = Luma Produktion - Luma 8-Bit
Zusaetzlich (Kontrolle, wie #51i luma_on_sd_opaque): Produktions-Luma auf
der per NEAREST hochskalierten SD-Deckflaeche (delta_sd_mask).

Kantenanteil: Anteil der deckenden Produktionspixel (Alpha==255), die einen
4-Nachbarn mit Alpha < 32 haben (Bildrand zaehlt als Alpha 0).

Verdikt: Delta >= 10 Luma -> auffaellig, sonst unauffaellig.
Begruendung: In #51i liegt die maskenbewusste Kette bei -0,7 Luma gegen die
SD-Extraktion (109,70 vs 110,41), der Fehlerpfad bei +28,0 (138,46 vs 110,41).
10 Luma liegt in der gemessenen Luecke. Keine Interpolation: fehlt ein Bild,
wird der Frame als nicht_ausgewertet markiert und nicht mitgezaehlt.

Aufruf:
  /opt/data/local/comi-hd-repo/venv/bin/python \
    reports/konform/issue51o/measure_frames.py \
    --raw-dir /opt/data/cache/scratch/opencode/issue51o_fresh0063
Schreibt frames.csv und frames.json neben dieses Skript, sortiert nach Delta (absteigend).
"""
import argparse
import csv
import json
import os

import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(BASE, "..", "..", ".."))
FRAME = "LFLF_0013_AKOS_0063_aframe_%d.png"
N_FRAMES = 84
DELTA_THRESHOLD = 10.0


def luma(a):
    return 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]


def load(path):
    return np.asarray(Image.open(path).convert("RGBA"), dtype=np.float64)


def sd_mask_upscaled(raw, shape):
    h, w = shape
    m = Image.fromarray((raw[..., 3] == 255).astype(np.uint8) * 255)
    m = m.resize((w, h), Image.NEAREST)
    return np.asarray(m) == 255


def edge_fraction(alpha):
    """Anteil der Alpha==255-Pixel mit 4-Nachbar Alpha<32 (Rand = 0)."""
    opaque = alpha == 255
    n = int(opaque.sum())
    if n == 0:
        return None, 0
    padded = np.pad(alpha, 1, constant_values=0)
    low = padded < 32
    near_low = (low[:-2, 1:-1] | low[2:, 1:-1] | low[1:-1, :-2] | low[1:-1, 2:])
    cnt = int((opaque & near_low).sum())
    return cnt / n, cnt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-dir", required=True, help="frische 8-Bit-Extraktion (SD)")
    ap.add_argument("--hd-dir", default=os.path.join(REPO, "hd", "costumes"))
    ap.add_argument("--out-dir", default=BASE)
    args = ap.parse_args()

    rows = []
    for i in range(N_FRAMES):
        name = FRAME % i
        raw_path = os.path.join(args.raw_dir, name)
        prod_path = os.path.join(args.hd_dir, name)
        row = {"frame": i, "name": name}
        if not os.path.isfile(raw_path) or not os.path.isfile(prod_path):
            row.update({
                "luma_produktion": None, "luma_8bit": None, "delta": None,
                "luma_prod_sd_mask": None, "delta_sd_mask": None,
                "kantenanteil": None, "kantenpixel": None,
                "n_opaque_prod": None, "n_opaque_sd": None,
                "verdikt": "nicht_ausgewertet",
                "fehler": ("raw fehlt" if not os.path.isfile(raw_path) else "")
                          + (" prod fehlt" if not os.path.isfile(prod_path) else ""),
            })
            rows.append(row)
            continue
        raw = load(raw_path)
        prod = load(prod_path)
        sd_opaque = raw[..., 3] == 255
        prod_opaque = prod[..., 3] == 255
        if not sd_opaque.any() or not prod_opaque.any():
            row.update({
                "luma_produktion": None, "luma_8bit": None, "delta": None,
                "luma_prod_sd_mask": None, "delta_sd_mask": None,
                "kantenanteil": None, "kantenpixel": None,
                "n_opaque_prod": int(prod_opaque.sum()), "n_opaque_sd": int(sd_opaque.sum()),
                "verdikt": "nicht_ausgewertet", "fehler": "keine deckenden Pixel",
                "size_sd": [int(raw.shape[1]), int(raw.shape[0])],
                "size_prod": [int(prod.shape[1]), int(prod.shape[0])],
            })
            rows.append(row)
            continue
        l_prod = float(luma(prod)[prod_opaque].mean())
        l_sd = float(luma(raw)[sd_opaque].mean())
        mask_up = sd_mask_upscaled(raw, prod.shape[:2])
        l_prod_sd = float(luma(prod)[mask_up].mean()) if mask_up.any() else None
        edge_frac, edge_cnt = edge_fraction(prod[..., 3].astype(np.int64))
        delta = l_prod - l_sd
        row.update({
            "luma_produktion": round(l_prod, 3),
            "luma_8bit": round(l_sd, 3),
            "delta": round(delta, 3),
            "luma_prod_sd_mask": round(l_prod_sd, 3) if l_prod_sd is not None else None,
            "delta_sd_mask": round(l_prod_sd - l_sd, 3) if l_prod_sd is not None else None,
            "kantenanteil": round(edge_frac, 6) if edge_frac is not None else None,
            "kantenpixel": edge_cnt,
            "n_opaque_prod": int(prod_opaque.sum()),
            "n_opaque_sd": int(sd_opaque.sum()),
            "size_sd": [int(raw.shape[1]), int(raw.shape[0])],
            "size_prod": [int(prod.shape[1]), int(prod.shape[0])],
            "verdikt": "auffaellig" if delta >= DELTA_THRESHOLD else "unauffaellig",
            "fehler": "",
        })
        rows.append(row)

    evaluated = [r for r in rows if r["verdikt"] != "nicht_ausgewertet"]
    auff = [r for r in evaluated if r["verdikt"] == "auffaellig"]
    rows_sorted = sorted(rows, key=lambda r: (r["delta"] is None, -(r["delta"] or 0)))
    deltas = [r["delta"] for r in evaluated]
    meta = {
        "kostuem": "LFLF_0013_AKOS_0063_aframe_0..83",
        "n_frames_soll": N_FRAMES,
        "n_ausgewertet": len(evaluated),
        "n_nicht_ausgewertet": N_FRAMES - len(evaluated),
        "n_auffaellig": len(auff),
        "n_unauffaellig": len(evaluated) - len(auff),
        "delta_threshold": DELTA_THRESHOLD,
        "delta_min": min(deltas) if deltas else None,
        "delta_max": max(deltas) if deltas else None,
        "raw_dir": args.raw_dir,
        "hd_dir": args.hd_dir,
        "metrik": "Luma=0.299R+0.587G+0.114B; Produktion: Alpha==255; 8-Bit: SD Alpha==255; "
                  "Kantenanteil: deckendes Pixel mit 4-Nachbar Alpha<32 (Rand=0)",
    }
    out = {"meta": meta, "frames": rows_sorted}
    with open(os.path.join(args.out_dir, "frames.json"), "w") as f:
        json.dump(out, f, indent=2)
    cols = ["frame", "name", "luma_produktion", "luma_8bit", "delta",
            "luma_prod_sd_mask", "delta_sd_mask", "kantenanteil", "kantenpixel",
            "n_opaque_prod", "n_opaque_sd", "verdikt", "fehler"]
    with open(os.path.join(args.out_dir, "frames.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in rows_sorted:
            w.writerow([r.get(c) if r.get(c) is not None else "" for c in cols])
    print("ausgewertet:", len(evaluated), " auffällig:", len(auff),
          " delta spanne:", (min(deltas), max(deltas)) if deltas else None)
    for r in rows_sorted[:5]:
        print(" top frame", r["frame"], "delta", r["delta"], r["verdikt"])
    for r in rows_sorted[-3:]:
        print(" low frame", r["frame"], "delta", r["delta"], r["verdikt"])


if __name__ == "__main__":
    main()
