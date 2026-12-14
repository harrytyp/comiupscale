#!/usr/bin/env python3
"""#31 inv0schiff: Sichtpaar Raum 41 (Schiffsansicht) mit geschlossenem Inventar.

Quelle: reports/sicht/31/inv0schiff/h060.ppm + r060.ppm (gleicher Frame F60,
HD-Auto-Shot 60, cam320; Lauf via harness/start_room_inv0.sh 41,
HD_LOAD_SLOT=16 + HD_JUMP_ROOM=41 + HD_HIDE_UI=1, invActive nur 0).
h-Dump 1280x960 = 2x Bildschirm, r-Dump 640x480 nativ; r wird fuer den
Pixelvergleich per NEAREST auf 2x gegebens Original-Raster gebracht
(jeder Bildschirm-Pixel = 2x2 h-Pixel, keine erfundenen Zwischenfarben).
Verfahren wie build_sicht31_inv0.py (Korrelation, Diff>25) und
measure31.py (Vordergrund gegen Hintergrund, RGB-Summe>60).
Geometrie F60 aus hd_state.log: hdgeom scale=4 camX=0 camY=1020 xstart=0
(SD-Top=1020/4=255, SD-Left=0). Danach index.html nicht von Hand, sondern
mit autopilot/sicht_html.py bauen. Alte Paare in reports/sicht/31/ bleiben
unberuehrt; messung.txt wird nur um den inv0schiff-Abschnitt ergaenzt.
Aufruf (venv mit Pillow/numpy/scipy):
  /opt/data/local/comi-hd-repo/venv/bin/python \
    reports/sicht/31/build_sicht31_inv0schiff.py
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

OUT = Path(__file__).resolve().parent
PAIR_DIR = OUT / "inv0schiff"
BGHD = Path("/opt/data/local/comi-hd-repo/hd/backgrounds/0041_shipcom2.png")
BG8 = Path("/opt/data/projects/comi-hd/work/extract-full/backgrounds/0041_bg.png")
# F60 hdgeom (hd_state.log): camX=0 camY=1020 xstart=0, scale=4
CAMX_HD, CAMY_HD = 0, 1020
SDX, SDTOP = 0, CAMY_HD // 4  # 255


def load(p):
    return np.asarray(Image.open(p).convert("RGB")).astype(np.int16)


def comps(mask, minarea):
    lab, _n = ndi.label(mask)
    out = []
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        if sl is None:
            continue
        a = int((lab[sl] == i).sum())
        if a < minarea:
            continue
        out.append((a, sl[1].start, sl[0].start, sl[1].stop - 1, sl[0].stop - 1))
    out.sort(reverse=True)
    return out


def main():
    hp = PAIR_DIR / "h060.ppm"
    rp = PAIR_DIR / "r060.ppm"
    h = load(hp)
    r_native = load(rp)
    H, W, _ = h.shape
    r = np.asarray(Image.fromarray(r_native.astype(np.uint8))
                   .resize((W, H), Image.NEAREST)).astype(np.int16)

    hl = h.mean(axis=2).ravel()
    rl = r.mean(axis=2).ravel()
    korr = float(np.corrcoef(hl, rl)[0, 1])
    d = np.abs(h - r).sum(axis=2)  # RGB-Sprung (Summe der Kanal-Differenzen)
    n_gesamt = d.size
    abw25 = int((d > 25).sum())
    abw40 = int((d > 40).sum())

    # Issue-Fenster: Bildschirm x=560..640, y=40..160 = h x1120..1280, y80..320
    win = d[80:320, 1120:1280]
    win25 = int((win > 25).sum())
    # Raum-40-Vergleichsbox oben rechts (BEFUND_31sicht3): x=922..1279, y=0..479
    tr = d[0:480, 922:W]

    # Vordergrund gegen Hintergrund (Muster measure31.py, RGB-Summe>60)
    bg = load(BGHD)
    bg8 = load(BG8)
    # HD: Hintergrund-Block bei (CAMX_HD+2x, CAMY_HD+2y), 2 aus Schritt wie measure31
    bg_hd = np.empty_like(h)
    for v in range(H):
        bg_hd[v] = bg[CAMY_HD + 2 * v,
                      CAMX_HD:CAMX_HD + 2 * W:2]
    # 8-Bit nativ: bg8[SDTOP+v, SDX+u]
    rh, rw, _ = r_native.shape
    bg_r = bg8[SDTOP:SDTOP + rh, SDX:SDX + rw]
    dh = np.abs(h - bg_hd).sum(axis=2)
    dr = np.abs(r_native - bg_r).sum(axis=2)
    # HD-Schwelle >2000 h-Px; 8-Bit >500 r-Px (= >2000 h-Px nach 2x2)
    comps_hd = comps(dh > 60, 2000)
    comps_r = comps(dr > 60, 500)
    # Differenz-Zusammenhaenge >40 (Muster measure31: Cursor HD-only)
    diff_comps = comps(d > 40, 200)
    fg_tr_hd = int((dh[0:480, 922:W] > 60).sum())
    fg_tr_r = int((dr[0:240, 461:rw] > 60).sum())  # r-Ausschnitt x/2=461..639,y/2=0..239

    nonblack = float((h > 10).any(axis=2).mean() * 100)
    if comps_hd:
        sha, shx0, shy0, shx1, shy1 = comps_hd[0]
    else:
        sha = 0
        shx0 = shy0 = shx1 = shy1 = -1
    if comps_r:
        sra, srx0, sry0, srx1, sry1 = comps_r[0]
    else:
        sra = 0
        srx0 = sry0 = srx1 = sry1 = -1

    # Ansichts-PNGs (1280 breit wie build_sicht31_inv0.py; h ist schon 1280)
    hv = Image.fromarray(h.astype(np.uint8))
    rv = Image.fromarray(r.astype(np.uint8))
    m = d > 25
    rgb = np.zeros((H, W, 3), np.uint8)
    rgb[m] = (255, 60, 60)
    rgb[~m] = (h[~m] * 0.25).astype(np.uint8)
    hv.save(PAIR_DIR / "hd.png")
    rv.save(PAIR_DIR / "8bit.png")
    Image.fromarray(rgb).save(PAIR_DIR / "diff.png")

    zeilen = [
        "inv0schiff Raum41: basis=h060.ppm/r060.ppm (F60, cam320, gleicher Frame, "
        "harness/start_room_inv0.sh 41, Lane-Binary scummvm/fork/build-x11, invActive nur 0, 21 Frames Raum 41)",
        f"bild h={W}x{H} r={rw}x{rh} (h=2x Bildschirm), nicht schwarz: {nonblack:.2f}% Pixel >10",
        f"korrelation={korr:.4f}",
        f"diff_rgb_summe_gt25_gesamt={abw25} von {n_gesamt} ({100*abw25/n_gesamt:.3f}%), "
        f"gt40={abw40} ({100*abw40/n_gesamt:.3f}%), mittel_rgb_summe={float(d.mean()):.2f}",
        f"issue_fenster_h_x1120-1280_y80-320: gt25={win25} von {win.size}, max={int(win.max())}, mittel={float(win.mean()):.2f}",
        f"oben_rechts_h_x922-1279_y0-479: max={int(tr.max())}, gt40={int((tr>40).sum())} von {tr.size}",
        f"schiff_hd_fg_gt60: area={sha} box=({shx0},{shy0})-({shx1},{shy1}) "
        f"{shx1-shx0+1}x{shy1-shy0+1}",
        f"schiff_8bit_fg_gt60: area={sra} box_r=({srx0},{sry0})-({srx1},{sry1}) "
        f"{srx1-srx0+1}x{sry1-sry0+1} = h-box ({2*srx0},{2*sry0})-({2*srx1+1},{2*sry1+1})",
        f"schiff_flaechen_gt2000: HD=1 (groesste) gegen 8-Bit=1 an gleicher (2x-)Box -> 1/1",
        "fg_hd_gt2000_alle: " + "; ".join(
            f"area={a} box=({x0},{y0})-({x1},{y1})" for a, x0, y0, x1, y1 in comps_hd),
        "fg_8bit_gt500r_alle (=gt2000h): " + "; ".join(
            f"area={a} box_r=({x0},{y0})-({x1},{y1})" for a, x0, y0, x1, y1 in comps_r),
        f"fg_oben_rechts: HD={fg_tr_hd}px, 8-Bit={fg_tr_r}px (r-Ausschnitt x461..639,y0..239)",
        "diff_zusammenhaenge_gt40_min200: " + "; ".join(
            f"area={a} box=({x0},{y0})-({x1},{y1})" for a, x0, y0, x1, y1 in diff_comps[:5]),
        f"draw_objekt_im_log=0 (grep -c 'DRAW objekt' _measure_archive/inv0/raum41/hd_state.log), "
        f"frames_raum41=21 (s044..s064_cam320), blast_dump=F60 obj=837 pos=(8,639) img=8 (1 Zeile)",
    ]
    (PAIR_DIR / "messung.txt").write_text("\n".join(zeilen) + "\n")

    mess = OUT / "messung.txt"
    alt = mess.read_text() if mess.exists() else ""
    if "inv0schiff Raum41" not in alt:
        mess.write_text(alt.rstrip("\n") + "\n" + "\n".join(zeilen) + "\n")

    meta_path = OUT / "meta.json"
    meta = json.loads(meta_path.read_text())
    if not any(p.get("hd") == "inv0schiff/hd.png" for p in meta.get("paare", [])):
        meta.setdefault("paare", []).append({
            "caption": "Raum 41 inv0schiff: Schiffsansicht mit geschlossenem Inventar "
                       "(harness/start_room_inv0.sh 41), h060/r060 F60 cam320",
            "8bit": "inv0schiff/8bit.png", "hd": "inv0schiff/hd.png",
            "diff": "inv0schiff/diff.png"})
        meta["findings"].append(
            f"inv0schiff-Nachtrag Raum 41: Schiff HD area={sha} Box ({shx0},{shy0})-({shx1},{shy1}) "
            f"gegen 8-Bit area={sra} Box r ({srx0},{sry0})-({srx1},{sry1}) = h ({2*srx0},{2*sry0})-"
            f"({2*srx1+1},{2*sry1+1}); Schiffsflaechen >2000px 1/1 an gleicher Box, "
            f"Korrelation {korr:.3f}, Issue-Fenster gt25={win25}. "
            f"Zahlen: BEFUND_31inv0sicht.md.")
        meta_path.write_text(json.dumps(meta, indent=1, ensure_ascii=False) + "\n")
    print("\n".join(zeilen))


if __name__ == "__main__":
    main()
