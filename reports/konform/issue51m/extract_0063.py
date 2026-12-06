#!/usr/bin/env python3
"""Issue 51m: SD-Cels von LFLF 0013 / AKOS 0063 gezielt neu extrahieren.

Nutzt die unveraenderten Decoder/Funktionen aus `scripts/extract_costumes_fixed.py`,
laeuft aber nur durch Raum 0013 und Kostuem 0063. Damit entstehen exakt die 84
Frames der Produktionsdateien `LFLF_0013_AKOS_0063_aframe_<cel>.png`, ohne die
rund 25.000 uebrigen Cels des Spiels zu schreiben.

Aufruf:
  /opt/data/local/comi-hd-repo/venv/bin/python \
    reports/konform/issue51m/extract_0063.py [COMI.LA0] [out_dir]

Ohne Argumente: /opt/data/local/comi-hd-repo/game/COMI.LA0 -> reports/konform/issue51m/sd
"""
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[3]
SCRIPTS = REPO / "scripts"
sys.path.insert(0, str(SCRIPTS))

from extract_costumes_fixed import (  # noqa: E402
    build_palette,
    decode_frame,
    get_room_palette,
)

sys.path.insert(0, str(REPO / "tools"))

from nutcracker.sputm.tree import open_game_resource  # noqa: E402
from nutcracker.sputm.costume.akos import (  # noqa: E402
    akos_header_from_bytes,
    akof_from_bytes,
)
from nutcracker.sputm.room.pproom import get_rooms  # noqa: E402
from nutcracker.sputm import preset  # noqa: E402

sputm = preset.sputm

GAME = sys.argv[1] if len(sys.argv) > 1 else "/opt/data/local/comi-hd-repo/game/COMI.LA0"
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else REPO / "reports/konform/issue51m/sd"
TARGET_ROOM = "0013"
TARGET_COSTUME = "0063"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    gameres = open_game_resource(GAME)
    root = gameres.read_resources()

    written = 0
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
                    akpl.data,
                    rgbs.data if rgbs else None,
                    room_palette,
                    akhd.codec,
                )
                akof_list = list(akof_from_bytes(sputm.find("AKOF", akos).data))
                akci = sputm.find("AKCI", akos)
                akcd = sputm.find("AKCD", akos)
                if not akci or not akcd:
                    continue

                parts = room_id.split("/")
                lflf_owner = int(parts[-1].split("_")[-1]) if len(parts) > 1 else 0
                akos_id = int(akos_name.split("_")[-1]) if "_" in akos_name else 0
                print(
                    "Raum %s / %s: codec %d, Palette %s, %d Frames"
                    % (room_id, akos_name, akhd.codec, mode, len(akof_list))
                )

                for frame_idx in range(len(akof_list)):
                    cd_start, ci_start = akof_list[frame_idx]
                    cd_end = (
                        akof_list[frame_idx + 1][0]
                        if frame_idx + 1 < len(akof_list)
                        else len(akcd.data)
                    )
                    ci = akci.data[ci_start : ci_start + 8]
                    cd = akcd.data[cd_start:cd_end]
                    im, w, h, raw_indices = decode_frame(
                        akhd, ci, cd, palette, len(akpl.data)
                    )
                    if im is None:
                        continue
                    non_fill = (
                        int(np.sum(raw_indices != 255))
                        if raw_indices is not None
                        else int(np.sum(np.any(np.array(im.convert("RGB")) > 10, axis=2)))
                    )
                    if non_fill <= 0:
                        continue

                    # Alpha-Regeln unveraendert aus extract_costumes_fixed.py.
                    arr_rgba = np.array(im.convert("RGBA"))
                    if raw_indices is not None:
                        arr_rgba[raw_indices == 255, 3] = 0
                    arr_p = np.array(im)
                    unique, counts = np.unique(arr_p, return_counts=True)
                    for idx_val, cnt in zip(unique, counts):
                        if cnt / arr_p.size > 0.4:
                            arr_rgba[arr_p == idx_val, 3] = 0
                    arr_rgba[arr_p == 0, 3] = 0

                    name = "LFLF_%04d_AKOS_%04d_aframe_%d.png" % (
                        lflf_owner,
                        akos_id,
                        frame_idx,
                    )
                    Image.fromarray(arr_rgba).save(OUT / name)
                    written += 1

    print("geschrieben: %d Frames -> %s" % (written, OUT))


if __name__ == "__main__":
    main()
