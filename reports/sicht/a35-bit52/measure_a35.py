#!/usr/bin/env python3
"""a35-bit52: #35 Cursorbereich A/B (Bit52 aus/an), Raum 9, gmove ohne Klick.

VOR den Laeufen festgelegt (Briefing-Schwellen):
- Cursorbereich aus dem Paar selbst: CURSOR_HD-Zeile im hd_state.log nach
  gmove 320 100 (mpos/hdPos/sz). Deckende Hand im HD-Asset 105 (320x224):
  BBox x108..171 y64..139 (BEFUND_35d, am installierten Asset nachgezaehlt:
  2768 px Alpha>=128). Messbox = diese BBox + 32 px Rand je Seite.
  Sekundaer: ganze Asset-Box (hdPos, 320x224).
- Primaermetrik: Pixel in der Messbox mit Summe |dRGB| > 75 zwischen
  h_aus und h_an (gleiche Frame-Indizes, nur wenn r_aus == r_an exakt).
- Schwelle: A-B > 200 px = "Ursache Ebenen-Reihenfolge: ja";
  < 20 px = "nein"; dazwischen offen melden.
- diff_share des gewaehlten Paars wie sicht.sh: r LANCZOS auf h-Groesse,
  Anteil Summe|dRGB| > 25. Korrelation wie build_pair.py.
- Kontrolle: rAB muss 0 sein (gleiche Szene); globaler hA/hB-Diff zeigt,
  ob Bit52 in der Szene ueberhaupt wirkt. Cursor-Anwesenheit: Anteil der
  Asset-Alpha==255-Pixel, wo h dem Asset-RGB auf <=25 folgt.

Aufruf: measure_a35.py <run-aus> <run-an> <asset105.png>
"""
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

GMOVE = (320, 100)
HAND_BBOX = (108, 171, 64, 139)  # x0,x1,y0,y1 im 320x224-Asset
Margin = 32


def load(p):
    return np.asarray(Image.open(p).convert("RGB")).astype(int)


def cursor_info(run: Path):
    log = (run / "hd_state.log").read_text(errors="replace")
    hits = []
    for line in log.splitlines():
        m = re.search(
            r"F=(\d+) CURSOR_HD obj=(\d+) mpos=\((\d+),(\d+)\) .*?hdPos=\((-?\d+),(-?\d+)\) sz=\((\d+)x(\d+)\)",
            line,
        )
        if m and (int(m.group(3)), int(m.group(4))) == GMOVE:
            hits.append(
                dict(frame=int(m.group(1)), obj=int(m.group(2)),
                     hdpos=(int(m.group(5)), int(m.group(6))),
                     sz=(int(m.group(7)), int(m.group(8))), line=line.strip())
            )
    frames = {}
    ftxt = run / "dumps" / "frames.txt"
    if ftxt.exists():
        for line in ftxt.read_text().splitlines():
            parts = line.split()
            if len(parts) >= 2 and parts[1].startswith("frame="):
                frames[int(parts[0])] = int(parts[1].split("=")[1])
    return hits, frames


def main():
    run_aus, run_an, asset_path = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    hits_aus, frames_aus = cursor_info(run_aus)
    hits_an, frames_an = cursor_info(run_an)
    print(f"CURSOR_HD gmove-Treffer aus={len(hits_aus)} an={len(hits_an)}")
    if not hits_aus or not hits_an:
        print("FEHLER: keine CURSOR_HD-Zeile mit mpos=320,100")
        return 1
    print("aus erste:", hits_aus[0]["line"])
    print("aus letzte:", hits_aus[-1]["line"])
    print("an  erste:", hits_an[0]["line"])
    print("an  letzte:", hits_an[-1]["line"])
    hx, hy = hits_aus[0]["hdpos"]
    # Beide Laeufe muessen dieselbe hdPos haben (gleicher gmove).
    assert (hx, hy) == hits_an[0]["hdpos"], (hits_aus[0]["hdpos"], hits_an[0]["hdpos"])
    x0h, x1h, y0h, y1h = HAND_BBOX
    box = (max(0, hx + x0h - Margin), hx + x1h + 1 + Margin,
           max(0, hy + y0h - Margin), hy + y1h + 1 + Margin)
    assetbox = (hx, hx + hits_aus[0]["sz"][0], hy, hy + hits_aus[0]["sz"][1])
    print(f"Messbox (Hand+{Margin}px) x{box[0]}..{box[1]-1} y{box[2]}..{box[3]-1} "
          f"px={ (box[1]-box[0])*(box[3]-box[2]) }")
    print(f"Assetbox gesamt x{assetbox[0]}..{assetbox[1]-1} y{assetbox[2]}..{assetbox[3]-1}")

    asset = np.asarray(Image.open(asset_path).convert("RGBA")).astype(int)
    alpha255 = asset[:, :, 3] >= 255

    idxs = sorted(set(frames_aus) & set(frames_an))
    usable = [i for i in idxs
              if frames_aus[i] >= hits_aus[0]["frame"] and frames_an[i] >= hits_an[0]["frame"]]
    print(f"Dump-Indizes gesamt={len(idxs)} nach_gmove_beidseitig={len(usable)}")

    def cnt75(a, b, bx):
        d = np.abs(a[bx[2]:bx[3], bx[0]:bx[1]] - b[bx[2]:bx[3], bx[0]:bx[1]]).sum(2)
        return int((d > 75).sum())

    rows = []
    for i in usable:
        fr = f"{i:05d}"
        ha = load(run_aus / "dumps" / f"h{fr}.ppm")
        hn = load(run_an / "dumps" / f"h{fr}.ppm")
        ra = load(run_aus / "dumps" / f"r{fr}.ppm")
        rn = load(run_an / "dumps" / f"r{fr}.ppm")
        r_exact = int((np.abs(ra - rn).sum(2) > 0).sum())
        d_ab = np.abs(ha - hn).sum(2)
        row = dict(
            idx=fr, r_exact_diff=r_exact,
            box75=cnt75(ha, hn, box), asset75=cnt75(ha, hn, assetbox),
            global75=int((d_ab > 75).sum()),
            mean_aus=float(ha.mean()), mean_an=float(hn.mean()),
        )
        rows.append(row)
        print(f"h{fr} rAB_exakt={r_exact} AB75_box={row['box75']} AB75_asset={row['asset75']} "
              f"AB75_global={row['global75']} mittel_aus={row['mean_aus']:.2f} mittel_an={row['mean_an']:.2f}")

    matched = [r for r in rows if r["r_exact_diff"] == 0]
    print(f"\nFrames mit r identisch (exakt 0): {len(matched)} von {len(rows)}")
    if matched:
        vals = [r["box75"] for r in matched]
        print(f"AB75_box ueber gematchte Frames: min={min(vals)} max={max(vals)} "
              f"erster={vals[0]}")
        chosen = matched[0]
        fr = chosen["idx"]
        ha = load(run_aus / "dumps" / f"h{fr}.ppm")
        hn = load(run_an / "dumps" / f"h{fr}.ppm")
        ra = load(run_aus / "dumps" / f"r{fr}.ppm")
        rn = load(run_an / "dumps" / f"r{fr}.ppm")
        for name, h, r in (("aus", ha, ra), ("an", hn, rn)):
            rs = np.asarray(Image.fromarray(r.astype(np.uint8)).resize(
                (h.shape[1], h.shape[0]), Image.LANCZOS)).astype(int)
            d = np.abs(h - rs).sum(2)
            korr = float(np.corrcoef(h.mean(2).ravel(), rs.mean(2).ravel())[0, 1])
            print(f"PAAR h{fr} {name}: diff_share={float((d > 25).mean()):.6f} "
                  f"abweichung={int((d > 25).sum())} korr_grau_ersatz={korr:.3f}")
            # Cursor-Anwesenheit gegen Asset (alpha==255 deckend)
            sub = h[hy:hy + asset.shape[0], hx:hx + asset.shape[1]]
            agree = (np.abs(sub - asset[:, :, :3]).sum(2) <= 25) & alpha255
            print(f"PAAR h{fr} {name}: asset_alpha255={int(alpha255.sum())} "
                  f"h_folgt_asset_bis25={int(agree.sum())} "
                  f"anteil={float(agree.sum()/alpha255.sum()):.4f}")
        print(f"WAHL Paar h{fr}/r{fr}: AB75_box={chosen['box75']} "
              f"AB75_asset={chosen['asset75']} AB75_global={chosen['global75']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
