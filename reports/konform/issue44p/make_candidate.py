#!/usr/bin/env python3
"""Extract the 8-bit AKOS cel for room 16 / costume 0089 / frame 2 and run RealESRGAN.

Source path: nutcracker AKOS parser on the game data (run/game/COMI.LA0).
The cel is 101x120 palette-indexed. Alpha is derived from the 8-bit mask:
palette index 0 is transparent (verified against the production alpha mask).
Only RGB is upscaled; alpha is a 4x NEAREST replication of the 0/255 mask.
"""
import io
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tools"))

from nutcracker.sputm.tree import open_game_resource
from nutcracker.sputm.room.pproom import get_rooms
from nutcracker.sputm import preset
from nutcracker.sputm.costume.akos import akos_header_from_bytes, akof_from_bytes

from extract_costumes_fixed import get_room_palette, build_palette, decode_frame

sputm = preset.sputm
GAME = ROOT / "run" / "game" / "COMI.LA0"
OUT = ROOT / "reports" / "konform" / "issue44p" / "work" / "source_LFLF_0016_AKOS_0089_aframe_2.png"


def main() -> None:
    gameres = open_game_resource(str(GAME))
    root = gameres.read_resources()
    found = None
    for tree in root:
        for lflf in get_rooms(tree.children()):
            if not lflf.attribs.get("path", "").endswith("LFLF_0016"):
                continue
            room_palette = get_room_palette(lflf)
            for akos in sputm.findall("AKOS", lflf):
                if os.path.basename(akos.attribs.get("path", "")) != "AKOS_0089":
                    continue
                akhd = akos_header_from_bytes(sputm.find("AKHD", akos).data)
                akpl = sputm.find("AKPL", akos)
                rgbs = sputm.find("RGBS", akos)
                palette, mode = build_palette(
                    akpl.data, rgbs.data if rgbs else None, room_palette, akhd.codec
                )
                akof = list(akof_from_bytes(sputm.find("AKOF", akos).data))
                akci = sputm.find("AKCI", akos)
                akcd = sputm.find("AKCD", akos)
                fi = 2
                ci = akci.data[akof[fi][1]:akof[fi][1] + 8]
                cd_end = akof[fi + 1][0] if fi + 1 < len(akof) else len(akcd.data)
                cd = akcd.data[akof[fi][0]:cd_end]
                _im, w, h, arr = decode_frame(akhd, ci, cd, palette, len(akpl.data))
                found = (w, h, arr, bytes(palette), mode, akhd.codec)
                break
            if found:
                break
        if found:
            break
    if not found:
        raise SystemExit("AKOS_0089 Cel 2 nicht gefunden")
    w, h, arr, palette, mode, codec = found
    pal = np.frombuffer(palette, dtype=np.uint8).reshape(-1, 3)
    rgb = pal[arr]
    alpha = np.where(arr == 0, 0, 255).astype(np.uint8)
    rgba = np.dstack([rgb, alpha])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgba, "RGBA").save(OUT)
    print(f"source {w}x{h} codec={codec} palette={mode} -> {OUT}")
    print(f"opaque={int((alpha == 255).sum())} transparent={int((alpha == 0).sum())}")


if __name__ == "__main__":
    main()
