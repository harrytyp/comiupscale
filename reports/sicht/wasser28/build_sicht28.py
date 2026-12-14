#!/usr/bin/env python3
"""wasser28: Sichtpaar #28 aus vorhandenen Dumps (kein neuer Lauf ausser Gegenprobe).

Paare (h/r gleicher Frame, wie sicht.sh: h auf r-Breite zuschneiden, r auf
h-Groesse skalieren, x0=0 ist fuer alle gewaehlten Frames der beste Versatz):
 - Raum 40 heute (Fix aktiv, HD_DEBUG=0): h00070/r00070 + nativ r00071
 - Raum 41 heute (Fix aktiv, HD_DEBUG=0): h00070/r00070 + nativ r00071
 - Raum 40 Gegenprobe (Bit20, HD_REFRESH_ALWAYS=1048576): h00070/r00070 + h00071
Anzeige-Bilder auf 1280 px Breite skaliert; Messzahlen in messung_wasser28.txt
stehen auf voller 2560er-Aufloesung (diff >25 wie sicht.sh/audit.py).
Aufruf: python3 build_sicht28.py   (aus reports/sicht/wasser28/)
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parent
BASE = OUT.parents[1] / "konform" / "issue28" / "heute"
VIEW_W = 1280


def load(run, kind, idx):
    return Image.open(BASE / run / "dumps" / f"{kind}{idx:05d}.ppm").convert("RGB")


def pair(run, idx, prefix):
    h = load(run, "h", idx)
    r = load(run, "r", idx)
    breite = int(r.width * (h.width / 640.0))
    hc = h.crop((0, 0, breite, h.height)) if breite <= h.width else h
    rs = r.resize(hc.size, Image.LANCZOS)
    ha, ra = np.asarray(hc).astype(int), np.asarray(rs).astype(int)
    d = np.abs(ha - ra).sum(2)
    korr = float(np.corrcoef(np.asarray(hc.convert("L"), float).ravel(),
                              np.asarray(rs.convert("L"), float).ravel())[0, 1])
    # Anzeige
    def view(im):
        return im.resize((VIEW_W, round(im.height * VIEW_W / im.width)), Image.LANCZOS)
    hv, rv = view(hc), view(rs)
    dv = np.abs(np.asarray(hv).astype(int) - np.asarray(rv).astype(int)).sum(2)
    rgb = np.zeros((*dv.shape, 3), np.uint8)
    m = dv > 25
    rgb[m] = (255, 60, 60)
    rgb[~m] = (np.asarray(hv)[~m] * 0.25).astype(np.uint8)
    hv.save(OUT / f"{prefix}hd.png")
    rv.save(OUT / f"{prefix}8bit.png")
    Image.fromarray(rgb).save(OUT / f"{prefix}diff.png")
    return dict(run=run, idx=idx, korr=korr, abweichung=int((d > 25).sum()),
                diff_share=float((d > 25).mean()), mean_diff=float(d.mean()),
                crop_w=breite)


def frame_diff(run, a, b, kind="h"):
    ia, ib = load(run, kind, a), load(run, kind, b)
    if ia.size != ib.size:
        return f"{run} {kind}{a:05d}/{kind}{b:05d} Groessen differieren {ia.size} vs {ib.size}, kein Pixelvergleich"
    d = np.abs(np.asarray(ia).astype(int) - np.asarray(ib).astype(int)).sum(2)
    return (f"{run} {kind}{a:05d}-{kind}{b:05d} >25:{int((d > 25).sum())} >75:{int((d > 75).sum())}")


def main():
    rows = []
    rows.append(pair("heute40", 70, ""))
    rows.append(pair("heute41", 70, "raum41_"))
    rows.append(pair("gegenprobe40", 70, "gegenprobe40_"))
    # zweite Frames als Einzelbilder (Kontrast/Stabilitaet), gleicher Ausschnitt wie das Paar
    for run, idx, name in [("heute40", 71, "raum40_h00071.png"),
                           ("gegenprobe40", 71, "gegenprobe40_h00071.png")]:
        im, rim = load(run, "h", idx), load(run, "r", idx)
        breite = int(rim.width * (im.width / 640.0))
        if breite <= im.width:
            im = im.crop((0, 0, breite, im.height))
        im.resize((VIEW_W, round(im.height * VIEW_W / im.width)), Image.LANCZOS).save(OUT / name)
    # native r-Frames 70/71 je Raum (zwei r-Frames im selben Stand)
    for run, tag in [("heute40", "raum40"), ("heute41", "raum41")]:
        for idx in (70, 71):
            load(run, "r", idx).save(OUT / f"{tag}_r{idx:05d}_nativ.png")

    lines = []
    for r in rows:
        lines.append(f"PAAR {r['run']} h{r['idx']:05d}/r{r['idx']:05d}: korr={r['korr']:.3f} "
                     f"abweichung>25={r['abweichung']} diff_share={r['diff_share']:.6f} "
                     f"mittel={r['mean_diff']:.2f} crop_w={r['crop_w']}")
    for run in ("heute40", "heute41", "gegenprobe40"):
        lines.append(frame_diff(run, 70, 71, "h"))
        lines.append(frame_diff(run, 70, 71, "r"))
    lines += [
        "heute40 measure: bgareas=63 strip=3 refresh=3 refresh_bg_ohne_strip=0 changed_ohne_strip_summe=0",
        "heute41 measure: bgareas=284 strip=17 refresh=17 refresh_bg_ohne_strip=0 changed_ohne_strip_summe=0",
        "gegenprobe40 (HD_DEBUG=1048576) measure: bgareas=458 strip=60 refresh=458 "
        "refresh_bg_ohne_strip=398 changed_ohne_strip_summe=6608242 changed_ohne_strip_max=81175",
        "Schwelle vorher: Gegenprobe >200 px = empfindlich; <=20 px = untauglich, nicht schliessen.",
    ]
    (OUT / "messung_wasser28.txt").write_text("\n".join(lines) + "\n")
    main_row = rows[0]
    (OUT / "messung.txt").write_text(
        f"basis=h00070.ppm/r00070.ppm (heute40, Raum 40, Fix aktiv)\n"
        f"korrelation={main_row['korr']:.3f}\nabweichung_pixel={main_row['abweichung']}\n"
        f"diff_share={main_row['diff_share']:.6f}\n"
        f"Gegenprobe Bit20 Raum40: changed_ohne_strip_summe=6608242 (>200, empfindlich)\n"
        f"heute Raum40/41: changed_ohne_strip_summe=0\n")
    (OUT / "ausrichtung.txt").write_text(
        "sicher\n"
        f"gleicher Frame h00070.ppm/r00070.ppm, Korrelation {main_row['korr']:.3f}, "
        f"mittlere Differenz {main_row['mean_diff']:.2f}\n")

    meta = {
        "issue": "wasser28",
        "title": "COMI #28 Wasser Raum 40/41, Fix aktiv (HD_DEBUG=0) + Gegenprobe Bit20",
        "room": 40,
        "stand": "2026-12-14, Lane c5f38a87, Binary fork/build-x11",
        "findings": [
            "Raum 40 heute (Fix aktiv): measure_refresh bgareas=63 strip=3 refresh=3, refresh_bg_ohne_strip=0, changed_ohne_strip_summe=0 px (alte Reihe vorher: 1941854 px).",
            "Raum 41 heute (Fix aktiv): bgareas=284 strip=17 refresh=17, refresh_bg_ohne_strip=0, changed_ohne_strip_summe=0 px (alte Reihe: 3499197 -> 0).",
            "Gegenprobe Raum 40 mit HD_DEBUG=1048576 (Bit20 HD_REFRESH_ALWAYS, altes Verhalten): bgareas=458 strip=60 refresh=458, refresh_bg_ohne_strip=398, changed_ohne_strip_summe=6608242 px (>200 Schwelle = Messung empfindlich, alte Fehlerform in einem Lauf sichtbar).",
            "Sicht: Raum-40-Paar h00070/r00070 Korrelation 0.975; h70->h71 heute nur kleine Aenderung, in der Gegenprobe dagegen gross (Zahlen je Lauf in messung_wasser28.txt). Zwei native r-Frames je Raum (r00070/r00071) unten zum Vergleich. Gegenprobe-Paar ist ein HD-Ausschnitt (r 296 px breit, Versatz 0 = beste Korrelation), wie in sicht.sh zugeschnitten.",
            "Fix: gfx.cpp:1562-1566 - hdRefreshCleanBackground nur bei bgRedrawn oder refreshAlways (Bit20); ohne Streifenzeichnung bleibt die Vorlage unveraendert und wird nur verschoben.",
        ],
        "questions": [{
            "text": "Wasser in Raum 40/41 heute ohne die 8-Bit-Flacker-Flecken (0 px), Gegenprobe Bit20 zeigt 6608242 px - #28 damit schliessen?",
            "options": [
                "a) Ja: Gespraechsstand/Issue-Kommentar steht, #28 geschlossen (23 -> 22 offene Issues).",
                "b) Nein: Im Bild unten ist noch Wasserflackern sichtbar - Zahl nennen, Issue bleibt offen.",
            ],
        }],
        "paare": [
            {"caption": "Raum 41 heute, Fix aktiv (HD_DEBUG=0), h00070/r00070",
             "8bit": "raum41_8bit.png", "hd": "raum41_hd.png", "diff": "raum41_diff.png"},
            {"caption": "Gegenprobe Raum 40, Bit20 an (HD_DEBUG=1048576 = altes Verhalten), h00070/r00070 HD-Ausschnitt - Kontrast",
             "8bit": "gegenprobe40_8bit.png", "hd": "gegenprobe40_hd.png", "diff": "gegenprobe40_diff.png"},
        ],
        "bilder": [
            {"datei": "raum40_r00070_nativ.png", "caption": "Raum 40 heute: 8-Bit-Referenz r00070 (nativ 640x480)"},
            {"datei": "raum40_r00071_nativ.png", "caption": "Raum 40 heute: 8-Bit-Referenz r00071 (naechster Dump, gleicher Stand)"},
            {"datei": "raum40_h00071.png", "caption": "Raum 40 heute, Fix aktiv: HD h00071 (Folgeframe zu h00070 oben)"},
            {"datei": "raum41_r00070_nativ.png", "caption": "Raum 41 heute: 8-Bit-Referenz r00070 (nativ)"},
            {"datei": "raum41_r00071_nativ.png", "caption": "Raum 41 heute: 8-Bit-Referenz r00071 (naechster Dump, gleicher Stand)"},
            {"datei": "gegenprobe40_h00071.png", "caption": "Gegenprobe Raum 40 Bit20: HD h00071 (Folgeframe - Flackern gegen h00070 im Kontrastpaar)"},
        ],
    }
    (OUT / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
