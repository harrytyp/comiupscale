#!/usr/bin/env python3
"""Issue #41 (huhn41): Huhnflaeche je Frame in h und r, gleiches Fenster.

Schablone: reports/konform/issue41/issue41h/measure_issue41h.py (gleiche
Definitionen: Hintergrund game/hd/backgrounds/0014_fortbase.png aufs Fenster
zugeschnitten, Vordergrund = max. Kanaldifferenz > 16, Huhn-Boxen aus den
DRAW-Zeilen des HD-Logs). Erweiterungen gegenueber der Schablone, weil der
heutige Dump-Stand anders liegt:

* Hennen sind alle DRAW-Zeichnungen mit Kostuem 0067..0070 (Melder-Szenario
  #47: Akteure 21/23..30; Muster aus BEFUND_47u). Pro Frame werden alle
  Huhn-Boxen gesammelt statt nur Kostuem 0070.
* r*.ppm ist bei Fenster sdX>0 nur der Streifen [sdX..640) des Puffers
  (seqW = min(640, vs->w - sdX), vs 640 breit). Streifenspalte 0 ist
  Bildschirmsplaete 0 (Nachweis im Befund: Median-Abweichung gegen den
  Hintergrund am Fenster sdX ~8 gegen ~120 gegen Fenster 0). Eine Huhn-Box
  wird in r nur gezaehlt, wenn sie im Streifen liegt; sonst r_fg=-1
  (nicht messbar) und die Box geht nicht in die Entscheidungszahl ein.
* Bei sdX>=640 schreibt der Dump kein r (seqW<=0): diese Shots fallen aus.

Ausgabe (neu, nichts wird ueberschrieben): <out>/huhn41_<label>.csv und
<out>/messung_<label>.txt. Alte Dateien der Schablone bleiben unangetastet.
"""
import argparse
import csv
import os
import re

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
DEFAULT_BG = os.path.join(REPO, "game", "hd", "backgrounds", "0014_fortbase.png")
THRESH = 16
HEN_COSTUMES = {67, 68, 69, 70}


def arr(im):
    return np.asarray(im.convert("RGB"), dtype=np.int16)


def load_bg(path, cam, size):
    im = Image.open(path).convert("RGB")
    return arr(im.crop((cam * 4, 0, cam * 4 + 2560, 1920)).resize(size, Image.BOX))


def read_cam(dump):
    cam = {}
    with open(os.path.join(dump, "cam.txt")) as f:
        for line in f:
            p = line.split()
            if len(p) >= 3:
                cam[int(p[0])] = (int(p[1]), int(p[2]))
    return cam


def read_frames(dump):
    frames = {}
    with open(os.path.join(dump, "frames.txt")) as f:
        for line in f:
            p = line.split()
            if len(p) >= 2 and p[1].startswith("frame="):
                frames[int(p[0])] = int(p[1].split("=")[1])
    return frames


def read_hen_draws(log):
    """frame -> liste von Huhn-Zeichnungen (alle Kostueme 0067..0070)."""
    draws = {}
    draw = re.compile(
        r"^F=(\d+) DRAW kostuem actor=(\d+) costume=0*(\d+) cel=(-?\d+) "
        r"hd=\((-?\d+),(-?\d+)\) 8bit=\((-?\d+),(-?\d+)\) blit=(-?\d+)x(-?\d+)")
    with open(log, errors="replace") as f:
        for line in f:
            m = draw.match(line)
            if m:
                ff, actor, akos, cel, hx, hy, sx, sy, bw, bh = map(int, m.groups())
                if akos in HEN_COSTUMES:
                    draws.setdefault(ff, []).append(dict(
                        actor=actor, akos=akos, cel=cel,
                        hbox=(hx // 2, hy // 2, (hx + bw) // 2, (hy + bh) // 2),
                        sbox=(sx, sy, sx + max(1, bw // 4), sy + max(1, bh // 4))))
    return draws


def crop_box(mask, box):
    x0, y0, x1, y1 = box
    return mask[max(0, y0):max(0, y1), max(0, x0):max(0, x1)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump", required=True)
    ap.add_argument("--hd-state", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--bg", default=DEFAULT_BG)
    ap.add_argument("--out", default=HERE)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    cam = read_cam(a.dump)
    frames = read_frames(a.dump)
    draws = read_hen_draws(a.hd_state)
    shots = sorted(s for s in cam
                   if os.path.exists(os.path.join(a.dump, "h%05d.ppm" % s))
                   and os.path.exists(os.path.join(a.dump, "r%05d.ppm" % s)))
    n_h_only = len([s for s in cam if os.path.exists(os.path.join(a.dump, "h%05d.ppm" % s))]) - len(shots)

    bg_cache = {}

    def bg(camx, size):
        key = (camx, size)
        if key not in bg_cache:
            bg_cache[key] = load_bg(a.bg, camx, size)
        return bg_cache[key]

    rows = []
    for s in shots:
        sdX, sdTop = cam[s]
        f = frames[s]
        hd = arr(Image.open(os.path.join(a.dump, "h%05d.ppm" % s)))
        ref = arr(Image.open(os.path.join(a.dump, "r%05d.ppm" % s)))
        hb = bg(sdX, (1280, 960))
        rb_full = bg(sdX, (640, 480))
        rb = rb_full[:, :ref.shape[1]]
        # Fensternachweis: Median-Abweichung r gegen Hintergrund am Fenster sdX.
        med_r = float(np.median(np.max(np.abs(ref - rb), axis=2)))
        hfg = np.max(np.abs(hd - hb), axis=2) > THRESH
        rfg = np.max(np.abs(ref - rb), axis=2) > THRESH
        # Korrelation HD (halbiert) gegen 8 Bit ueber dem r-Streifen.
        hsmall = hd[::2, ::2, :].astype(np.float64)[:, :ref.shape[1], :]
        lum_h = hsmall.mean(axis=2).ravel()
        lum_r = ref.astype(np.float64).mean(axis=2).ravel()
        if lum_h.size == lum_r.size and lum_h.std() > 0 and lum_r.std() > 0:
            corr = float(np.corrcoef(lum_h, lum_r)[0, 1])
        else:
            corr = float("nan")
        mean_hd = float(hd.mean())
        hen = draws.get(f, [])
        hd_sum = 0
        r_sum = 0
        r_meas = 0
        details = []
        for d in hen:
            hpx = int(crop_box(hfg, d["hbox"]).sum())
            sx0, sy0, sx1, sy1 = d["sbox"]
            if sx0 >= ref.shape[1] or sx1 <= 0:
                rpx = -1  # ausserhalb des r-Streifens: nicht messbar
            else:
                rpx = int(crop_box(rfg, d["sbox"]).sum())
                r_sum += rpx
                r_meas += 1
                hd_sum += hpx
            details.append("a%d/c%04d/cel%d:h=%d,r=%d" % (d["actor"], d["akos"], d["cel"], hpx, rpx))
        rows.append(dict(
            shot=s, frame=f, sdX=sdX, sdTop=sdTop, r_width=ref.shape[1],
            med_r_vs_bg_at_sdX=round(med_r, 1), mean_hd=round(mean_hd, 1),
            corr_hd_r=round(corr, 4) if corr == corr else "",
            hen_count=len(hen), hen_measurable=r_meas,
            hen_hd_fg=hd_sum if r_meas else "",
            hen_r_fg=r_sum if r_meas else "",
            hen070_hd_fg=sum(int(crop_box(hfg, d["hbox"]).sum()) for d in hen if d["akos"] == 70),
            hen070_r_fg=sum((int(crop_box(rfg, d["sbox"]).sum()) if d["sbox"][0] < ref.shape[1] else 0)
                            for d in hen if d["akos"] == 70),
            details=";".join(details)))

    csv_path = os.path.join(a.out, "huhn41_%s.csv" % a.label)
    with open(csv_path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()) if rows else [])
        if rows:
            w.writeheader()
            w.writerows(rows)

    meas = [r for r in rows if r["hen_measurable"] and r["hen_measurable"] > 0]
    decision = [r for r in meas if r["hen_r_fg"] > 2000 and r["hen_hd_fg"] == 0]
    black = [r for r in rows if r["mean_hd"] < 1.0]
    lines = []
    lines.append("label=%s dump=%s" % (a.label, a.dump))
    lines.append("shots mit h+r: %d (h ohne r: %d), davon mit messbaren Hennen: %d" % (len(rows), n_h_only, len(meas)))
    lines.append("schwarze Bilder (mean<1): %d" % len(black))
    lines.append("Fenster sdX je Shot: " + "; ".join("%d=%d" % (r["shot"], r["sdX"]) for r in rows[:5]) + " ...")
    lines.append("r-Fensternachweis (Median vs bg@sdX): min=%.1f max=%.1f" % (
        min(r["med_r_vs_bg_at_sdX"] for r in rows), max(r["med_r_vs_bg_at_sdX"] for r in rows)))
    lines.append("ENTSCHEIDUNG: Frames mit 8-Bit-Huhnflaeche > 2000 px und HD-Huhnflaeche = 0: %d" % len(decision))
    for r in decision:
        lines.append("  shot=%d frame=%d sdX=%d r=%d hd=%d (%s)" % (r["shot"], r["frame"], r["sdX"], r["hen_r_fg"], r["hen_hd_fg"], r["details"]))
    if meas:
        lines.append("Huhn HD-Flaeche (messbare Frames): min=%d max=%d" % (
            min(r["hen_hd_fg"] for r in meas), max(r["hen_hd_fg"] for r in meas)))
        lines.append("Huhn 8-Bit-Flaeche (messbare Frames): min=%d max=%d" % (
            min(r["hen_r_fg"] for r in meas), max(r["hen_r_fg"] for r in meas)))
        lines.append("Kostuem 0070 HD-Flaeche: min=%d max=%d; 8-Bit(wenn im Streifen): min=%d max=%d" % (
            min(r["hen070_hd_fg"] for r in rows), max(r["hen070_hd_fg"] for r in rows),
            min(r["hen070_r_fg"] for r in rows), max(r["hen070_r_fg"] for r in rows)))
        cs = [r["corr_hd_r"] for r in meas if r["corr_hd_r"] != ""]
        lines.append("Korrelation HD/8Bit (messbare Frames): min=%.4f mittel=%.4f" % (min(cs), sum(cs) / len(cs)))
    txt_path = os.path.join(a.out, "messung_%s.txt" % a.label)
    with open(txt_path, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print("csv=%s txt=%s" % (csv_path, txt_path))


if __name__ == "__main__":
    main()
