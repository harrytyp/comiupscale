#!/usr/bin/env python3
"""Issue #25 Befund 2: Raumbreite gegen Quellgrafik und HD-Datei messen.

Misst ohne Aenderung an den Daten:
- RMHD-Breite/Hoehe aus COMI.LA0 (Virt-Screen-Header des Raums)
- Breite/Hoehe des tatsaechlich dekodierten Hintergrundbilds
- Anzahl der 8-Pixel-Streifen in der BSTR/OFFS-Tabelle der SMAP-Daten
- Groesse der Quellgrafik im Extrakt und der HD-Datei

Aufruf aus dem Repo-Wurzelverzeichnis:
  .venv-upscale/bin/python reports/konform/issue25/measure_width.py
"""

import io
import logging
import struct
import sys
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "tools"))
logging.disable(logging.CRITICAL)

# NUTcracker schreibt beim Parsen viel auf stdout; das soll nicht in den Messbericht.
_REAL_STDOUT = sys.stdout
sys.stdout = io.StringIO()

from nutcracker.sputm.tree import open_game_resource
from nutcracker.sputm.room.pproom import get_rooms, read_room_settings, read_room
from nutcracker.sputm.preset import sputm

ROOMS = (40, 41, 42, 43)
EXTRACTS = (
    "extract-full", "extract-check", "extract-fix", "extract-fix2",
    "extract-fix3", "extract-fix4", "extract-probe",
)
WORK = Path("/opt/data/projects/comi-hd/work")


def strip_table(image):
    chunk = bytes(sputm.mktag(image.tag, image.data))
    schema = sputm.generate_schema(chunk)
    parsed = next(sputm(schema=schema).map_chunks(chunk))
    bstr = sputm.findpath("BSTR/WRAP", parsed)
    data = bstr.data
    assert data[:4] == b"OFFS", data[:4]
    offs_size = struct.unpack_from(">I", data, 4)[0]
    first_offset = struct.unpack_from("<I", data, 8)[0]
    count = (offs_size - 8) // 4
    return offs_size, first_offset, count


def main():
    results = []
    game = open_game_resource(str(REPO / "game" / "COMI.LA0"))
    root = list(game.read_resources())
    for tree in root:
        for lflf in get_rooms(tree.children()):
            rid = lflf.attribs.get("gid", 0)
            if rid not in ROOMS:
                continue
            header, _palette, _room, rmim = read_room_settings(lflf)
            smap = sputm.findpath("WRAP/SMAP", rmim)
            offs_size, first_offset, count = strip_table(smap)
            images = list(read_room(header, rmim))
            bg_size = images[0][1].size if images else None
            results.append((rid, header.width, header.height, bg_size,
                            offs_size, first_offset, count))

    sys.stdout = _REAL_STDOUT
    print("Raum | RMHD (Header) | BG dekodiert | OFFS-Groesse | erster Offset | Streifen | Streifen*8")
    print("-----+---------------+--------------+--------------+---------------+----------+-----------")
    for rid, w, h, bg, offs_size, first, count in results:
        print(f"{rid:4d} | {w:5d}x{h:<5d} | {bg[0]:5d}x{bg[1]:<5d} | {offs_size:12d} | {first:13d} | {count:8d} | {count * 8:9d}")
    print()
    print("Quellgrafik (Extrakte) und HD-Dateien (Produktionspack hd):")
    print("Raum | Quellgrafik (7 Extrakte) | HD-Datei | HD / Quelle")
    print("-----+--------------------------+----------+------------")
    for rid in ROOMS:
        sizes = set()
        for name in EXTRACTS:
            p = WORK / name / "backgrounds" / f"{rid:04d}_bg.png"
            if p.exists():
                sizes.add(Image.open(p).size)
        hd = sorted((REPO / "hd" / "backgrounds").glob(f"{rid:04d}_*.png"))
        hd_size = Image.open(hd[0]).size if hd else None
        src = sorted(sizes)[0] if len(sizes) == 1 else sizes
        ratio = (hd_size[0] / src[0], hd_size[1] / src[1]) if hd_size and isinstance(src, tuple) else None
        print(f"{rid:4d} | {str(src):24s} | {str(hd_size):8s} | {ratio}")
    print()
    print("Pruefung: HD-Breite == 4 * Quellbreite und Headerbreite == Quellbreite == Streifen*8")
    ok = True
    for rid, w, h, bg, offs_size, first, count in results:
        src_w = Image.open(WORK / "extract-full" / "backgrounds" / f"{rid:04d}_bg.png").size[0]
        hd_w = Image.open(sorted((REPO / "hd" / "backgrounds").glob(f"{rid:04d}_*.png"))[0]).size[0]
        row_ok = (w == src_w == bg[0] == count * 8) and (first == 8 + 4 * count) and hd_w == 4 * src_w
        ok = ok and row_ok
        print(f"Raum {rid}: {'OK' if row_ok else 'ABWEICHUNG'}")
    print("Gesamt:", "OK" if ok else "ABWEICHUNG")


if __name__ == "__main__":
    main()
