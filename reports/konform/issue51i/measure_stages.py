#!/usr/bin/env python3
"""Issue 51i: In welchem Export-Schritt wird Kostuem 0063, Cel 67/57, +25 Luma hell?

Stufen der dokumentierten Kette (batch_upscale_costumes.py):
  SD-Rohextraktion (Raum-Palette, 8-Bit-Wahrheit)
  -> RealESRGAN (RGB 4x, Alpha aus SD-Maske)
  -> apply_chaikin_alpha (Alpha-Glaettung)
  -> hd/costumes/...png (Produktion).

Reproduziert wird zusaetzlich der Fehlerpfad "RealESRGAN ohne erkannte Maske"
(SD-PNG ohne Alpha/tRNS: der weisse Fuellindex 255 wird als Grafik mitskaliert).
Gemessen wird je Stufe auf der echten SD-Deckflaeche (raw alpha==255) und an
den SD-Hintergrundpixeln (raw alpha==0).

Aufruf:
  python3 reports/konform/issue51i/measure_stages.py
"""
import os, json, csv
import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(BASE, "work")
KAND = os.path.join(BASE, "kandidat")
HD = os.path.join(BASE, "..", "..", "..", "hd", "costumes")
RAW = "/opt/data/cache/scratch/opencode/costume_raw25"
FRAME = "LFLF_0013_AKOS_0063_aframe_%d.png"
CELS = (67, 57)
# BEFUND_51h: 8-Bit-Original an den deckenden Pixeln der Sprungflaeche.
EIGHTBIT_51H = {67: 113.420, 57: 112.522}


def luma(a):
    return 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]


def load(path):
    return np.asarray(Image.open(path).convert("RGBA"), dtype=np.float64)


def true_mask_for(a, raw):
    h, w = a.shape[:2]
    if (raw.shape[0], raw.shape[1]) == (h, w):
        return raw[..., 3] == 255
    m = Image.fromarray((raw[..., 3] == 255).astype(np.uint8) * 255)
    m = m.resize((w, h), Image.NEAREST)
    return np.asarray(m) == 255


def stage_stats(name, a, true_opaque):
    true_opaque = true_mask_for(a, RAW_STAGE)
    al = a[..., 3]
    op = al == 255
    mid = (al > 0) & (al < 255)
    # Auf der echten SD-Deckflaeche (unabhaengig davon, was die Stufe fuer Alpha haelt)
    return {
        "stage": name,
        "size": [int(a.shape[1]), int(a.shape[0])],
        "alpha0_frac": float((al == 0).mean()),
        "alpha255_frac": float((al == 255).mean()),
        "alpha_mid_frac": float(mid.mean()),
        "opaque_pixels": int(op.sum()),
        "luma_on_sd_opaque": float(luma(a)[true_opaque].mean()),
        "luma_on_stage_opaque": float(luma(a)[op & true_opaque].mean()) if (op & true_opaque).any() else None,
        "n_stage_opaque_on_sd": int((op & true_opaque).sum()),
        "rgb_on_sd_opaque": [float(x) for x in a[..., :3][true_opaque].mean(axis=0)],
        "bg_pixels_full_opaque_frac": float(op[~true_opaque].mean()),
        "bg_pixels_any_opaque_frac": float((al[~true_opaque] > 0).mean()),
    }


def main():
    out = {"answer": "RealESRGAN upscale without recognised mask (white fill index 255 as artwork)", "cels": {}}
    for cel in CELS:
        raw = load(os.path.join(RAW, FRAME % cel))
        final = load(os.path.join(HD, FRAME % cel))
        true_opaque = raw[..., 3] == 255
        global RAW_STAGE
        RAW_STAGE = raw
        stages = [stage_stats("sd_raw", raw, true_opaque)]
        paths = [
            ("upscale_masked", os.path.join(WORK, "up%d.png" % cel)),
            ("upscale_nomask", os.path.join(WORK, "up%d_nomask.png" % cel)),
            ("candidate", os.path.join(KAND, FRAME % cel)),
            ("final_produktion", os.path.join(HD, FRAME % cel)),
        ]
        for name, p in paths:
            if os.path.exists(p):
                stages.append(stage_stats(name, load(p), true_opaque))
            else:
                stages.append({"stage": name, "missing": True})
        # Kernvergleich: reproduziert der No-Mask-Upscale den Produktions-RGB?
        sm = {s["stage"]: s for s in stages}
        rec = None
        if "upscale_nomask" in sm and "final_produktion" in sm:
            # pixelgenau auf der gemeinsamen Deckflaeche der No-Mask-Stufe
            nm = load(os.path.join(WORK, "up%d_nomask.png" % cel))
            m = true_mask_for(nm, raw) & (nm[..., 3] == 255) & (final[..., 3] == 255)
            rec = {
                "n": int(m.sum()),
                "nomask_luma": float(luma(nm)[m].mean()),
                "final_luma": float(luma(final)[m].mean()),
                "final_minus_nomask": float((luma(final) - luma(nm))[m].mean()),
                "mad": float(np.median(np.abs((luma(final) - luma(nm))[m]))),
            }
        out["cels"][str(cel)] = {
            "eightbit_reference_51h": EIGHTBIT_51H[cel],
            "stages": stages,
            "nomask_reproduces_final": rec,
        }
        print("== Cel %d ==" % cel)
        for s in stages:
            if s.get("missing"):
                print("  %-18s MISSING" % s["stage"]); continue
            print("  %-18s L(stufe-deckend)=%7.2f L(alle SD-deckend)=%7.2f  RGB=%s  a0=%.3f a255=%.4f mid=%.4f  bg_voll_deckend=%.4f bg_irgend_deckend=%.4f"
                  % (s["stage"], s["luma_on_stage_opaque"] if s["luma_on_stage_opaque"] is not None else float('nan'), s["luma_on_sd_opaque"],
                     [round(x, 1) for x in s["rgb_on_sd_opaque"]],
                     s["alpha0_frac"], s["alpha255_frac"], s["alpha_mid_frac"],
                     s["bg_pixels_full_opaque_frac"], s["bg_pixels_any_opaque_frac"]))
        if rec:
            print("  No-Mask-Upscale vs Produktion: n=%d  L=%.2f vs %.2f  final-nomask=%+.2f  MAD=%.2f"
                  % (rec["n"], rec["nomask_luma"], rec["final_luma"],
                     rec["final_minus_nomask"], rec["mad"]))
        print()

    json.dump(out, open(os.path.join(BASE, "stages.json"), "w"), indent=2)
    with open(os.path.join(BASE, "stages.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["cel", "stage", "luma_on_stage_opaque", "luma_on_sd_opaque", "rgb_r", "rgb_g", "rgb_b",
                    "alpha0_frac", "alpha255_frac", "alpha_mid_frac", "opaque_pixels",
                    "bg_full_opaque_frac", "bg_any_opaque_frac"])
        for cel, d in out["cels"].items():
            for s in d["stages"]:
                if s.get("missing"):
                    continue
                w.writerow([cel, s["stage"], round(s["luma_on_stage_opaque"], 3) if s["luma_on_stage_opaque"] is not None else "",
                            round(s["luma_on_sd_opaque"], 3),
                            *[round(x, 2) for x in s["rgb_on_sd_opaque"]],
                            round(s["alpha0_frac"], 4), round(s["alpha255_frac"], 4),
                            round(s["alpha_mid_frac"], 4), s["opaque_pixels"],
                            round(s["bg_pixels_full_opaque_frac"], 5),
                            round(s["bg_pixels_any_opaque_frac"], 5)])
    print("geschrieben: stages.json, stages.csv")


if __name__ == "__main__":
    main()
