#!/usr/bin/env python3
"""Issue 51o: Frische 8-Bit-Extraktion nur fuer Kostuem 0063 (LFLF 0013).

Verwendet unveraendert die Funktionen aus scripts/extract_costumes_fixed.py
(build_palette: Raum-Palette, decode_frame, get_room_palette) und denselben
Alpha-Fix-Block wie dort (Fuellindex 255 -> alpha 0, dominanter Index -> alpha 0,
Index 0 -> alpha 0), filtert aber auf LFLF_0013 / AKOS_0063.

Aufruf:
  /opt/data/local/comi-hd-repo/venv/bin/python \
    reports/konform/issue51o/extract_fresh_0063.py \
    /opt/data/local/comi-hd-repo/game/COMI.LA0 <output_dir>
"""
import os
import sys
import importlib.util
from pathlib import Path

import numpy as np
from PIL import Image

BASE = Path(__file__).resolve().parent
REPO = BASE.parents[2]
spec = importlib.util.spec_from_file_location(
    "extract_costumes_fixed", REPO / "scripts" / "extract_costumes_fixed.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

TARGET_LFLF = 13
TARGET_AKOS = 63


def main():
    if len(sys.argv) < 3:
        print("Usage: extract_fresh_0063.py <COMI.LA0> <output_dir>")
        sys.exit(1)
    game_path = sys.argv[1]
    output_dir = Path(sys.argv[2])
    output_dir.mkdir(parents=True, exist_ok=True)

    gameres = mod.open_game_resource(game_path)
    root = gameres.read_resources()
    frames = 0
    for t in root:
        for lflf in mod.get_rooms(t.children()):
            room_id = lflf.attribs.get("path", "unknown")
            parts = room_id.split("/")
            try:
                lflf_owner = int(parts[-1].split("_")[-1]) if len(parts) > 1 else 0
            except ValueError:
                continue
            if lflf_owner != TARGET_LFLF:
                continue
            room_palette = mod.get_room_palette(lflf)
            for akos in mod.sputm.findall("AKOS", lflf):
                akos_name = os.path.basename(akos.attribs.get("path", "unknown"))
                try:
                    akos_id = int(akos_name.split("_")[-1]) if "_" in akos_name else 0
                except ValueError:
                    continue
                if akos_id != TARGET_AKOS:
                    continue
                akhd = mod.akos_header_from_bytes(mod.sputm.find("AKHD", akos).data)
                akpl = mod.sputm.find("AKPL", akos)
                rgbs = mod.sputm.find("RGBS", akos)
                if not akpl:
                    continue
                palette, mode = mod.build_palette(
                    akpl.data, rgbs.data if rgbs else None, room_palette, akhd.codec)
                print("palette mode:", mode, "codec:", akhd.codec)
                akof_data = mod.sputm.find("AKOF", akos)
                if not akof_data:
                    continue
                akof_list = list(mod.akof_from_bytes(akof_data.data))
                akci = mod.sputm.find("AKCI", akos)
                akcd = mod.sputm.find("AKCD", akos)
                if not akci or not akcd:
                    continue
                for frame_idx in range(len(akof_list)):
                    cd_start, ci_start = akof_list[frame_idx]
                    cd_end = akof_list[frame_idx + 1][0] if frame_idx + 1 < len(akof_list) else len(akcd.data)
                    ci = akci.data[ci_start:ci_start + 8]
                    cd = akcd.data[cd_start:cd_end]
                    im, w, h, raw_indices = mod.decode_frame(akhd, ci, cd, palette, len(akpl.data))
                    if im is None:
                        continue
                    if raw_indices is not None:
                        non_fill = int(np.sum(raw_indices != 255))
                    else:
                        arr_rgb = np.array(im.convert("RGB"))
                        non_fill = int(np.sum(np.any(arr_rgb > 10, axis=2)))
                    if non_fill == 0:
                        continue
                    rgba = im.convert("RGBA")
                    arr_rgba = np.array(rgba)
                    if raw_indices is not None:
                        arr_rgba[raw_indices == 255, 3] = 0
                    arr_p = np.array(im)
                    unique, counts = np.unique(arr_p, return_counts=True)
                    total_px = arr_p.size
                    for idx_val, cnt in zip(unique, counts):
                        if cnt / total_px > 0.4:
                            arr_rgba[arr_p == idx_val, 3] = 0
                    arr_rgba[arr_p == 0, 3] = 0
                    name = f"LFLF_{lflf_owner:04d}_AKOS_{akos_id:04d}_aframe_{frame_idx}.png"
                    Image.fromarray(arr_rgba).save(output_dir / name)
                    frames += 1
    print("frames written:", frames, "->", output_dir)


if __name__ == "__main__":
    main()
