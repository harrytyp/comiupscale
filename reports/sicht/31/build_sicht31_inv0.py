#!/usr/bin/env python3
"""inv0: Sichtpaar #31 aus dem Raum-41-Lauf mit geschlossenem Inventar.

Quelle: _measure_archive/inv0/raum41/pair/h064.ppm + r064.ppm (gleicher Frame,
HD-Auto-Shot 64, cam398; Lauf via harness/start_room_inv0.sh 41,
HD_LOAD_SLOT=16 + HD_JUMP_ROOM=41 + HD_HIDE_UI=1, invActive nur 0).
Verfahren wie build_sicht28.py: HD auf r-Breite zuschneiden, r auf HD-Groesse
skalieren, Diff >25 zaehlen, Anzeige 1280 px breit. Zahlen auf voller Aufloesung.
Aufruf: python3 build_sicht31_inv0.py   (aus reports/sicht/31/)
Danach index.html nicht von Hand, sondern mit autopilot/sicht_html.py bauen.
Die aelteren Raum-40-Dateien (8bit/hd/diff.png) bleiben unangetastet.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parent
REPO = OUT.parents[2]
PAIR = REPO / "_measure_archive" / "inv0" / "raum41" / "pair"
VIEW_W = 1280


def main():
    h = Image.open(PAIR / "h064.ppm").convert("RGB")
    r = Image.open(PAIR / "r064.ppm").convert("RGB")
    breite = int(r.width * (h.width / 640.0))
    hc = h.crop((0, 0, breite, h.height)) if breite <= h.width else h
    rs = r.resize(hc.size, Image.LANCZOS)
    ha, ra = np.asarray(hc).astype(int), np.asarray(rs).astype(int)
    d = np.abs(ha - ra).sum(2)
    korr = float(np.corrcoef(np.asarray(hc.convert("L"), float).ravel(),
                              np.asarray(rs.convert("L"), float).ravel())[0, 1])
    abw = int((d > 25).sum())
    diff_share = float((d > 25).mean())

    def view(im):
        return im.resize((VIEW_W, round(im.height * VIEW_W / im.width)), Image.LANCZOS)
    hv, rv = view(hc), view(rs)
    dv = np.abs(np.asarray(hv).astype(int) - np.asarray(rv).astype(int)).sum(2)
    rgb = np.zeros((*dv.shape, 3), np.uint8)
    m = dv > 25
    rgb[m] = (255, 60, 60)
    rgb[~m] = (np.asarray(hv)[~m] * 0.25).astype(np.uint8)
    hv.save(OUT / "inv0_hd.png")
    rv.save(OUT / "inv0_8bit.png")
    Image.fromarray(rgb).save(OUT / "inv0_diff.png")

    zeilen = [
        "inv0 Raum41: basis=h064.ppm/r064.ppm (cam398, gleicher Frame, "
        "harness/start_room_inv0.sh 41, Lane-Binary scummvm/fork/build-x11)",
        f"korrelation={korr:.3f}",
        f"abweichung_pixel={abw}",
        f"diff_share={diff_share:.6f}",
        f"mittel_diff={float(d.mean()):.2f}",
        "invActive im Lauf: nur invActive=0, 40 Frames Raum 41 (Kriterium: >=15)",
    ]
    (OUT / "inv0_messung.txt").write_text("\n".join(zeilen) + "\n")

    mess = OUT / "messung.txt"
    alt = mess.read_text() if mess.exists() else ""
    if "inv0 Raum41" not in alt:
        mess.write_text(alt.rstrip("\n") + "\n" + "\n".join(zeilen) + "\n")

    meta = json.loads((OUT / "meta.json").read_text())
    if not any(p.get("hd") == "inv0_hd.png" for p in meta.get("paare", [])):
        meta.setdefault("paare", []).append({
            "caption": "Raum 41 inv0: Lauf mit geschlossenem Inventar ab Frame 1 "
                       "(harness/start_room_inv0.sh 41), h064/r064 cam398",
            "8bit": "inv0_8bit.png", "hd": "inv0_hd.png", "diff": "inv0_diff.png"})
        meta["findings"].append(
            f"inv0-Nachtrag: Raum-41-Lauf ueber Spielstand + startScene-Sprung "
            f"(HD_LOAD_SLOT=16, HD_JUMP_ROOM=41, HD_HIDE_UI=1) liefert invActive "
            f"ausschliesslich 0 und 40 Frames; Paar h064/r064 Korrelation "
            f"{korr:.3f}, abweichung_pixel={abw} (diff>25, volle Aufloesung). "
            f"Zahlen: BEFUND_inv0.md.")
        (OUT / "meta.json").write_text(
            json.dumps(meta, indent=1, ensure_ascii=False) + "\n")
    print("\n".join(zeilen))


if __name__ == "__main__":
    main()
