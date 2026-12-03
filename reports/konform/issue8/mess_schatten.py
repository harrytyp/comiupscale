#!/usr/bin/env python3
"""Issue 8: Schatten unter Guybrush in Raum 44 messen.

Vergleicht den HD-Komposit (run_head, HEAD/#29-Fix) mit dem alten Verhalten
(run_head_old, HD_NO_SHADOWBLEND=1), mit der 8-Bit-Vorlage und mit dem
HD-Hintergrund ohne Akteur (hd/backgrounds/0044_armsdlr.png).

Schattenfenster (aus BEFUND_29, 8-Bit-Koordinaten x 295..331, y 284..311):
  HD-Komposit h*.ppm: x 590..662, y 568..622 (Faktor 2 gegen 8 Bit)
  Boden ohne Schatten: gleiches x, y 624..679 (direkt unter dem Schatten)
  HD-Hintergrund: HD-Pixel (hx,hy) <-> bg (2*hx+184, 2*hy)
    (184 = 46*4; sdX=46 aus cam.txt, HD-Background ist 4x Raumauflösung)

Aufruf:
  cd /opt/data/worktrees/comi-b
  /opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue8/mess_schatten.py
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

BASE = Path(__file__).resolve().parent
NEW = BASE / "run_head" / "dumps"
OLD = BASE / "run_head_old" / "dumps"
BG = Path("/opt/data/local/comi-hd-repo/hd/backgrounds/0044_armsdlr.png")

H_SHADOW = (590, 568, 663, 624)
H_GROUND = (590, 624, 663, 680)
R_SHADOW = (295, 284, 332, 312)
R_GROUND = (295, 312, 332, 342)


def luma(a):
    return 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]


def load(p):
    return np.asarray(Image.open(p).convert("RGB"), dtype=float)


def bg_for(h):
    bg = load(BG)
    H, W = h.shape[:2]
    ys, xs = np.meshgrid(np.arange(H), np.arange(W), indexing="ij")
    return bg[np.clip(2 * ys, 0, bg.shape[0] - 1), np.clip(184 + 2 * xs, 0, bg.shape[1] - 1)]


def stats(L, box, B):
    x0, y0, x1, y1 = box
    l = L[y0:y1, x0:x1]
    b = B[y0:y1, x0:x1]
    med = float(np.median(l))
    return {
        "n": int(l.size),
        "mean": round(float(l.mean()), 2),
        "median": round(med, 2),
        "mad": round(float(np.median(np.abs(l - med))), 2),
        "bg_mean": round(float(b.mean()), 2),
        "ratio_mean": round(float(l.mean() / b.mean()), 3),
        "ratio_median": round(float(np.median(l / np.maximum(b, 1))), 3),
        "darker20": int((l < b - 20).sum()),
    }


def main():
    out = {}
    frames = sorted(int(p.stem[1:]) for p in NEW.glob("h*.ppm"))
    per = []
    for n in frames:
        new, old, r = load(NEW / f"h{n:05d}.ppm"), load(OLD / f"h{n:05d}.ppm"), load(NEW / f"r{n:05d}.ppm")
        Ln, Lo, Lr, B = luma(new), luma(old), luma(r), luma(bg_for(new))
        sn = stats(Ln, H_SHADOW, B)
        so = stats(Lo, H_SHADOW, B)
        # A/B: Punkte, die der #29-Fix im Schattenfenster veraendert
        x0, y0, x1, y1 = H_SHADOW
        d = np.abs(new - old).sum(2)[y0:y1, x0:x1]
        changed = d > 25
        Lc, Bc = Ln[y0:y1, x0:x1][changed], B[y0:y1, x0:x1][changed]
        ab = {
            "changed": int(changed.sum()),
            "new_ratio": round(float(Lc.mean() / Bc.mean()), 3) if changed.any() else None,
            "old_ratio": round(float(Lo[y0:y1, x0:x1][changed].mean() / Bc.mean()), 3) if changed.any() else None,
        }
        rsh = stats(Lr, R_SHADOW, np.ones_like(Lr))
        rgr = stats(Lr, R_GROUND, np.ones_like(Lr))
        rg = {
            "shadow_mean": rsh["mean"], "ground_mean": rgr["mean"],
            "ratio": round(rsh["mean"] / rgr["mean"], 3),
            "mad": rsh["mad"],
        }
        per.append({"frame": n, "hd_new": sn, "hd_old": so, "ab": ab, "bit8": rg})
    # Aggregat ueber alle Frames (Mittel der Frame-Werte)
    def avg(path):
        vals = [p[path[0]][path[1]] for p in per]
        return round(float(np.mean(vals)), 3)
    out["frames"] = per
    out["aggregat"] = {
        "n_frames": len(per),
        "hd_new_ratio": avg(("hd_new", "ratio_mean")),
        "hd_old_ratio": avg(("hd_old", "ratio_mean")),
        "bit8_ratio": avg(("bit8", "ratio")),
        "hd_new_mad": avg(("hd_new", "mad")),
        "ab_changed": round(float(np.mean([p["ab"]["changed"] for p in per])), 1),
        "ab_new_ratio": avg(("ab", "new_ratio")),
        "ab_old_ratio": avg(("ab", "old_ratio")),
    }
    print(json.dumps(out["aggregat"], indent=2))
    for p in per:
        print(f"frame {p['frame']:02d}  HD-neu {p['hd_new']['ratio_mean']:.3f} "
              f"(MAD {p['hd_new']['mad']:.1f}, dunkel {p['hd_new']['darker20']}/4088)  "
              f"HD-alt {p['hd_old']['ratio_mean']:.3f}  "
              f"8bit {p['bit8']['ratio']:.3f}  A/B-Punkte {p['ab']['changed']}")
    (BASE / "messung.json").write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    main()
