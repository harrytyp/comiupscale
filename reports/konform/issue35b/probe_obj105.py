#!/usr/bin/env python3
"""Issue #35b: img_count der SD-Vorlage von obj 105 (system-cursor-icon).

Liest IMHD und OFFS aus COMI.LA0 (Raum 3). Damit laesst sich pruefen, ob der
im Trace geloggte Cursor-Bildindex (CURSOR_SET img=105 ... idx=2) im gueltigen
Bereich der Bildtabelle liegt. Offline, kein Spielstart.
"""
import os
import io
import sys
import struct
import contextlib

# Die nutcracker-Module schreiben beim Import einen DOBJ-Abzug nach stdout;
# fuer diesen Befund soll nur die obj-105-Zeile im Log stehen.
_buf = io.StringIO()
with contextlib.redirect_stdout(_buf):
    HERE = os.path.dirname(os.path.abspath(__file__))
    ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    from nutcracker.sputm.tree import open_game_resource
    from nutcracker.sputm.room.pproom import get_rooms
    from nutcracker.sputm.preset import sputm

GAME = '/opt/data/local/comi-hd-repo/release/linux/game/COMI.LA0'

game = open_game_resource(GAME)
for t in game.read_resources():
    for lflf in get_rooms(t.children()):
        if (lflf.attribs.get('gid', 0) or 0) != 3:
            continue
        room = sputm.find('ROOM', lflf) or sputm.find('RMDA', lflf)
        for obim in sputm.findall('OBIM', room):
            ih = sputm.find('IMHD', obim)
            if not ih:
                continue
            d = bytes(ih.data)
            name = d[:32].split(b'\0')[0].decode(errors='replace')
            version, image_count, x, y, w, h = struct.unpack_from('<IIIIII', d, 40)
            if name != 'system-cursor-icon':
                continue
            print('OBIM name=%s version=%d image_count=%d pos=(%d,%d) w=%d h=%d' %
                  (name, version, image_count, x, y, w, h))
            imag = sputm.find('IMAG', obim)
            wrap = sputm.find('WRAP', imag)
            offs = sputm.find('OFFS', wrap)
            od = bytes(offs.data)
            print('OFFS len=%d values=%s' %
                  (len(od), [struct.unpack_from('<I', od, i)[0]
                             for i in range(0, len(od), 4)]))
            print('gueltige Bildindizes: 0..%d' % (image_count - 1))
        break
