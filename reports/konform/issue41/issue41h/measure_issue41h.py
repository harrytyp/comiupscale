#!/usr/bin/env python3
"""Issue #41h: Frame-Paar-Pruefung Raum 14 auf zeitweises Verschwinden.

Nur Lesen: PPM-Dumps, cam.txt/frames.txt und der HD-Zeichenlog des Laufs.
Geschrieben wird ausschliesslich in das Verzeichnis, in dem dieses Skript liegt.

Definitionen
------------
* Kamera je Aufnahme: cam.txt Spalte 2/3 (sdX, sdTop). Nur Paare mit gleicher
  Kamera werden gezaehlt.
* Hintergrund: game/hd/backgrounds/0014_fortbase.png, auf das jeweilige
  Fenster (sdX*4 .. sdX*4+2560) zugeschnitten und auf die Bildgroesse
  herunterskaliert. HD: 1280x960 (BOX), 8-Bit: 640x480 (BOX).
* Vordergrund = max. Kanaldifferenz zum Hintergrund > 16.
* "verschwunden" = in Frame N Vordergrund und in Frame N+1 Hintergrund.
* Huhn = Kostuem 0070. HD-Bounding-Box aus den DRAW-Zeilen des HD-Logs
  (hd=(x,y) blit=WxH, /2 fuer das 1280x960-Komposit). 8-Bit-Screenbox ist
  die im Log mitgeschriebene 8bit=(x,y)-Position plus Blitgroesse/4.

Wichtig: In diesem Dump liest r*.ppm ab Spalte 0 des 8-Bit-Puffers, waehrend
h*.ppm das Fenster ab sdX zeigt (HD_REF_WINDOW_ZERO-Debugstand des Vorgaengers).
Das Skript erkennt das je Aufnahme numerisch und schreibt die tatsaechliche
8-Bit-Fensterposition in die CSV. Ein direkter HD/8-Bit-Paarvergleich ist nur
moeglich, wenn beide Fenster gleich sind.
"""
import argparse
import csv
import os
import re

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
DEFAULT_DUMP = "/opt/data/projects/comi-hd/work/dumps/hd_seq/_run3_a41g"
DEFAULT_BG = os.path.join(REPO, "game", "hd", "backgrounds", "0014_fortbase.png")
DEFAULT_LOG = os.path.join(REPO, "run_a41g_c", "hd_state.log")
THRESH = 16
HEN_COSTUME = 70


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
    draws = {}
    if not os.path.exists(log):
        return draws
    draw = re.compile(
        r"^F=(\d+) DRAW kostuem .*costume=0*(\d+) cel=(-?\d+) "
        r"hd=\((-?\d+),(-?\d+)\) 8bit=\((-?\d+),(-?\d+)\) blit=(-?\d+)x(-?\d+)")
    with open(log, errors="replace") as f:
        for line in f:
            m = draw.match(line)
            if m and int(m.group(2)) == HEN_COSTUME:
                ff, akos, cel, hx, hy, sx, sy, bw, bh = map(int, m.groups())
                draws[ff] = dict(
                    akos=akos, cel=cel,
                    hbox=(hx // 2, hy // 2, (hx + bw) // 2, (hy + bh) // 2),
                    sbox=(sx, sy, sx + max(1, bw // 4), sy + max(1, bh // 4)))
    return draws


def row_cols(mask):
    yy, xx = np.where(mask)
    if not len(xx):
        return 0, None
    return int(len(xx)), (int(xx.min()), int(yy.min()), int(xx.max()), int(yy.max()))


def crop_box(mask, box):
    x0, y0, x1, y1 = box
    return mask[max(0, y0):max(0, y1), max(0, x0):max(0, x1)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump", default=DEFAULT_DUMP)
    ap.add_argument("--bg", default=DEFAULT_BG)
    ap.add_argument("--hd-state", default=DEFAULT_LOG)
    ap.add_argument("--out", default=HERE)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    cam = read_cam(a.dump)
    frames = read_frames(a.dump)
    draws = read_hen_draws(a.hd_state)
    shots = sorted(cam)
    r_win = {}

    hd = {}
    ref = {}
    hfg = {}
    rfg = {}
    for s in shots:
        sdX, sdTop = cam[s]
        hd[s] = arr(Image.open(os.path.join(a.dump, "h%05d.ppm" % s)))
        ref[s] = arr(Image.open(os.path.join(a.dump, "r%05d.ppm" % s)))
        # Tatsaechliches 8-Bit-Fenster: Kandidat 0 (Debugstand) oder sdX.
        cands = sorted(set((0, sdX)))
        scores = {}
        for c in cands:
            b = load_bg(a.bg, c, (640, 480))
            scores[c] = float(np.median(np.max(np.abs(ref[s] - b), axis=2)))
        r_win[s] = min(cands, key=lambda c: scores[c])
        hb = load_bg(a.bg, sdX, (1280, 960))
        rb = load_bg(a.bg, r_win[s], (640, 480))
        hfg[s] = np.max(np.abs(hd[s] - hb), axis=2) > THRESH
        rfg[s] = np.max(np.abs(ref[s] - rb), axis=2) > THRESH

    # Huhn-Positionen
    pos_rows = []
    for s in shots:
        f = frames[s]
        d = draws.get(f)
        if d:
            pos_rows.append(dict(shot=s, frame=f, costume="%04d" % d["akos"],
                                 cel=d["cel"], hd_box="%d,%d,%d,%d" % d["hbox"],
                                 screen_box="%d,%d,%d,%d" % d["sbox"],
                                 hd_fg_px=int(crop_box(hfg[s], d["hbox"]).sum()),
                                 r_fg_px=int(crop_box(rfg[s], d["sbox"]).sum())))
        else:
            pos_rows.append(dict(shot=s, frame=f, costume="", cel="", hd_box="",
                                 screen_box="", hd_fg_px=0, r_fg_px=0))
    with open(os.path.join(a.out, "hen_positionen_issue41h.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(pos_rows[0].keys()))
        w.writeheader()
        w.writerows(pos_rows)

    # Frame-Paare
    pair_rows = []
    for i in range(1, len(shots)):
        s0, s1 = shots[i - 1], shots[i]
        cam0, cam1 = cam[s0], cam[s1]
        same = cam0 == cam1
        row = dict(pair="%02d->%02d" % (s0, s1),
                   frame_n=frames[s0], frame_n1=frames[s1],
                   cam_n="%d,%d" % cam0, cam_n1="%d,%d" % cam1,
                   same_camera=int(same),
                   r_win_n=r_win[s0], r_win_n1=r_win[s1],
                   hd_dis="", hd_dis_box="", r_dis="", r_dis_box="",
                   hd_app="", hd_app_box="", r_app="", r_app_box="",
                   hen_hd_fg_n="", hen_hd_dis="", hen_r_fg_n="", hen_r_dis="")
        if same:
            hd_mask = hfg[s0] & ~hfg[s1]
            r_mask = rfg[s0] & ~rfg[s1]
            hd_app = (~hfg[s0]) & hfg[s1]
            r_app = (~rfg[s0]) & rfg[s1]
            n, box = row_cols(hd_mask)
            row.update(hd_dis=n, hd_dis_box="" if box is None else "%d,%d,%d,%d" % box)
            n, box = row_cols(r_mask)
            row.update(r_dis=n, r_dis_box="" if box is None else "%d,%d,%d,%d" % box)
            n, box = row_cols(hd_app)
            row.update(hd_app=n, hd_app_box="" if box is None else "%d,%d,%d,%d" % box)
            n, box = row_cols(r_app)
            row.update(r_app=n, r_app_box="" if box is None else "%d,%d,%d,%d" % box)
            d = draws.get(frames[s0])
            if d:
                row.update(hen_hd_fg_n=int(crop_box(hfg[s0], d["hbox"]).sum()),
                           hen_hd_dis=int(crop_box(hd_mask, d["hbox"]).sum()),
                           hen_r_fg_n=int(crop_box(rfg[s0], d["sbox"]).sum()),
                           hen_r_dis=int(crop_box(r_mask, d["sbox"]).sum()))
        pair_rows.append(row)
    with open(os.path.join(a.out, "paare_issue41h.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(pair_rows[0].keys()))
        w.writeheader()
        w.writerows(pair_rows)

    # Fenstervergleich als Bild (kein Erfolgsbeweis, sondern Datenlage)
    s = 10
    hsmall = Image.fromarray(hd[s].astype(np.uint8)).resize((640, 480), Image.BOX)
    rimg = Image.fromarray(ref[s].astype(np.uint8))
    canvas = Image.new("RGB", (640 * 2 + 12, 480 + 24), (0, 0, 0))
    canvas.paste(hsmall, (0, 24))
    canvas.paste(rimg, (652, 24))
    dr = ImageDraw.Draw(canvas)
    dr.text((4, 4), "shot 10 h*.ppm: HD-Komposit Fenster sdX=800", fill=(255, 255, 0))
    dr.text((656, 4), "shot 10 r*.ppm: 8-Bit liest Fenster 0 (Debugstand)", fill=(255, 255, 0))
    canvas.save(os.path.join(a.out, "fenster_vergleich_shot10.png"))

    # Zusammenfassung
    same_rows = [r for r in pair_rows if r["same_camera"]]
    hen_rows = [r for r in pos_rows if r["hd_box"]]
    cam_groups = {}
    for s in shots:
        cam_groups.setdefault(cam[s], []).append(s)
    lines = []
    lines.append("cam.txt-Zeilen: %d, frames.txt-Zeilen: %d" %
                 (len(cam), len(frames)))
    lines.append("Kameragruppen (sdX,sdTop): " +
                 "; ".join("%s: shots %d..%d (%d)" % (str(k), v[0], v[-1], len(v))
                           for k, v in sorted(cam_groups.items())))
    lines.append("gleiche-Kamera-Paare gezaehlt: %d von %d" % (len(same_rows), len(pair_rows)))
    lines.append("Huhn-Zeichenaufrufe auf dem Schirm (costume 0070): %d Frames" % len(hen_rows))
    if hen_rows:
        lines.append("Huhn-Screenbox (8bit aus Log): %s .. %s" %
                     (hen_rows[0]["screen_box"], hen_rows[-1]["screen_box"]))
        lines.append("Huhn-HD-Flaechenpixel je Frame: min=%d max=%d Summe=%d" % (
            min(r["hd_fg_px"] for r in hen_rows), max(r["hd_fg_px"] for r in hen_rows),
            sum(r["hd_fg_px"] for r in hen_rows)))
        lines.append("Huhn-8bit-Flaechenpixel je Frame (Fenster 0): min=%d max=%d Summe=%d" % (
            min(r["r_fg_px"] for r in hen_rows), max(r["r_fg_px"] for r in hen_rows),
            sum(r["r_fg_px"] for r in hen_rows)))
    hn = [r["hen_hd_dis"] for r in same_rows if r["hen_hd_dis"] != ""]
    rn = [r["hen_r_dis"] for r in same_rows if r["hen_r_dis"] != ""]
    lines.append("Huhn-Flaeche, in N Huhn und in N+1 Hintergrund (gleiche Kamera):")
    lines.append("  HD: max=%s Summe=%s" % (max(hn) if hn else "-", sum(hn)))
    lines.append("  8bit: max=%s Summe=%s" % (max(rn) if rn else "-", sum(rn)))
    lines.append("Ganzbild-Vordergrund->Hintergrund (gleiche Kamera):")
    lines.append("  HD: max=%d bei %s; 8bit: max=%d bei %s" % (
        max(r["hd_dis"] for r in same_rows),
        max(same_rows, key=lambda r: r["hd_dis"])["pair"],
        max(r["r_dis"] for r in same_rows),
        max(same_rows, key=lambda r: r["r_dis"])["pair"]))
    lines.append("8-Bit-Fenster je Aufnahme: " + "; ".join(
        "shot %d=%d" % (s, r_win[s]) for s in shots))
    with open(os.path.join(a.out, "zusammenfassung_issue41h.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
