#!/usr/bin/env python3
"""Issue 8: Sind die braunen Flaechen in Raum 40 Schiffsrumpf oder Schatten?

Vergleicht in einem Lauf HD-Komposit h00000.ppm und 8-Bit-Referenz r00000.ppm
desselben Frames. Nur der Bereich, den die 8-Bit-Ebene wirklich fuellt
(Breite = r00000.ppm), wird verglichen; rechts davon ist die Referenz undefiniert.

Zwei Laeufe (siehe BEFUND_8_raum40.md):
  raum40_dump: HD_SCROLL_HOLD=400, Kamera links (sdX=0), volle Referenz 640 px
  raum40_spy : HD_ALPHA_SPY=1, Kamera sdX=252, Referenz 388 px (nur Alpha/Geometrie)

Aufruf aus dem Lane-Wurzelverzeichnis:
  /opt/data/local/comi-hd-repo/venv/bin/python reports/konform/issue8/mess_raum40.py
"""
import json
import re
from pathlib import Path

import numpy as np
from PIL import Image

BASE = Path(__file__).resolve().parent


def load(p):
    return np.asarray(Image.open(p).convert("RGB"), dtype=int)


def cam_sdx(d):
    first = (d / "cam.txt").read_text().splitlines()[0].split()
    return int(first[1])


def draws(d, frame="F=0"):
    """DRAW-Zeilen des Frames aus hd_state.log: costume -> (x0,y0,x1,y1) in Kompositpixeln."""
    log = (d / "hd_state.log").read_text(errors="replace")
    out = {}
    for line in log.splitlines():
        if not line.startswith(frame + " DRAW kostuem"):
            continue
        m = re.search(r"costume=(\d+).*hd=\((\d+),(\d+)\).*blit=(\d+)x(\d+)", line)
        if not m:
            continue
        c, x, y, w, h = map(int, m.groups())
        out[c] = (x, y, x + w, y + h)
    return out


def stats(mask, img, sdX, label):
    ys, xs = np.where(mask)
    if not len(xs):
        return {"label": label, "n": 0}
    return {
        "label": label,
        "n": int(mask.sum()),
        "mean_rgb": [round(float(v), 1) for v in img[mask].mean(0)],
        "bbox_ppm": [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
        "bbox_room": [float(round(sdX + xs.min() / 2, 1)), float(round(ys.min() / 2, 1)),
                      float(round(sdX + xs.max() / 2, 1)), float(round(ys.max() / 2, 1))],
    }


def main():
    d = BASE / "raum40_dump"
    ds = BASE / "raum40_spy"
    h = load(d / "h00000.ppm")
    r = load(d / "r00000.ppm")
    sdX = cam_sdx(d)
    valid = r.shape[1] * 2
    assert valid <= h.shape[1], (valid, h.shape)
    h = h[:, :valid]
    ref = np.repeat(np.repeat(r, 2, 0), 2, 1)
    hr, hg, hb = h[..., 0], h[..., 1], h[..., 2]
    rr, rg, rb = ref[..., 0], ref[..., 1], ref[..., 2]

    # Braunfamilie aus dem Befund: Mittel (100/39/23), Toleranz +-40/+-25/+-25.
    brown = (np.abs(hr - 100) <= 40) & (np.abs(hg - 39) <= 25) & (np.abs(hb - 23) <= 25)
    broad = (hr >= 70) & (hr <= 140) & (hr > hg + 20) & (hr > hb + 20)
    # 8-Bit-Wasser: blau, wie die genannte Referenz (37/46/117).
    water8 = (rb > rr + 40) & (rb > 90) & (rb > rg)
    # Schattenfilter des Fixes (#8): 140..205 / 30..80 / <=15 / R>G+60.
    fam = (hr >= 140) & (hr <= 205) & (hg >= 30) & (hg <= 80) & (hb <= 15) & (hr > hg + 60)

    # 8-Bit-Schattenpixel: Wasser deutlich dunkler als das Wasser-Median.
    L = 0.299 * rr + 0.587 * rg + 0.114 * rb
    L8 = 0.299 * r[..., 0] + 0.587 * r[..., 1] + 0.114 * r[..., 2]
    water8_only = (r[..., 2] > r[..., 0] + 40) & (r[..., 2] > 90) & (r[..., 2] > r[..., 1])
    med8 = float(np.median(L8[water8_only]))
    shadow8 = int((water8_only & (L8 < med8 - 15)).sum())

    draws0 = draws(d)
    costume_boxes = {}
    for c, (x0, y0, x1, y1) in draws0.items():
        costume_boxes[c] = [float(round(sdX + x0 / 4, 1)), float(round(y0 / 4, 1)),
                            float(round(sdX + x1 / 4, 1)), float(round(y1 / 4, 1))]

    log = (d / "hd_state.log").read_text(errors="replace")
    m = re.search(r"step2\.6 costumes:.*?schatten=(\d+)", log.split("F=30")[0])
    step_shadow = int(m.group(1)) if m else -1

    spy = (ds / "hd_state.log").read_text(errors="replace")
    a0schatten = {}
    opak = {}
    halb = {}
    for line in spy.splitlines():
        if "ALPHASPY" not in line or not line.startswith("F=0 "):
            continue
        c = int(re.search(r"akos=(\d+)", line).group(1))
        a0schatten[c] = int(re.search(r"a0schatten=(\d+)", line).group(1))
        opak[c] = int(re.search(r"opak=(\d+)", line).group(1))
        halb[c] = int(re.search(r"halb=(\d+)", line).group(1))
    brown_filter_hits = step_shadow - sum(a0schatten.values())

    res = {
        "run": "raum40_dump frame 0, volle 8-Bit-Referenz",
        "sdX": sdX,
        "ref_width_px": int(r.shape[1]),
        "hd_width_compared_ppm": int(valid),
        "brown_100_39_23": stats(brown, h, sdX, "braun (100/39/23 +-Toleranz)"),
        "broad_brown": stats(broad, h, sdX, "braun breit (R70..140, R>G+20, R>B+20)"),
        "brown_over_water8": stats(brown & water8, h, sdX, "braun auf 8-Bit-Wasser"),
        "broad_brown_over_water8": stats(broad & water8, h, sdX, "breit braun auf 8-Bit-Wasser"),
        "shadow_family_fix": stats(fam, h, sdX, "Schattenfamilie des Fixes (140..205/30..80/<=15)"),
        "water8_shadow_px": shadow8,
        "water8_median_luma": round(med8, 1),
        "costume_draw_bbox_room": costume_boxes,
        "step26_shadow_frame0": step_shadow,
        "a0schatten_frame0": a0schatten,
        "brown_filter_hits_frame0": brown_filter_hits,
        "costume_opak_halb_frame0": {str(c): {"opak": opak[c], "halb": halb[c]} for c in opak},
        "spy_run_sdX": cam_sdx(ds),
        "spy_costume_draws": draws(ds),
    }
    (BASE / "raum40_messung.json").write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n")

    print(f"Lauf {d.name}, Frame 0, sdX={sdX}, 8-Bit-Referenz {r.shape[1]} px "
          f"(verglichen bis ppm x<{valid})")
    for k in ("brown_100_39_23", "broad_brown", "brown_over_water8",
              "broad_brown_over_water8", "shadow_family_fix"):
        s = res[k]
        if s["n"]:
            print(f"  {s['label']}: {s['n']} px, Mittel {s['mean_rgb']}, "
                  f"Raumbbox {s['bbox_room']}")
        else:
            print(f"  {s['label']}: 0 px")
    print(f"  Kostuem-DRAW-Bbox Raum (aus hd_state.log): {costume_boxes}")
    print(f"  8-Bit-Wasser Luma-Median {med8:.1f}, dunklere Wasserpixel (<-15): {shadow8}")
    print(f"  step26_shadow Frame 0: {step_shadow}; a0schatten je Kostuem: {a0schatten}")
    print(f"  => Braunfilter-Treffer (step26_shadow - a0schatten): {brown_filter_hits}")
    print(f"  opak/halb je Kostuem: {res['costume_opak_halb_frame0']}")


if __name__ == "__main__":
    main()
