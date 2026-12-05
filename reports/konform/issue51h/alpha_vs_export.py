#!/usr/bin/env python3
# Issue 51h: Ist das HD-Fenster an Cel 67/57 heller, weil der exportierte Cel-Inhalt
# selbst heller ist, oder weil der HD-Komposit ihn ueber einen hellen Hintergrund legt?
#
# Vorgehen ohne Engine:
#  1. Zielrechteck je Cel aus der DRAW-Zeile (hd=(x,y), blit=BxH) im 1280x960 h-Dump.
#     hd-Koordinaten sind 2560x1920 (scale=4); der Dump ist halbiert (2x2-Box).
#  2. Asset RGBA laden, auf Blit-Groesse bringen (Engine zeichnet 1:1 im 2560er
#     Komposit, der Dump mittelt 2x2 -> Blockmittel) und gegen das Fenster stellen.
#  3. Klare Trennung Cel/Hintergrund ueber Alpha: nur 2x2-Bloecke, die ganz deckend
#     bzw. ganz transparent sind, werden verglichen. Gemischte Bloecke werden gezaehlt,
#     aber nicht als Cel-/Hintergrundmittel verwendet.
#  4. Hintergrund-Referenz: derselbe Ort im Nachbarframe, in dem das jeweilige Kostuem
#     dort transparent ist (Raum 13, Kamera 0/0 statisch, cam.txt).
#
# Keine Engine, kein Build, keine Assets veraendert.
import os, re, json, csv
import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
F51F = os.path.normpath(os.path.join(BASE, "..", "issue51f"))
DUMPS = os.path.join(F51F, "dumps")
LOG = os.path.join(F51F, "run", "hd_state.log")
# Der Lauf benutzte run/hd -> /opt/data/local/comi-hd-repo/hd (run_f.sh).
HD_COSTUMES = os.path.join(F51F, "run", "hd", "costumes")
COSTUME = "LFLF_0013_AKOS_0063_aframe_%d.png"

# Log-F -> Dump-Index. BEFUND_51f belegt: Inhalt von Dump d = Log-Zeile F=d.
CASES = [
    # name, logF(dump), cel
    ("cel67", 5, 67),
    ("cel19", 6, 19),
    ("cel57", 9, 57),
]
# Alte Problemflaeche aus BEFUND_51f/g, im 1280x960-Dump, halboffen.
FIX = (608, 455, 736, 591)  # x0,y0,x1,y1 (128x136)


def luma(rgb):
    return 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]


def parse_draw(actor):
    rx = re.compile(
        r"^F=(\d+) DRAW kostuem actor=%d costume=(\d+) cel=(\d+) "
        r"hd=\((-?\d+),(-?\d+)\) 8bit=\((-?\d+),(-?\d+)\) blit=(\d+)x(\d+)" % actor)
    out = {}
    for line in open(LOG, errors="replace"):
        m = rx.search(line)
        if not m:
            continue
        F = int(m.group(1))
        out[F] = {
            "costume": int(m.group(2)), "cel": int(m.group(3)),
            "hdx": int(m.group(4)), "hdy": int(m.group(5)),
            "x8": int(m.group(6)), "y8": int(m.group(7)),
            "bw": int(m.group(8)), "bh": int(m.group(9)),
        }
    return out


def load_dump(idx):
    im = Image.open(os.path.join(DUMPS, "h%05d.ppm" % idx)).convert("RGB")
    return np.asarray(im, dtype=np.float64)


def load_r_dump(idx):
    im = Image.open(os.path.join(DUMPS, "r%05d.ppm" % idx)).convert("RGB")
    return np.asarray(im, dtype=np.float64)


def load_asset(cel):
    p = os.path.join(HD_COSTUMES, COSTUME % cel)
    im = Image.open(p).convert("RGBA")
    return np.asarray(im, dtype=np.float64), p


def block_view(a, w, h):
    # a: (2h,2w,...) -> (h,w,2,2,...)
    b = a.reshape(h, 2, w, 2, *a.shape[2:])
    return b.transpose(0, 2, 1, 3, *range(4, b.ndim))


def analyse_case(name, logF, cel, draw, bg_dump):
    d = draw[logF]
    assert d["cel"] == cel, (logF, d["cel"], cel)
    # Zielrechteck im Dump: HD/2, Blit/2 (alle geraden Werte).
    x0 = d["hdx"] // 2
    y0 = d["hdy"] // 2
    w = d["bw"] // 2
    h = d["bh"] // 2
    assert d["hdx"] % 2 == 0 and d["hdy"] % 2 == 0 and d["bw"] % 2 == 0 and d["bh"] % 2 == 0, d
    dump = load_dump(logF)
    H, W = dump.shape[:2]
    x1, y1 = min(W, x0 + w), min(H, y0 + h)
    cw, ch = x1 - x0, y1 - y0
    win = dump[y0:y1, x0:x1, :]
    bgwin = bg_dump[y0:y1, x0:x1, :]
    asset, apath = load_asset(cel)
    ah, aw = asset.shape[:2]
    # Asset muss zur (ggf. geklippten) Fenstergroesse passen -> auf 2*cw x 2*ch
    # reduzieren (Blockmittel). Bei ungeklippten Faellen ist 2*cw == aw.
    if (aw, ah) != (2 * cw, 2 * ch):
        # Am Rand geklippt: nur den entsprechenden Ausschnitt nehmen.
        asset = asset[:2 * ch, :2 * cw, :]
        aw, ah = asset.shape[:2]
    blk = block_view(asset, cw, ch)
    a4 = blk[..., 3]                 # (ch,cw,2,2) alpha (RGBA: A=Index 3)
    rgb = blk[..., 0:3]              # (ch,cw,2,2,3)
    alpha_all_opaque = np.all(a4 == 255, axis=(2, 3))
    alpha_all_zero = np.all(a4 == 0, axis=(2, 3))
    alpha_any = np.any(a4 > 0, axis=(2, 3))
    mixed = ~alpha_all_opaque & ~alpha_all_zero

    # Cel-Farbe eines deckenden Blocks = Blockmittel der Quell-RGB.
    cel_rgb = rgb.mean(axis=(2, 3))          # (ch,cw,3)
    cel_luma = luma(cel_rgb)
    win_luma = luma(win)
    bg_luma = luma(bgwin)
    # 8-Bit-Gegenprobe: jede deckende HD-Blockmitte auf den r-Dump abbilden.
    # HD-Komposit 4x Original -> r-Koordinate = x8 + i//2 bzw. y8 + j//2.
    rdump = load_r_dump(logF)
    rl = luma(rdump)
    RH, RW = rl.shape
    r_sampled = np.full((ch, cw), np.nan)
    for j in range(ch):
        ry = d["y8"] + j // 2
        if ry < 0 or ry >= RH:
            continue
        for i in range(cw):
            rx = d["x8"] + i // 2
            if 0 <= rx < RW:
                r_sampled[j, i] = rl[ry, rx]

    # Vergleich nur auf ganz deckenden Bloecken (dort ist Dump == Cel-Blockmittel).
    diff = win_luma[alpha_all_opaque] - cel_luma[alpha_all_opaque]
    n_opaque = int(alpha_all_opaque.sum())
    stats = {
        "name": name, "logF": logF, "cel": cel, "asset": apath,
        "draw": d,
        "rect_dump": [x0, y0, x1, y1], "w": cw, "h": ch,
        "window_mean": float(win_luma.mean()),
        "cel_content_mean": float(cel_luma[alpha_all_opaque].mean()) if n_opaque else None,
        "cel_content_mean_all_alpha": float(cel_luma[alpha_any].mean()) if alpha_any.any() else None,
        "background_mean_same_frame": float(win_luma[alpha_all_zero].mean()) if alpha_all_zero.any() else None,
        "background_mean_ref_frame": float(bg_luma[alpha_all_zero].mean()) if alpha_all_zero.any() else None,
        "alpha_gt0_frac": float(alpha_any.mean()),
        "all_opaque_frac": float(alpha_all_opaque.mean()),
        "all_zero_frac": float(alpha_all_zero.mean()),
        "mixed_frac": float(mixed.mean()),
        "n_all_opaque": n_opaque,
        "n_dev_gt25": int((np.abs(diff) > 25).sum()) if n_opaque else 0,
        "mad_opaque": float(np.median(np.abs(diff))) if n_opaque else None,
        "match_frac_opaque_tol2": float((np.abs(diff) <= 2).mean()) if n_opaque else None,
        "diff_mean_opaque": float(diff.mean()) if n_opaque else None,
        "diff_min_opaque": float(diff.min()) if n_opaque else None,
        "diff_max_opaque": float(diff.max()) if n_opaque else None,
        "r8_mean_on_opaque": float(np.nanmean(r_sampled[alpha_all_opaque])) if n_opaque else None,
        "cel_minus_r8_opaque": (
            float(cel_luma[alpha_all_opaque].mean() - np.nanmean(r_sampled[alpha_all_opaque]))
            if n_opaque else None),
    }

    # Alte Problemflaeche: Lage relativ zum Zielrechteck bzw. reiner Hintergrund.
    fx0, fy0, fx1, fy1 = FIX
    inside = (fx0 >= x0 and fy0 >= y0 and fx1 <= x1 and fy1 <= y1)
    fix = {"rect": list(FIX), "inside_target": bool(inside)}
    fix_win_luma = luma(dump[fy0:fy1, fx0:fx1, :])
    fix_bg_luma = luma(bg_dump[fy0:fy1, fx0:fx1, :])
    fix["window_mean"] = float(fix_win_luma.mean())
    fix["background_ref_mean"] = float(fix_bg_luma.mean())
    if inside:
        ax = fx0 - x0
        ay = fy0 - y0
        fw = fx1 - fx0
        fh = fy1 - fy0
        f4 = a4[ay:ay + fh, ax:ax + fw]        # (fh,fw,2,2)
        frgb = rgb[ay:ay + fh, ax:ax + fw]
        f_all_op = np.all(f4 == 255, axis=(2, 3))
        f_all_zero = np.all(f4 == 0, axis=(2, 3))
        f_any = np.any(f4 > 0, axis=(2, 3))
        f_cel = luma(frgb.mean(axis=(2, 3)))[f_all_op]
        fix["alpha_gt0_frac"] = float(f_any.mean())
        fix["all_opaque_frac"] = float(f_all_op.mean())
        fix["all_zero_frac"] = float(f_all_zero.mean())
        fix["cel_content_mean"] = float(f_cel.mean()) if f_all_op.any() else None
        fix["background_mean_same_frame"] = (
            float(fix_win_luma[f_all_zero].mean()) if f_all_zero.any() else None)
        fix["cel_minus_dump_opaque"] = (
            float(f_cel.mean() - fix_win_luma[f_all_op].mean()) if f_all_op.any() else None)
        fix["n_dev_gt25"] = int((np.abs(fix_win_luma[f_all_op] - f_cel) > 25).sum()) if f_all_op.any() else 0
    stats["problem_window"] = fix
    return stats


def main():
    draw = parse_draw(17)
    dumps = {c[1]: load_dump(c[1]) for c in CASES}
    # Hintergrund-Referenzframe je Fall: Cel 19 deckt den grossen Zielbereich nicht.
    out = {"fixed_window": list(FIX), "cases": {}}
    for name, logF, cel in CASES:
        if name == "cel19":
            bg_idx = 5   # cel67-Frame: an (284,942) ist cel67 transparent -> Hintergrund
        else:
            bg_idx = 6   # cel19-Frame: grosse Flaeche ist dort Hintergrund
        st = analyse_case(name, logF, cel, draw, dumps[bg_idx])
        st["background_ref_dump"] = bg_idx
        out["cases"][name] = st
        print("== %s  Cel %d  LogF=%d  Dump h%05d ==" % (name, cel, logF, logF))
        print("  Rechteck dump:", st["rect_dump"], "%dx%d" % (st["w"], st["h"]))
        print("  HD-Fenster-Mittel      : %.3f" % st["window_mean"])
        print("  Cel-Inhalt-Mittel      : %s" % (
            "%.3f" % st["cel_content_mean"] if st["cel_content_mean"] is not None else "n/a"))
        if st["cel_content_mean"] is not None:
            print("  Fenster - Celinhalt    : %+.3f" % (st["window_mean"] - st["cel_content_mean"]))
        print("  Hintergrund (transp.)  : %s" % (
            "%.3f" % st["background_mean_same_frame"] if st["background_mean_same_frame"] is not None else "n/a"))
        print("  alpha>0 Anteil=%.1f%%  deckend=%.1f%%  transparent=%.1f%%  gemischt=%.1f%%"
              % (100 * st["alpha_gt0_frac"], 100 * st["all_opaque_frac"],
                 100 * st["all_zero_frac"], 100 * st["mixed_frac"]))
        print("  deckende Bloecke=%d  MAD(dump-cel)=%s  |dev|>25=%d  match(|d|<=2)=%s"
              % (st["n_all_opaque"],
                 "%.3f" % st["mad_opaque"] if st["mad_opaque"] is not None else "n/a",
                 st["n_dev_gt25"],
                 "%.1f%%" % (100 * st["match_frac_opaque_tol2"]) if st["match_frac_opaque_tol2"] is not None else "n/a"))
        if st["diff_mean_opaque"] is not None:
            print("  mittl. Abw. dump-cel   : %+.3f  (min %+.1f / max %+.1f)"
                  % (st["diff_mean_opaque"], st["diff_min_opaque"], st["diff_max_opaque"]))
        if st["r8_mean_on_opaque"] is not None:
            print("  8-Bit an denselben Celpixeln: %.3f  (Cel-Inhalt - 8Bit = %+.3f)"
                  % (st["r8_mean_on_opaque"], st["cel_minus_r8_opaque"]))
        pw = st["problem_window"]
        print("  Problemflaeche %s inside=%s: Fenster=%.3f bg_ref=%.3f"
              % (pw["rect"], pw["inside_target"], pw["window_mean"], pw["background_ref_mean"]))
        if pw["inside_target"]:
            print("    dort alpha>0=%.1f%% deckend=%.1f%% transparent=%.1f%%  cel=%s  dump-cel=%s  |dev|>25=%d"
                  % (100 * pw["alpha_gt0_frac"], 100 * pw["all_opaque_frac"],
                     100 * pw["all_zero_frac"],
                     "%.3f" % pw["cel_content_mean"] if pw["cel_content_mean"] is not None else "n/a",
                     "%+.3f" % pw["cel_minus_dump_opaque"] if pw["cel_minus_dump_opaque"] is not None else "n/a",
                     pw["n_dev_gt25"]))
        print()

    with open(os.path.join(BASE, "alpha_vs_export.json"), "w") as f:
        json.dump(out, f, indent=2)
    # Flache CSV-Zusammenfassung
    with open(os.path.join(BASE, "alpha_vs_export.csv"), "w") as f:
        w = csv.writer(f)
        w.writerow(["case", "logF", "cel", "window_mean", "cel_content_mean",
                    "background_mean", "alpha_gt0_frac", "all_opaque_frac",
                    "n_dev_gt25", "mad_opaque", "match_frac_opaque_tol2",
                    "fix_window_mean", "fix_background_ref_mean",
                    "fix_alpha_gt0_frac", "fix_cel_content_mean"])
        for name, st in out["cases"].items():
            pw = st["problem_window"]
            w.writerow([name, st["logF"], st["cel"],
                        round(st["window_mean"], 3),
                        None if st["cel_content_mean"] is None else round(st["cel_content_mean"], 3),
                        None if st["background_mean_same_frame"] is None else round(st["background_mean_same_frame"], 3),
                        round(st["alpha_gt0_frac"], 4), round(st["all_opaque_frac"], 4),
                        st["n_dev_gt25"],
                        None if st["mad_opaque"] is None else round(st["mad_opaque"], 3),
                        None if st["match_frac_opaque_tol2"] is None else round(st["match_frac_opaque_tol2"], 4),
                        round(pw["window_mean"], 3), round(pw["background_ref_mean"], 3),
                        round(pw.get("alpha_gt0_frac", 0.0), 4),
                        None if pw.get("cel_content_mean") is None else round(pw["cel_content_mean"], 3)])
    print("geschrieben: alpha_vs_export.json, alpha_vs_export.csv")


if __name__ == "__main__":
    main()
