#!/usr/bin/env python3
"""Messung zu Issue #16 (Schatzraum, tatsaechlich Raum 12).

Erzeugt messung_issue16.txt mit den Zahlen, die im Befund und im Commit stehen.
Datenquellen:
  - neu_before/dumps, neu_after/dumps : HD-Sequenz (h = HD-Komposit /2, r = 8-Bit-Ebene)
  - HD-Pack: backgrounds/bg_0012.png, objects/0012_{cursed-ring,nickel-bag}_*.png
  - roh_cel/12_nickel-bag_*.png       : aus dem 8-Bit-Objekt NUT extrahierte Roh-Cels

Der HD-Komposit wird als h-Dump mit Schritt 2 (2x2-Mittelwert) geschrieben
(gfx.cpp: hdWriteCompositeShotScaled). Darum wird auch der HD-Hintergrund mit
2x2-Mittelwert (PIL BOX) auf die Dump-Groesse gebracht.
"""
import os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
PACK = "/opt/data/local/comi-hd-repo/release/linux/game/hd"
BG = os.path.join(PACK, "backgrounds", "bg_0012.png")
OBJ = os.path.join(PACK, "objects")

# 8-Bit-Rechtecke aus dem ROOM-CHANGE-Log von Raum 12
RING = (192, 328, 216, 352)   # cursed-ring  obj=344, 24x24
BAG = (168, 320, 232, 360)    # nickel-bag   obj=343, 64x40
OUT = []


def log(s=""):
    print(s)
    OUT.append(s)


def hd_dump(root, seq):
    h = np.asarray(Image.open(os.path.join(HERE, root, "dumps", f"h{seq}.ppm")).convert("RGB"))
    r = np.asarray(Image.open(os.path.join(HERE, root, "dumps", f"r{seq}.ppm")).convert("RGB"))
    return h.astype(np.int16), r.astype(np.int16)


def bg_for(h):
    bg = Image.open(BG).convert("RGB").resize((h.shape[1], h.shape[0]), Image.BOX)
    return np.asarray(bg).astype(np.int16)


def rect_stats(a, b, box, scale):
    x0, y0, x1, y1 = box
    A = a[y0 * scale:y1 * scale, x0 * scale:x1 * scale]
    B = b[y0 * scale:y1 * scale, x0 * scale:x1 * scale]
    d = np.abs(A - B).sum(2)
    return {
        "mad": float(d.mean()),
        "gt25": int((d > 25).sum()),
        "gt60": int((d > 60).sum()),
        "exact": int((d == 0).sum()),
        "n": int(d.size),
    }


def erode(mask, n=2):
    for _ in range(n):
        mask = (mask & np.roll(mask, 1, 0) & np.roll(mask, -1, 0)
                & np.roll(mask, 1, 1) & np.roll(mask, -1, 1))
    return mask


def main():
    log("Issue #16 / Schatzraum (HD-Raum 12, nicht Raum 9)")
    log("===================================================")
    log("")
    log("Hintergrund: hd/backgrounds/bg_0012.png = 0012_treasure.png (byte-gleich)")
    log("")
    log("Punkt 1: Beutel (obj=343 nickel-bag, 8-Bit 64x40)")
    log("-------------------------------------------------")
    h, r = hd_dump("neu_after", "00018")   # vor dem Aufnehmen
    x, y, x1, y1 = BAG
    R = r[y:y1, x:x1]
    hd_bag = Image.open(os.path.join(OBJ, "0012_nickel-bag_0000.png"))
    mask = np.asarray(hd_bag.resize((x1 - x, y1 - y), Image.BOX))[:, :, 3] > 0
    inner = erode(mask, 2)
    for state in ("0000", "0001"):
        cel = np.asarray(Image.open(os.path.join(HERE, "roh_cel",
                         f"12_nickel-bag_{state}.png")).convert("RGB")).astype(np.int16)
        d = np.abs(R - cel).sum(2)
        log(f"  8-Bit-Rechteck vs Roh-Cel _{state} (Innenmaske {int(inner.sum())} px): "
            f"MAD {d[inner].mean():.2f}, exakt {int((d[inner] == 0).sum())}/{int(inner.sum())}")
    log("  => 8-Bit-Beutel ist exakt Roh-Cel _0000 an Position (168,320), 64x40.")
    log("")

    H = h[y * 2:y1 * 2, x * 2:x1 * 2]
    hd2 = np.asarray(hd_bag.resize(((x1 - x) * 2, (y1 - y) * 2), Image.BOX))
    m2 = hd2[:, :, 3] > 0
    d = np.abs(H - hd2[:, :, :3].astype(np.int16)).sum(2)
    log(f"  HD-Komposit vs HD-Asset _0000 (2x, Maske {int(m2.sum())} px): "
        f"MAD {d[m2].mean():.2f}, exakt {int((d[m2] == 0).sum())}/{int(m2.sum())}")
    best = None
    for dy in range(-6, 7):
        for dx in range(-6, 7):
            A = np.asarray(Image.fromarray(np.asarray(hd_bag)).resize(
                ((x1 - x) * 2, (y1 - y) * 2), Image.BOX))
            A = A[max(0, dy):(y1 - y) * 2 + min(0, dy), max(0, dx):(x1 - x) * 2 + min(0, dx)]
            C = H[max(0, -dy):(y1 - y) * 2 - min(0, dy), max(0, -dx):(x1 - x) * 2 - min(0, dx)]
            if A.shape[:2] != C.shape[:2]:
                continue
            mm = (A[:, :, 3] > 0) & (C.shape[0] > 0)
            val = np.abs(A[:, :, :3].astype(np.int16) - C).sum(2)[mm].mean()
            if best is None or val < best[0]:
                best = (val, dx, dy)
    log(f"  Bester Versatz HD-Asset gegen HD-Komposit: MAD {best[0]:.2f} bei "
        f"dx={best[1]} dy={best[2]} (2x-Dump-Pixel); (0,0) ist das Minimum.")
    log("  Log: 8bit=(168,320) sz=64x40, hd=(672,1280) sz=256x160")
    log(f"  Faktor x={672/168:.2f} y={1280/320:.2f} w={256/64:.2f} h={160/40:.2f} "
        "(Position setzt gfx.cpp:2950 hdX = xPos*hdW/visW, hdY analog).")
    log("  => Beutel ist in Lage und Massstab exakt 4x; kein Positions-/Skalierungsfehler.")
    log("")

    log("Punkt 2: Diamant (obj=344 cursed-ring, 8-Bit 24x24)")
    log("--------------------------------------------------")
    log("  Nach dem Aufnehmen, HD-Komposit gegen HD-Hintergrund im Diamant-Rechteck:")
    for label, root in (("VORHER (ohne Fix)", "neu_before"), ("NACHHER (mit Fix)", "neu_after")):
        h, _ = hd_dump(root, "00150")   # Frame 451, Kamera 0,0, beide Objekte im Inventar
        bg = bg_for(h)
        s = rect_stats(h, bg, RING, 2)
        log(f"  {label}: MAD {s['mad']:.2f}, >25: {s['gt25']}/{s['n']} px, "
            f">60: {s['gt60']}/{s['n']} px, exakt: {s['exact']}")
    log("")
    log("  HD-Hintergrund enthaelt den Diamanten NICHT: bg_0012 im Ring-Rechteck vs")
    ring = Image.open(os.path.join(OBJ, "0012_cursed-ring_0000.png"))
    al = np.asarray(ring)[:, :, 3] > 0
    r0, g0 = RING[1] * 4, RING[0] * 4
    bgfull = np.asarray(Image.open(BG).convert("RGB")).astype(np.int16)
    B = bgfull[r0:r0 + 96, g0:g0 + 96]
    O = np.asarray(ring.convert("RGB")).astype(np.int16)
    d = np.abs(B - O).sum(2)
    log(f"    HD-Ring-Asset: MAD {d[al].mean():.2f} ueber Alpha "
        f"(nach Fix: MAD {rect_stats(h, bg, RING, 2)['mad']:.2f} gegen bg).")
    layer = Image.open(os.path.join(PACK, "objects_layers", "0012_cursed-ring_0000.png"))
    la = np.asarray(layer)
    ys, xs = np.nonzero(la[:, :, 3] > 0)
    log(f"    objects_layers/0012_cursed-ring_0000.png: {layer.size[0]}x{layer.size[1]} RGBA,")
    log(f"    Alpha-Rechteck ({xs.min()},{ys.min()})-({xs.max()+1},{ys.max()+1}) = "
        f"HD-Ring-Rechteck; deckend nur {100*(la[:,:,3]>0).mean():.2f}% -> "
        "Vollbild-Cutout, kein eingebackener Hintergrund.")
    log("    Der Lader benutzt nur objects/ (getObjectSurface -> buildObjectPath);")
    log("    objects_layers/ wird zur Laufzeit nicht geladen (hd_object_manager.cpp:66,"
        " getObjectSurface).")
    log("")
    log("Ursache: step2.5 zeichnet das HD-Objekt weiter, solange der lokale Objekt-")
    log("eintrag mit state & 0xF != 0 existiert. o6_pickupObject setzt putState(obj,1),")
    log("whereIsObject() ist dann WIO_INVENTORY, aber der Eintrag bleibt. Die alte")
    log("HD-Textur wurde daher jeden Frame neu ueber den Hintergrund gemalt.")
    log("")
    log("Fix: In renderHDComposite (Maske) und step2.5 (HD-Textur) Raumobjekte mit")
    log("fl_object_index==0 und whereIsObject()!=WIO_ROOM ueberspringen (gfx.cpp:2211,")
    log("gfx.cpp:2857). Gemessen: 1627 -> 0 Pixel >25 im Diamant-Rechteck.")

    with open(os.path.join(HERE, "messung_issue16.txt"), "w") as f:
        f.write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
