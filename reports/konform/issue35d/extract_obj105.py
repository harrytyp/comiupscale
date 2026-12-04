#!/usr/bin/env python3
"""Issue #35d: Objekt 105 (system-cursor-icon, Raum 3) direkt aus den Spieldaten.

Packt alle Bildindizes aus IMHD/IMAG/WRAP/OFFS/BOMP aus, schreibt sie in
Originalgroesse (80x56) und zusaetzlich auf 80x56 heruntergerechnet (identisch,
weil BOMP selbst 80x56 ist). Die Maske wird mit derselben Regel wie die
Extraktionspipeline als tRNS geschrieben.

Aufruf:
  COMI_GAME=/opt/data/local/comi-hd-final /opt/data/local/comi-hd-repo/.venv-upscale/bin/python \
      reports/konform/issue35d/extract_obj105.py
"""
import io
import logging
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'tools'))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'scripts'))
logging.disable(logging.CRITICAL)

import numpy as np
from PIL import Image

from nutcracker.sputm.tree import open_game_resource
from nutcracker.sputm.room.pproom import get_rooms, read_room_settings, read_objects
from nutcracker.sputm.room.proom import read_imhd_v8, read_room_background_v8
from nutcracker.sputm import preset
from mask_detect import room_mask_index, save_with_mask, mask_from_transparency

sputm = preset.sputm
GAME = os.environ.get('COMI_GAME', '/opt/data/local/comi-hd-final')
OUT = Path(__file__).resolve().parent / 'frames'
OUT.mkdir(parents=True, exist_ok=True)


def main():
    gameres = open_game_resource(os.path.join(GAME, 'COMI.LA0'))
    root = gameres.read_resources()
    for tree in root:
        for lflf in get_rooms(tree.children()):
            if lflf.attribs.get('gid') != 3:
                continue
            header, palette, room, _ = read_room_settings(lflf)
            objects = list(read_objects(header, room, 8))
            mask_idx, votes, total = room_mask_index(
                [o[2] for o in objects], palette=palette)
            print('Raum 3: Maske Index %s (%d von %d Objektbildern)' %
                  (mask_idx, votes, total))
            for path, name, im, ox, oy in objects:
                if not (path.endswith('/OBIM_0105') or name.startswith('system-cursor-icon')):
                    continue
                print('OBIM %s gid=%s size=%dx%d mask_index=%s' %
                      (name, path.rsplit('_', 1)[-1], im.width, im.height, mask_idx))
                stem = '0003_system-cursor-icon_%04d' % (int(name.rsplit('_', 1)[-1]))
                orig = OUT / (stem + '_orig.png')
                small = OUT / (stem + '_80x56.png')
                save_with_mask(im, orig, mask_idx, palette)
                im.resize((80, 56), Image.NEAREST).save(str(small),
                                                        transparency=mask_idx)
                a = np.array(im)
                pal = list(palette)
                counts = {int(v): int((a == v).sum()) for v in np.unique(a)}
                print('  %s: %dx%d index_counts=%s' %
                      (stem, im.width, im.height, counts))
                back = Image.open(orig)
                print('  -> %s, %s (tRNS=%s)' %
                      (orig.name, small.name, back.info.get('transparency')))
            return
    raise SystemExit('Objekt 105 in Raum 3 nicht gefunden')


if __name__ == '__main__':
    main()
