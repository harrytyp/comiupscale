#!/usr/bin/env python3
"""Messung zum Sichtpaar 51s (Raum 13, Nebel-Kostuem 0013_AKOS_0063).

Rechnet alles aus den Bildern in diesem Verzeichnis nach:
- Fenster (608,455)-(736,591) wie im Bericht vom 05.12. (reports/sicht/51/):
  RGB-Mittel (= dort als "Luma" berichtet: Altpaar 111,4 gegen 85,4),
  Luma 601, Anteil neutraler heller Pixel (R,G,B alle > 200).
- Groesster zusammenhaengender Cluster neutraler heller Pixel (>200)
  im ganzen HD-Bild und im Fenster (scipy.ndimage.label, 4-Nachbarschaft),
  mit RGB-Mittel-Abweichung gegen dieselbe Stelle in 8 Bit.
- Dieselbe Fensterrechnung fuer das Altpaar reports/sicht/51/ (falls vorhanden).
- Scan aller Dump-Paare desselben Laufs (SEQ unten), falls vorhanden:
  schreibt scan_window.csv; sonst werden die Maxima aus scan_window.csv gelesen.
  Staerkster Vergleichsframe = groester mittlerer Betrag der HD/8-Bit-Differenz
  im Fenster; daraus werden nebel_hd.png/nebel_8bit.png und nebel.png gebaut
  (falls die Dumps fehlen, aus den vorhandenen nebel_*.png dieses Verzeichnisses).

Ausgabe: messung.txt in diesem Verzeichnis.
"""
import csv
import glob
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

HERE = Path(__file__).resolve().parent
SEQ = Path("/opt/data/projects/comi-hd/work/dumps/hd_seq")
WIN = (608, 455, 736, 591)  # x0, y0, x1, y1 (exklusiv), 1280x960-Bilder


def load_rgb(path):
    return np.asarray(Image.open(path).convert("RGB")).astype(float)


def win_stats(hd, ref):
    x0, y0, x1, y1 = WIN
    hw, rw = hd[y0:y1, x0:x1], ref[y0:y1, x0:x1]
    def l601(c):
        return float((c[..., 0] * 0.299 + c[..., 1] * 0.587 + c[..., 2] * 0.114).mean())
    def neut(c):
        return float(((c[..., 0] > 200) & (c[..., 1] > 200) & (c[..., 2] > 200)).mean() * 100)
    return {
        "rgbmean_hd": float(hw.mean()), "rgbmean_ref": float(rw.mean()),
        "l601_hd": l601(hw), "l601_ref": l601(rw),
        "neut_hd": neut(hw), "neut_ref": neut(rw),
        "meanabs": float(np.abs(hw - rw).mean()),
        "hd_meanrgb": hw.reshape(-1, 3).mean(0), "ref_meanrgb": rw.reshape(-1, 3).mean(0),
    }


def largest_cluster(mask):
    lab, n = ndimage.label(mask)
    if n == 0:
        return 0, None, None
    sizes = ndimage.sum(mask, lab, range(1, n + 1))
    i = int(np.argmax(sizes)) + 1
    ys, xs = np.where(lab == i)
    return int(sizes[i - 1]), (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())), (lab == i)


def cluster_line(label, hd, ref, region=None):
    x0, y0, x1, y1 = WIN
    if region == "window":
        h, r = hd[y0:y1, x0:x1], ref[y0:y1, x0:x1]
        off = (x0, y0)
    else:
        h, r, off = hd, ref, (0, 0)
    mask = (h[..., 0] > 200) & (h[..., 1] > 200) & (h[..., 2] > 200)
    size, bbox, cmask = largest_cluster(mask)
    if size == 0:
        return f"{label}: 0 Pixel"
    dev = float(h[cmask].mean() - r[cmask].mean())
    bbox_abs = (bbox[0] + off[0], bbox[1] + off[1], bbox[2] + off[0], bbox[3] + off[1])
    return (f"{label}: {size} Pixel, bbox={bbox_abs}, "
            f"RGB-Mittel HD={h[cmask].mean():.2f} 8bit={r[cmask].mean():.2f} Abweichung={dev:+.2f}")


SRC = HERE / "seq" if (HERE / "seq").exists() else (HERE / "dumps_tmp" if (HERE / "dumps_tmp").exists() else SEQ)


def scan(basis_idx, hd_win_mean):
    hs = sorted(glob.glob(str(SRC / "h*.ppm")))
    rs = sorted(glob.glob(str(SRC / "r*.ppm")))
    if not hs or len(hs) != len(rs):
        return None
    # SEQ ist ein geteiltes Verzeichnis: ein fremder Lauf kann die Dumps ersetzen.
    # Nur scannen, wenn das Basis-Dump zum eigenen Paar (hd.png) passt.
    x0, y0, x1, y1 = WIN
    basis_ppm = SRC / f"h{basis_idx:05d}.ppm"
    if not basis_ppm.exists():
        return None
    if abs(float(load_rgb(basis_ppm)[y0:y1, x0:x1].mean()) - hd_win_mean) > 0.05:
        return None
    rows = []
    x0, y0, x1, y1 = WIN
    for hf, rf in zip(hs, rs):
        idx = int(Path(hf).stem[1:])
        h = load_rgb(hf)[y0:y1, x0:x1]
        r = np.asarray(Image.open(rf).convert("RGB").resize((1280, 960), Image.LANCZOS)).astype(float)[y0:y1, x0:x1]
        rows.append({
            "frame": idx, "diff": float(h.mean() - r.mean()),
            "meanabs": float(np.abs(h - r).mean()),
            "neut_hd": float(((h > 200).all(2)).mean() * 100),
            "neut_ref": float(((r > 200).all(2)).mean() * 100),
        })
    with open(HERE / "scan_window.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["frame", "diff", "meanabs", "neut_hd", "neut_ref"])
        w.writeheader(); w.writerows(rows)
    return rows


def read_scan_csv():
    p = HERE / "scan_window.csv"
    if not p.exists():
        return None
    with open(p) as f:
        return [{"frame": int(r["frame"]), "diff": float(r["diff"]), "meanabs": float(r["meanabs"]),
                 "neut_hd": float(r["neut_hd"]), "neut_ref": float(r["neut_ref"])} for r in csv.DictReader(f)]


def build_nebel_png(frame):
    hd_p, ref_p = HERE / "nebel_hd.png", HERE / "nebel_8bit.png"
    if not (hd_p.exists() and ref_p.exists()):
        h = Image.open(SRC / f"h{frame:05d}.ppm").convert("RGB")
        r = Image.open(SRC / f"r{frame:05d}.ppm").convert("RGB").resize(h.size, Image.LANCZOS)
        h.save(hd_p); r.save(ref_p)
    hd_im = Image.open(hd_p).convert("RGB")
    ref_im = Image.open(ref_p).convert("RGB")
    w, hh = hd_im.size
    strip = 44
    canvas = Image.new("RGB", (2 * w, hh + strip), (0, 0, 0))
    canvas.paste(hd_im, (0, strip)); canvas.paste(ref_im, (w, strip))
    d = ImageDraw.Draw(canvas)
    x0, y0, x1, y1 = WIN
    for ox in (0, w):
        d.rectangle([ox + x0, strip + y0, ox + x1 - 1, strip + y1 - 1], outline=(255, 0, 0), width=3)
    try:
        font = ImageFont.load_default(size=26)
    except TypeError:
        font = ImageFont.load_default()
    d.text((12, 8), f"HD Frame {frame} (h{frame:05d}.ppm) - Fenster rot", fill=(255, 255, 255), font=font)
    d.text((w + 12, 8), f"8-Bit Frame {frame} (r{frame:05d}.ppm)", fill=(255, 255, 255), font=font)
    canvas.save(HERE / "nebel.png")
    return load_rgb(hd_p), load_rgb(ref_p)


def main():
    old_m = (HERE / "messung.txt").read_text() if (HERE / "messung.txt").exists() else ""
    basis = next((l for l in old_m.splitlines() if l.startswith("basis=")), "basis=h00018.ppm/r00018.ppm")
    korr = next((l for l in old_m.splitlines() if l.startswith("korrelation=")), "")

    hd, ref = load_rgb(HERE / "hd.png"), load_rgb(HERE / "8bit.png")
    s = win_stats(hd, ref)
    lines = [basis]
    if korr:
        lines.append(korr)
    lines += [
        "messstelle=Fenster (608,455)-(736,591) wie Bericht 05.12., Bilder 1280x960",
        f"fenster_rgbmittel_hd={s['rgbmean_hd']:.2f} fenster_rgbmittel_8bit={s['rgbmean_ref']:.2f} "
        f"diff={s['rgbmean_hd'] - s['rgbmean_ref']:+.2f} (RGB-Mittel = 'Luma' des 05.12.-Berichts)",
        f"fenster_luma601_hd={s['l601_hd']:.2f} fenster_luma601_8bit={s['l601_ref']:.2f} diff={s['l601_hd'] - s['l601_ref']:+.2f}",
        f"fenster_neutral_hell_hd={s['neut_hd']:.3f}% fenster_neutral_hell_8bit={s['neut_ref']:.3f}% (R,G,B alle >200)",
        f"fenster_meanrgb_hd={s['hd_meanrgb'][0]:.1f}/{s['hd_meanrgb'][1]:.1f}/{s['hd_meanrgb'][2]:.1f} "
        f"8bit={s['ref_meanrgb'][0]:.1f}/{s['ref_meanrgb'][1]:.1f}/{s['ref_meanrgb'][2]:.1f}",
        cluster_line("groesster_cluster_ganzes_hd_bild", hd, ref),
        cluster_line("groesster_cluster_im_fenster", hd, ref, region="window"),
    ]

    old_hd, old_ref = HERE.parent / "51" / "hd.png", HERE.parent / "51" / "8bit.png"
    if old_hd.exists() and old_ref.exists():
        o = win_stats(load_rgb(old_hd), load_rgb(old_ref))
        lines += [
            f"altpaar_51_fenster_rgbmittel_hd={o['rgbmean_hd']:.2f} 8bit={o['rgbmean_ref']:.2f} diff={o['rgbmean_hd'] - o['rgbmean_ref']:+.2f}",
            f"altpaar_51_fenster_neutral_hell_hd={o['neut_hd']:.3f}% 8bit={o['neut_ref']:.3f}% (gleiche Definition >200 nachgerechnet)",
        ]

    import re
    m = re.search(r"h(\d+)\.ppm", basis)
    rows = scan(int(m.group(1)) if m else -1, s["rgbmean_hd"])
    quelle = "Dumps desselben Laufs (Fensterwert Basis-Dump prueft Zuordnung)"
    if rows is None:
        rows, quelle = read_scan_csv(), "scan_window.csv (Scan-Aufzeichnung dieses Laufs; SEQ-Dumps fehlen oder gehoeren zu anderem Lauf)"
    if rows:
        best_signed = max(rows, key=lambda r: r["diff"])
        best_abs = max(rows, key=lambda r: r["meanabs"])
        lines += [
            f"scan_frames={len(rows)} quelle={quelle}",
            f"scan_max_fenster_diff={best_signed['diff']:+.2f} bei Frame {best_signed['frame']} (kein Frame positiv, wenn max negativ)",
            f"scan_max_meanabsdiff={best_abs['meanabs']:.2f} bei Frame {best_abs['frame']} diff={best_abs['diff']:+.2f} "
            f"neut_hd={best_abs['neut_hd']:.3f}% neut_8bit={best_abs['neut_ref']:.3f}%",
            f"nebel_frame={best_abs['frame']} (h{best_abs['frame']:05d}.ppm/r{best_abs['frame']:05d}.ppm, groesster meanabs im Fenster)",
        ]
        nhd, nref = build_nebel_png(best_abs["frame"])
        ns = win_stats(nhd, nref)
        lines += [
            f"nebel_fenster_rgbmittel_hd={ns['rgbmean_hd']:.2f} 8bit={ns['rgbmean_ref']:.2f} diff={ns['rgbmean_hd'] - ns['rgbmean_ref']:+.2f}",
            f"nebel_fenster_neutral_hell_hd={ns['neut_hd']:.3f}% 8bit={ns['neut_ref']:.3f}%",
            cluster_line("nebel_groesster_cluster_ganzes_hd_bild", nhd, nref),
            cluster_line("nebel_groesster_cluster_im_fenster", nhd, nref, region="window"),
        ]
    else:
        lines.append("scan_hinweis=keine zum Paar passenden Dumps verfuegbar (SEQ ist geteilt, fremde Laeufe ersetzen ihn); Scan und nebel.png entfallen, Fenster-/Cluster-Werte oben gelten fuer das ausgestellte Paar")

    (HERE / "messung.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
