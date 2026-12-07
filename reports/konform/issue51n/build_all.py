#!/usr/bin/env python3
"""Issue 51n: maskenbewusster Kandidat fuer ALLE 84 Frames von AKOS 0063.

Weg wie in BEFUND_51i/51m fuer Cel 67/57, hier fuer jeden Frame:

  1. 8-Bit-Cel direkt aus game/COMI.LA0 dekodieren (nutzt die Decoder/Apha-
     Regeln von scripts/extract_costumes_fixed.py).
  2. SD-Bild mit tRNS/Alpha als Upscale-Eingabe schreiben; scripts/
     upscale_esrgan.py fuellt den Fuellindex (Palette 255) vor dem Skalieren
     aus der Nachbarschaft auf (inpaint_mask_colour) und skaliert x4 mit
     RealESRGAN_x4plus_anime_6B.
  3. RGB aus dem maskenbewussten Upscale uebernehmen, Alpha-Silhouette der
     Produktion (hd/costumes/...png) beibehalten, RGB bei Alpha 0 auf 0.
  4. Kandidat nach reports/konform/issue51n/kandidat/ schreiben,
     Laufzeit/ok je Frame nach reports/konform/issue51n/progress.csv.

Das Produktionspack hd/ wird nur gelesen, nie beschrieben. Grosse Zwischen-PNGs
bleiben in reports/konform/issue51n/work/ und werden nicht committet.

Aufruf:
  /opt/data/local/comi-hd-repo/.venv-upscale/bin/python \
    reports/konform/issue51n/build_all.py [--limit N] [--max-seconds S] [--resume]

  --limit N        nur die ersten N noch offenen Frames
  --max-seconds S  nach dem Frame abbrechen, der S Wall-Clock-Sekunden
                   ueberschreitet (sauberer Teilstand)
  --resume         bereits in progress.csv als ok markierte Frames ueberspringen
"""
import argparse
import csv
import os
import re
import sys
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

BASE = Path(__file__).resolve().parent
REPO = BASE.parents[2]
SDL = BASE / "work" / "sd"
UPL = BASE / "work" / "up"
KAND = BASE / "kandidat"
WORK = BASE / "work"
PROGRESS = BASE / "progress.csv"
HD = REPO / "hd" / "costumes"
GAME = Path("/opt/data/local/comi-hd-repo/game/COMI.LA0")
FRAME = "LFLF_0013_AKOS_0063_aframe_%d.png"
TARGET_ROOM = "0013"
TARGET_COSTUME = "0063"

os.environ.setdefault("COMI_MODELS_DIR", "/opt/data/local/comi-hd-repo/models")
os.environ.setdefault("COMI_UPSCALE_DEVICE", "cpu")
os.environ.setdefault("COMI_UPSCALE_MODEL", "RealESRGAN_x4plus_anime_6B")
os.environ.setdefault("OMP_NUM_THREADS", "4")

for p in (str(REPO / "scripts"), str(REPO / "tools")):
    if p not in sys.path:
        sys.path.insert(0, p)

from extract_costumes_fixed import (  # noqa: E402
    build_palette,
    decode_frame,
    get_room_palette,
)
from nutcracker.sputm.tree import open_game_resource  # noqa: E402
from nutcracker.sputm.costume.akos import (  # noqa: E402
    akos_header_from_bytes,
    akof_from_bytes,
)
from nutcracker.sputm.room.pproom import get_rooms  # noqa: E402
from nutcracker.sputm import preset  # noqa: E402

sputm = preset.sputm

# Modell wird beim Import einmal geladen; danach nur noch upscale_image().
import upscale_esrgan  # noqa: E402


def decode_sd_frames():
    """Alle 84 SD-Cels von Raum 0013 / AKOS 0063 dekodieren und als RGBA-PNG
    (Alpha = Fuellindex 255 / dominanter Index / Index 0 transparent) ablegen."""
    SDL.mkdir(parents=True, exist_ok=True)
    gameres = open_game_resource(str(GAME))
    root = gameres.read_resources()
    written = []
    for t in root:
        for lflf in get_rooms(t.children()):
            room_id = lflf.attribs.get("path", "")
            if not room_id.split("/")[-1].endswith(TARGET_ROOM):
                continue
            room_palette = get_room_palette(lflf)
            for akos in sputm.findall("AKOS", lflf):
                akos_name = os.path.basename(akos.attribs.get("path", ""))
                if not akos_name.endswith(TARGET_COSTUME):
                    continue
                akhd = akos_header_from_bytes(sputm.find("AKHD", akos).data)
                akpl = sputm.find("AKPL", akos)
                rgbs = sputm.find("RGBS", akos)
                if not akpl:
                    continue
                palette, mode = build_palette(
                    akpl.data, rgbs.data if rgbs else None, room_palette, akhd.codec
                )
                akof_list = list(akof_from_bytes(sputm.find("AKOF", akos).data))
                akci = sputm.find("AKCI", akos)
                akcd = sputm.find("AKCD", akos)
                if not akci or not akcd:
                    continue
                print("Quelle: Raum %s / %s, codec %d, Palette %s, %d Frames"
                      % (room_id, akos_name, akhd.codec, mode, len(akof_list)))
                for frame_idx in range(len(akof_list)):
                    cd_start, ci_start = akof_list[frame_idx]
                    cd_end = (akof_list[frame_idx + 1][0]
                              if frame_idx + 1 < len(akof_list) else len(akcd.data))
                    ci = akci.data[ci_start:ci_start + 8]
                    cd = akcd.data[cd_start:cd_end]
                    im, w, h, raw_indices = decode_frame(
                        akhd, ci, cd, palette, len(akpl.data))
                    if im is None:
                        continue
                    non_fill = (int(np.sum(raw_indices != 255))
                                if raw_indices is not None
                                else int(np.sum(np.any(np.array(im.convert("RGB")) > 10, axis=2))))
                    if non_fill <= 0:
                        continue
                    arr_rgba = np.array(im.convert("RGBA"))
                    if raw_indices is not None:
                        arr_rgba[raw_indices == 255, 3] = 0
                    arr_p = np.array(im)
                    unique, counts = np.unique(arr_p, return_counts=True)
                    for idx_val, cnt in zip(unique, counts):
                        if cnt / arr_p.size > 0.4:
                            arr_rgba[arr_p == idx_val, 3] = 0
                    arr_rgba[arr_p == 0, 3] = 0
                    Image.fromarray(arr_rgba).save(SDL / (FRAME % frame_idx))
                    written.append(frame_idx)
    return sorted(written)


def nearest_fill(rgb, valid):
    holes = ~valid
    if not holes.any():
        return rgb
    _, labels = cv2.distanceTransformWithLabels(
        (holes * 255).astype(np.uint8), cv2.DIST_L2, 3, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(valid)
    lookup = np.zeros(int(labels.max()) + 1, dtype=np.int64)
    lookup[labels[ys, xs]] = np.arange(len(ys))
    out = rgb.copy()
    my, mx = np.nonzero(holes)
    src = lookup[labels[my, mx]]
    out[my, mx] = rgb[ys[src], xs[src]]
    return out


def build_candidate(cel, up_path, out_path):
    prod = np.asarray(Image.open(HD / (FRAME % cel)).convert("RGBA"))
    up = np.asarray(Image.open(up_path).convert("RGBA"))
    if prod.shape[:2] != up.shape[:2]:
        raise ValueError("Groesse Cel %d: Produktion %s vs Upscale %s"
                         % (cel, prod.shape, up.shape))
    rgb = up[..., :3].astype(np.uint8)
    valid = up[..., 3] == 255
    rgb = nearest_fill(rgb, valid)
    alpha = prod[..., 3].copy()
    out = np.dstack([rgb, alpha])
    out[alpha == 0, :3] = 0
    Image.fromarray(out, "RGBA").save(out_path)


def read_progress():
    done = set()
    rows = []
    if PROGRESS.exists():
        with open(PROGRESS, newline="") as fh:
            for row in csv.DictReader(fh):
                rows.append(row)
                if row.get("ok") == "1":
                    done.add(int(row["cel"]))
    return done, rows


def write_progress(rows):
    with open(PROGRESS, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["cel", "dauer_s", "ok"], lineterminator="\n")
        w.writeheader()
        for row in rows:
            w.writerow({"cel": row["cel"], "dauer_s": row["dauer_s"], "ok": row["ok"]})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--max-seconds", type=float, default=0.0)
    ap.add_argument("--resume", action="store_true")
    args = ap.parse_args()

    KAND.mkdir(parents=True, exist_ok=True)
    UPL.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)

    t_prog = time.time()
    cels = decode_sd_frames()
    print("SD-Cels: %d (%.1fs)" % (len(cels), time.time() - t_prog))

    done, rows = read_progress() if args.resume else (set(), [])
    rows_by_cel = {int(r["cel"]): r for r in rows}
    todo = [c for c in cels if c not in done]
    if args.limit:
        todo = todo[:args.limit]
    print("offen: %d Frames%s" % (len(todo), " (resume)" if args.resume else ""))

    t_start = time.time()
    for n, cel in enumerate(todo, 1):
        sd_path = SDL / (FRAME % cel)
        up_path = UPL / ("up%d.png" % cel)
        out_path = KAND / (FRAME % cel)
        t0 = time.time()
        ok = "1"
        try:
            upscale_esrgan.upscale_image(str(sd_path), str(up_path))
            build_candidate(cel, up_path, out_path)
        except Exception as exc:  # noqa: BLE001
            ok = "0"
            with open(WORK / "build_errors.log", "a") as fh:
                fh.write("cel %d: %r\n" % (cel, exc))
            print("FEHLER Cel %d: %r" % (cel, exc))
        dt = time.time() - t0
        row = {"cel": str(cel), "dauer_s": "%.3f" % dt, "ok": ok}
        rows_by_cel[cel] = row
        write_progress([rows_by_cel[c] for c in sorted(rows_by_cel)])
        print("[%d/%d] Cel %3d %6.1fs ok=%s" % (n, len(todo), cel, dt, ok))
        if n == 5:
            est = (time.time() - t_start) / n * len(todo)
            print("SCHAETZUNG nach 5 Frames: %.1fs pro Frame, %.1fs (%.1f min) fuer %d offene Frames"
                  % ((time.time() - t_start) / n, est, est / 60.0, len(todo)))
        if args.max_seconds and (time.time() - t_start) > args.max_seconds:
            print("ZEITBUDGET erreicht: nach %d Frames abgebrochen (%.1fs)"
                  % (n, time.time() - t_start))
            break

    total = len([r for r in rows_by_cel.values() if r["ok"] == "1"])
    print("fertig: %d/%d Frames ok, progress.csv aktualisiert" % (total, len(cels)))


if __name__ == "__main__":
    main()
