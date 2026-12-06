#!/usr/bin/env python3
"""Issue #52 (Lane comi-b): Brettsichtbarkeit je Dump des Messlaufs zaehlen.

Aufruf (aus reports/konform/issue52):
    python3 count_board.py

Daten:
  run_multi52/dumps/h*.ppm   HD-Komposition (1280x960, Faktor 2)
  run_multi52/dumps/r*.ppm   8-Bit-Referenz (variierende Breite <= 640)
  run_multi52/rooms.log      Dump-Indexbereiche je Raumwechsel

Vergleichsvorlage ist ein bekannt geoeffnetes Brett aus dem bereits
dokumentierten Lauf issue53/run_53m_slot99 (h00088, invActive=1, overlay
deferred). Das Brett (Objekt 114) liegt bei (0,0) 640x472 in
Spielkoordinaten, im HD-Dump also (0,0) 1280x944.

Ein Dump gilt als "Brett sichtbar", wenn die mittlere absolute
Kanalabweichung zur offenen Vorlage unter SCHWELLE liegt. Kalibrierung
aus denselben dokumentierten Laeufen: offen = 0, geschlossen = 49,8 (HD)
bzw. 53,2 (8-Bit); Schwelle 25 liegt dazwischen. Beide Ebenen werden
geprueft, weil das Brett auch als 8-Bit-Ebene im Composite landen kann.
"""
import glob
import os
import re
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.join(HERE, "run_multi52")
DUMPS = os.path.join(RUN, "dumps")
TPL_HD = os.path.join(HERE, "..", "issue53", "run_53m_slot99", "dumps", "h00088.ppm")
TPL_SD = os.path.join(HERE, "..", "issue53", "run_53m_slot99", "dumps", "r00088.ppm")
# Bekannt geschlossene Gegenprobe: Slot 60, Raum 11, vor der Taste i (53m).
CLOSED_HD = os.path.join(HERE, "..", "issue53", "run_53m_slot60", "dumps", "h00025.ppm")
CLOSED_SD = os.path.join(HERE, "..", "issue53", "run_53m_slot60", "dumps", "r00025.ppm")

SCHWELLE = 25.0
HD_H = 944          # 472 * 2
SD_H = 472
SD_W = 378          # Breite der offenen 8-Bit-Vorlage (Raum 14)


def arr(path):
    return np.asarray(Image.open(path).convert("RGB")).astype(np.int16)


def dist(a, tpl, h, w):
    h = min(h, a.shape[0], tpl.shape[0])
    w = min(w, a.shape[1], tpl.shape[1])
    d = np.abs(a[:h, :w] - tpl[:h, :w]).max(axis=2)
    return float(d.mean()), float(100.0 * (d > 40).mean())


def classify(path, tpl_hd, tpl_sd):
    a = arr(path)
    hd_mean, hd_gt = dist(a, tpl_hd, HD_H, 1280)
    sd_mean, sd_gt = dist(a, tpl_sd, SD_H, SD_W)
    return hd_mean, hd_gt, sd_mean, sd_gt


def transitions():
    """Liest rooms.log und liefert (label, a, b) je Dump-Fenster."""
    out = []
    cur = "9"
    for line in open(os.path.join(RUN, "rooms.log"), errors="ignore"):
        m = re.match(r"BOOT room(\d+).*dumps=(\d+)\.\.(\d+)", line)
        if m:
            cur = m.group(1)
            out.append(("Boot/Laden Raum %s" % cur, int(m.group(2)), int(m.group(3))))
            continue
        m = re.match(r"LAND\s+\d+ room (\d+).*dumps=(\d+)\.\.(\d+)", line)
        if m:
            ziel = m.group(1)
            out.append(("%s -> %s" % (cur, ziel), int(m.group(2)), int(m.group(3))))
            cur = ziel
    return out


def main():
    tpl_hd = arr(TPL_HD)
    tpl_sd = arr(TPL_SD)

    print("Vorlage offen HD : %s" % os.path.relpath(TPL_HD, HERE))
    print("Vorlage offen SD : %s" % os.path.relpath(TPL_SD, HERE))
    print("Schwelle mean_abs < %.1f" % SCHWELLE)
    print()

    # Kalibrierung / Gegenprobe.
    for name, path in [("Vorlage selbst (offen, HD)", TPL_HD),
                       ("Vorlage selbst (offen, SD)", TPL_SD),
                       ("bekannt geschlossen (HD)", CLOSED_HD),
                       ("bekannt geschlossen (SD)", CLOSED_SD)]:
        hd_m, hd_g, sd_m, sd_g = classify(path, tpl_hd, tpl_sd)
        print("KALIBRIERUNG %-28s HD mean=%6.2f gt40=%5.2f%%  SD mean=%6.2f gt40=%5.2f%%"
              % (name, hd_m, hd_g, sd_m, sd_g))
    print()

    files = sorted(glob.glob(os.path.join(DUMPS, "h*.ppm")))
    rows = []
    for p in files:
        idx = int(os.path.basename(p)[1:6])
        hd_m, hd_g, sd_m, sd_g = classify(p, tpl_hd, tpl_sd)
        board = (hd_m < SCHWELLE) or (sd_m < SCHWELLE)
        rows.append((idx, hd_m, hd_g, sd_m, sd_g, board))

    print("Einzelwerte (idx  HDmean  SDmean  brett):")
    for idx, hd_m, hd_g, sd_m, sd_g, board in rows:
        print("  %05d  %6.2f  %6.2f  %s" % (idx, hd_m, sd_m, "JA" if board else "nein"))
    print()

    by_idx = {r[0]: r for r in rows}
    print("| Uebergang | Dumps | davon Brett sichtbar |")
    print("|---|---:|---:|")
    tot = totb = 0
    detail = []
    fenster = transitions()
    letzter = max((b for _, _, b in fenster), default=0)
    if rows and letzter < rows[-1][0] + 1:
        fenster.append(("Nachlauf nach letztem Wechsel", letzter, rows[-1][0] + 1))
    for label, a, b in fenster:
        n = b - a
        nb = sum(1 for i in range(a, b) if i in by_idx and by_idx[i][5])
        tot += n
        totb += nb
        print("| %s | %d | %d |" % (label, n, nb))
        detail.append((label, a, b, nb))
    print("| **Summe** | **%d** | **%d** |" % (tot, totb))
    print()

    hvals = [r[1] for r in rows]
    svals = [r[3] for r in rows]
    if hvals:
        print("HD-Abstand zur offenen Vorlage: min=%.2f max=%.2f (alle Dumps)"
              % (min(hvals), max(hvals)))
        print("SD-Abstand zur offenen Vorlage: min=%.2f max=%.2f (alle Dumps)"
              % (min(svals), max(svals)))
    print("Dumps gesamt=%d, Brett sichtbar=%d" % (len(rows), sum(1 for r in rows if r[5])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
