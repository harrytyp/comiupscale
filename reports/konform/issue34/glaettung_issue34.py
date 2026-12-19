#!/usr/bin/env python3
"""Issue #34: geglaettete Alpha-Sprenkel-Kandidaten und Messung ueber alle 982 Objekte.

Liest die Produktionsobjekte nur (kein Schreiben in hd/), schliesst kleine
Alpha-0-Inseln (< 64 px, 8er-Nachbarschaft, nicht am Rand) mit der Glaettungsstufe
aus scripts/alpha_speckles.py und misst vorher/nachher. Schreibt Kandidaten-PNGs
nur fuer die groessten Faelle und ein Vorher/Nachher-Bild.

Aufruf:
    /opt/data/local/comi-hd-repo/venv/bin/python3 \
        reports/konform/issue34/glaettung_issue34.py \
        --production /opt/data/local/comi-hd-repo/hd/objects
"""
import argparse
import csv
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from alpha_speckles import schliesse_kleine_alpha_inseln, zaehle_alpha_sprenkel  # noqa: E402

TOP_NAMES = [
    "0087_foreign-placard-object_0000.png",
    "0019_stage-broken-dishes_0000.png",
    "0012_treasure-flotation-device_0000.png",
]
EXTRA_NAMES = ["0037_lc-plank-plank_0001.png"]
ZOOM = 6
CROP_W, CROP_H = 150, 110


def hard_transitions(alpha):
    """Anzahl 4er-Nachbarpaare mit hartem Sprung 0 <-> 255."""
    a = alpha
    h = np.sum(((a[:, :-1] == 0) & (a[:, 1:] == 255))
               | ((a[:, :-1] == 255) & (a[:, 1:] == 0)))
    v = np.sum(((a[:-1, :] == 0) & (a[1:, :] == 255))
               | ((a[:-1, :] == 255) & (a[1:, :] == 0)))
    return int(h + v)


def hole_edge_hard(alpha, mask):
    """Harte 0/255-Kanten zwischen kleinen Loechern und ihrer Umgebung."""
    h = 0
    hl = ((mask[:, :-1] & ~mask[:, 1:]) | (mask[:, 1:] & ~mask[:, :-1]))
    hr = ((alpha[:, :-1] == 0) & (alpha[:, 1:] == 255)) | ((alpha[:, :-1] == 255) & (alpha[:, 1:] == 0))
    hv = ((mask[:-1, :] & ~mask[1:, :]) | (mask[1:, :] & ~mask[:-1, :]))
    vr = ((alpha[:-1, :] == 0) & (alpha[1:, :] == 255)) | ((alpha[:-1, :] == 255) & (alpha[1:, :] == 0))
    h += int(np.sum(hl & hr))
    h += int(np.sum(hv & vr))
    return h


def outer_ring(mask):
    out = np.zeros_like(mask)
    out[1:, :] |= mask[:-1, :]
    out[:-1, :] |= mask[1:, :]
    out[:, 1:] |= mask[:, :-1]
    out[:, :-1] |= mask[:, 1:]
    return out & ~mask


def process_file(path):
    rgba = np.array(Image.open(path).convert("RGBA"))
    alpha = rgba[:, :, 3]
    vor = zaehle_alpha_sprenkel(alpha, 64)
    alpha_neu, anzahl, px, big_areas, mask = schliesse_kleine_alpha_inseln(alpha, 64)
    nach = zaehle_alpha_sprenkel(alpha_neu, 64)
    changed = int(np.count_nonzero(alpha_neu != alpha))
    ring = outer_ring(mask)
    ring_delta = float(np.abs(alpha_neu[ring].astype(np.int16)
                              - alpha[ring].astype(np.int16)).mean()) if ring.any() else 0.0
    if mask.any():
        fill_vals = alpha_neu[mask]
        boundary_delta = float(np.abs(fill_vals.astype(np.int16)).mean())
        intermediate = int(((fill_vals > 0) & (fill_vals < 255)).sum())
        edge_hard_vor = hole_edge_hard(alpha, mask)
        edge_hard_nach = hole_edge_hard(alpha_neu, mask)
    else:
        boundary_delta = 0.0
        intermediate = 0
        edge_hard_vor = edge_hard_nach = 0
    row = {
        "file": os.path.basename(path),
        "small_holes_vor": vor["small_holes"],
        "small_px_vor": vor["small_px"],
        "small_holes_nach": nach["small_holes"],
        "small_px_nach": nach["small_px"],
        "big_holes_vor": vor["big_holes"],
        "big_holes_nach": nach["big_holes"],
        "big_max_px_vor": vor["big_max_px"],
        "big_max_px_nach": nach["big_max_px"],
        "changed_px": changed,
        "ring_delta_mean": round(ring_delta, 4),
        "hole_px_alpha_mean": round(boundary_delta, 3),
        "hole_px_intermediate": intermediate,
        "hole_edge_hard_vor": edge_hard_vor,
        "hole_edge_hard_nach": edge_hard_nach,
        "hard_transitions_vor": hard_transitions(alpha),
        "hard_transitions_nach": hard_transitions(alpha_neu),
    }
    return row, rgba, alpha_neu


def checker(w, h, a=64, b=96):
    yy, xx = np.mgrid[0:h, 0:w]
    base = np.where(((yy // 8) + (xx // 8)) % 2 == 0, a, b).astype(np.uint8)
    return np.dstack([base, base, base])


def densest_crop(mask, w, h):
    import cv2
    m = mask.astype(np.float32)
    # Integralsumme fuer das dichteste Fenster
    ii = cv2.integral(m)
    H, W = mask.shape
    cw = min(w, W)
    ch = min(h, H)
    sums = ii[ch:, cw:] - ii[:-ch, cw:] - ii[ch:, :-cw] + ii[:-ch, :-cw]
    y, x = np.unravel_index(int(np.argmax(sums)), sums.shape)
    x0 = int(np.clip(x - cw // 4, 0, max(0, W - cw)))
    y0 = int(np.clip(y - ch // 4, 0, max(0, H - ch)))
    return x0, y0, cw, ch


def make_panel(rgba_vor, alpha_nach, mask, x0, y0, cw, ch):
    crop_vor = rgba_vor[y0:y0 + ch, x0:x0 + cw].copy()
    crop_nach = rgba_vor[y0:y0 + ch, x0:x0 + cw].copy()
    crop_nach[:, :, 3] = alpha_nach[y0:y0 + ch, x0:x0 + cw]
    chk = checker(cw, ch)

    def comp(crop, mark):
        af = crop[:, :, 3:4].astype(np.float32) / 255.0
        rgb = (crop[:, :, :3].astype(np.float32) * af
               + chk.astype(np.float32) * (1 - af)).astype(np.uint8)
        if mark is not None:
            rgb[mark] = (255, 0, 0)
        return Image.fromarray(rgb).resize((cw * ZOOM, ch * ZOOM), Image.NEAREST)

    left = comp(crop_vor, mask[y0:y0 + ch, x0:x0 + cw])
    right = comp(crop_nach, None)
    return left, right


def write_bild(name, row, rgba, alpha_nach, mask, out_path):
    x0, y0, cw, ch = densest_crop(mask, CROP_W, CROP_H)
    left, right = make_panel(rgba, alpha_nach, mask, x0, y0, cw, ch)
    font_big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
    font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14)
    gap, header, footer = 16, 62, 46
    out = Image.new("RGB", (left.width * 2 + gap * 3, header + left.height + footer), (245, 245, 245))
    out.paste(left, (gap, header))
    out.paste(right, (gap * 2 + left.width, header))
    draw = ImageDraw.Draw(out)
    draw.text((gap, 10), "Issue #34 Glaettung: %s" % name, fill=(20, 20, 20), font=font_big)
    draw.text((gap, 38), "Ausschnitt x=%d..%d, y=%d..%d, NEAREST %dx, rot = kleine Alpha-0-Inseln (<64 px)"
              % (x0, x0 + cw, y0, y0 + ch, ZOOM), fill=(60, 60, 60), font=font_small)
    draw.text((gap, header - 4), "VORHER: %d Inseln, %d px" % (row["small_holes_vor"], row["small_px_vor"]),
              fill=(150, 0, 0), font=font_small)
    draw.text((gap * 2 + left.width, header - 4),
              "NACHHER (Median-Nachbarschaft): %d Inseln, %d px"
              % (row["small_holes_nach"], row["small_px_nach"]), fill=(0, 110, 0), font=font_small)
    draw.text((gap, header + left.height + 12),
              "Grosse Innenloecher unveraendert: %d / max %d px" %
              (row["big_holes_nach"], row["big_max_px_nach"]), fill=(40, 40, 40), font=font_small)
    out.save(out_path, optimize=True)
    return out_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--production", default="/opt/data/local/comi-hd-repo/hd/objects")
    ap.add_argument("--out-dir", default=os.path.join(HERE, "glaettung"))
    ap.add_argument("--csv", default=os.path.join(HERE, "glaettung_messung.csv"))
    ap.add_argument("--txt", default=os.path.join(HERE, "glaettung_messung.txt"))
    ap.add_argument("--min-file-px", type=int, default=32)
    ap.add_argument("--skip-bilder", action="store_true")
    args = ap.parse_args()
    os.makedirs(args.out_dir, exist_ok=True)

    names = sorted(n for n in os.listdir(args.production) if n.lower().endswith(".png"))
    rows = []
    cache = {}
    totals = {k: 0 for k in (
        "before_files", "before_px", "after_files", "after_px",
        "before_meld_files", "before_meld_px", "after_meld_files", "after_meld_px",
        "changed_files", "changed_px", "big_vor", "big_nach",
        "hard_vor", "hard_nach", "edge_hard_vor", "edge_hard_nach",
        "hole_px", "intermediate", "ring_delta_max")}
    want = set(TOP_NAMES + EXTRA_NAMES)
    for name in names:
        path = os.path.join(args.production, name)
        row, rgba, alpha_nach = process_file(path)
        rows.append(row)
        if row["small_holes_vor"]:
            totals["before_files"] += 1
            totals["before_px"] += row["small_px_vor"]
        if row["small_holes_nach"]:
            totals["after_files"] += 1
            totals["after_px"] += row["small_px_nach"]
        if row["small_px_vor"] >= args.min_file_px and row["small_holes_vor"]:
            totals["before_meld_files"] += 1
            totals["before_meld_px"] += row["small_px_vor"]
        if row["small_px_nach"] >= args.min_file_px and row["small_holes_nach"]:
            totals["after_meld_files"] += 1
            totals["after_meld_px"] += row["small_px_nach"]
        if row["changed_px"]:
            totals["changed_files"] += 1
            totals["changed_px"] += row["changed_px"]
        totals["big_vor"] += row["big_holes_vor"]
        totals["big_nach"] += row["big_holes_nach"]
        totals["hard_vor"] += row["hard_transitions_vor"]
        totals["hard_nach"] += row["hard_transitions_nach"]
        totals["edge_hard_vor"] += row["hole_edge_hard_vor"]
        totals["edge_hard_nach"] += row["hole_edge_hard_nach"]
        totals["hole_px"] += row["small_px_vor"]
        totals["intermediate"] += row["hole_px_intermediate"]
        totals["ring_delta_max"] = max(totals["ring_delta_max"], row["ring_delta_mean"])
        if name in want:
            cache[name] = (row, rgba, alpha_nach)

    # CSV aller Zeilen
    fields = list(rows[0].keys())
    with open(args.csv, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

    # Kandidaten-PNGs fuer die groessten Faelle + 0037 (nur Alpha geaendert)
    for name in TOP_NAMES + EXTRA_NAMES:
        row, rgba, alpha_nach = cache[name]
        out_rgba = rgba.copy()
        out_rgba[:, :, 3] = alpha_nach
        Image.fromarray(out_rgba, "RGBA").save(os.path.join(args.out_dir, name), optimize=True)

    # Vorher/Nachher-Bilder
    frame_rows = []
    if not args.skip_bilder:
        for name in TOP_NAMES:
            row, rgba, alpha_nach = cache[name]
            labels_mask = np.zeros(alpha_nach.shape, dtype=bool)
            # kleine Inseln vorher markieren
            import cv2
            n, lab, stats, _ = cv2.connectedComponentsWithStats(
                (rgba[:, :, 3] == 0).astype(np.uint8), connectivity=8)
            H, W = labels_mask.shape
            ids = []
            for i in range(1, n):
                x, y, bw, bh, area = (int(stats[i, cv2.CC_STAT_LEFT]), int(stats[i, cv2.CC_STAT_TOP]),
                                      int(stats[i, cv2.CC_STAT_WIDTH]), int(stats[i, cv2.CC_STAT_HEIGHT]),
                                      int(stats[i, cv2.CC_STAT_AREA]))
                if area < 64 and x > 0 and y > 0 and x + bw < W and y + bh < H:
                    ids.append(i)
            labels_mask = np.isin(lab, ids)
            x, y, cw, ch = densest_crop(labels_mask, CROP_W, CROP_H)
            left, right = make_panel(rgba, alpha_nach, labels_mask, x, y, cw, ch)
            frame_rows.append((name, row, x, y, cw, ch, left, right))

    lines = []
    lines.append("Quelle: %s" % args.production)
    lines.append("Bilder: %d" % len(names))
    lines.append("Regel: Alpha == 0, 8er-Nachbarschaft, < 64 px, nicht am Rand")
    lines.append("Vorher (alle): Dateien %d / Sprenkelpixel %d"
                 % (totals["before_files"], totals["before_px"]))
    lines.append("Nachher (alle): Dateien %d / Sprenkelpixel %d"
                 % (totals["after_files"], totals["after_px"]))
    lines.append("Vorher (Meldegrenze >= %d px/Datei): Dateien %d / Sprenkelpixel %d"
                 % (args.min_file_px, totals["before_meld_files"], totals["before_meld_px"]))
    lines.append("Nachher (Meldegrenze >= %d px/Datei): Dateien %d / Sprenkelpixel %d"
                 % (args.min_file_px, totals["after_meld_files"], totals["after_meld_px"]))
    lines.append("Geaendert: Dateien %d / Pixel %d (davon Zwischenwerte 1..254: %d)"
                 % (totals["changed_files"], totals["changed_px"], totals["intermediate"]))
    lines.append("Grosse Innenloecher (>= 64 px): vorher %d / nachher %d"
                 % (totals["big_vor"], totals["big_nach"]))
    lines.append("Harte 0/255-Uebergaenge gesamt (4er): vorher %d / nachher %d"
                 % (totals["hard_vor"], totals["hard_nach"]))
    lines.append("Harte 0/255-Kanten an kleinen Loechern: vorher %d / nachher %d"
                 % (totals["edge_hard_vor"], totals["edge_hard_nach"]))
    for nm in ("0019_stage-broken-dishes_0000.png", "0037_lc-plank-plank_0001.png"):
        r = next(x for x in rows if x["file"] == nm)
        lines.append("%s: grosse Loecher %d->%d, groesstes %d->%d px, Sprenkel %d/%d -> %d/%d px"
                     % (nm, r["big_holes_vor"], r["big_holes_nach"],
                        r["big_max_px_vor"], r["big_max_px_nach"],
                        r["small_holes_vor"], r["small_px_vor"],
                        r["small_holes_nach"], r["small_px_nach"]))
    lines.append("Randring ausserhalb der Loecher: mittlere Alpha-Aenderung max %.4f (nicht veraendert)"
                 % totals["ring_delta_max"])
    with open(args.txt, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))

    if frame_rows:
        font_big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
        font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14)
        gap, header, footer = 16, 56, 40
        row_w = max(l.width * 2 + gap * 3 for _n, _r, _x, _y, _cw, _ch, l, r in frame_rows)
        total_h = sum(header + l.height + footer + gap for _n, _r, _x, _y, _cw, _ch, l, r in frame_rows)
        out = Image.new("RGB", (row_w, total_h), (245, 245, 245))
        draw = ImageDraw.Draw(out)
        yy = 0
        for name, row, x, y, cw, ch, left, right in frame_rows:
            out.paste(left, (gap, yy + header))
            out.paste(right, (gap * 2 + left.width, yy + header))
            draw.text((gap, yy + 8), "Issue #34 Glaettung: %s" % name,
                      fill=(20, 20, 20), font=font_big)
            draw.text((gap, yy + 34),
                      "x=%d..%d, y=%d..%d, NEAREST %dx, rot = kleine Alpha-0-Inseln (<64 px)"
                      % (x, x + cw, y, y + ch, ZOOM), fill=(60, 60, 60), font=font_small)
            draw.text((gap, yy + header - 4),
                      "VORHER: %d Inseln, %d px" % (row["small_holes_vor"], row["small_px_vor"]),
                      fill=(150, 0, 0), font=font_small)
            draw.text((gap * 2 + left.width, yy + header - 4),
                      "NACHHER: %d Inseln, %d px" % (row["small_holes_nach"], row["small_px_nach"]),
                      fill=(0, 110, 0), font=font_small)
            yy += header + left.height + footer + gap
        out.save(os.path.join(HERE, "vorher_nachher_glaettung.png"), optimize=True)
        print("geschrieben:", os.path.join(HERE, "vorher_nachher_glaettung.png"), out.size)


if __name__ == "__main__":
    main()
