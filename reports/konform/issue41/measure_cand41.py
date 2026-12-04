#!/usr/bin/env python3
"""Issue #41: 44 Kandidaten gegen Produktionspack messen (alpha=0 innen)."""
import io, os, sys, glob, csv
import numpy as np
from PIL import Image

REPO = '/opt/data/worktrees/comi-c'
sys.path.insert(0, os.path.join(REPO, 'tools'))
from nutcracker.sputm.costume.akos import akos_header_from_bytes, akof_from_bytes
from nutcracker.sputm import preset
sputm = preset.sputm
DUMP = os.path.join(REPO, 'dumps', 'LECF_0001')
PROD = '/opt/data/local/comi-hd-repo/comi-hd-final/hd/costumes'
CAND = '/opt/data/cache/scratch/opencode/cand41'

def load_akos(path):
    for el in sputm.map_chunks(open(path, 'rb').read()):
        if el.tag == 'AKOS':
            return el
    raise RuntimeError('kein AKOS ' + path)

def raw_frame(el, fi):
    akhd = akos_header_from_bytes(sputm.find('AKHD', el).data)
    akpl = sputm.find('AKPL', el)
    akof = list(akof_from_bytes(sputm.find('AKOF', el).data))
    akci = sputm.find('AKCI', el)
    akcd = sputm.find('AKCD', el)
    cs, cis = akof[fi]
    ce = akof[fi + 1][0] if fi + 1 < len(akof) else len(akcd.data)
    ci = akci.data[cis:cis + 8]
    cd = akcd.data[cs:ce]
    w = int.from_bytes(ci[0:2], 'little')
    h = int.from_bytes(ci[2:4], 'little')
    if akhd.codec == 1:
        from nutcracker.codex import bpp_cost
        return np.asarray(bpp_cost.decode1(w, h, len(akpl.data), io.BytesIO(cd), strict=False))
    if akhd.codec == 5:
        from nutcracker.codex import bomp
        out = bomp.decode_image(cd, w, h, fill_value=b'\xff')
        return np.frombuffer(out, dtype=np.uint8).reshape((h, w))
    if akhd.codec == 32:
        from nutcracker.codex import rle
        out = rle.decode_lined_rle(cd, w, h, verify=False)
        return np.frombuffer(out, dtype=np.uint8).reshape((h, w))
    return None

def to_raw(arr, raw_shape):
    rh, rw = raw_shape
    hh, hw = arr.shape[:2]
    if (hh, hw) == (rw * 4, rh * 4):
        im = Image.fromarray(arr).transpose(Image.TRANSPOSE)
    elif (hh, hw) == (rh * 4, rw * 4):
        im = Image.fromarray(arr)
    else:
        return None
    return np.array(im.resize((rw, rh), Image.NEAREST))

rows = []
cache = {}
for cand in sorted(glob.glob(os.path.join(CAND, '*.png'))):
    name = os.path.basename(cand)
    parts = name[:-4].split('_')
    owner = int(parts[1]); aid = int(parts[3]); fi = int(parts[5])
    key = (owner, aid)
    if key not in cache:
        cache[key] = load_akos(os.path.join(DUMP, 'LFLF_%04d' % owner, 'AKOS_%04d' % aid))
    raw = raw_frame(cache[key], fi)
    prod = np.array(Image.open(os.path.join(PROD, name)).convert('RGBA'))
    can = np.array(Image.open(cand).convert('RGBA'))
    a0 = to_raw(prod[:, :, 3], raw.shape)
    a1 = to_raw(can[:, :, 3], raw.shape)
    rgb = to_raw(can[:, :, :3], raw.shape)
    if a0 is None or a1 is None or rgb is None:
        print('SHAPE_FAIL', name)
        continue
    src_op = (raw != 255) & (raw != 0)
    luma = 0.299*rgb[:,:,0] + 0.587*rgb[:,:,1] + 0.114*rgb[:,:,2]
    hole0 = int(((a0 == 0) & src_op).sum())
    hole1 = int(((a1 == 0) & src_op).sum())
    alpha0_all_0 = int((a0 == 0).sum())
    alpha0_all_1 = int((a1 == 0).sum())
    changed = a0 != a1
    added = (a0 == 0) & (a1 != 0)
    justified = added & src_op & (luma >= 100)
    unjust = added & ~(src_op & (luma >= 100))
    removed = (a0 != 0) & (a1 == 0)
    rows.append(dict(name=name, owner=owner, akos=aid, frame=fi,
        hole0=hole0, hole1=hole1, a0all=alpha0_all_0, a1all=alpha0_all_1,
        changed=int(changed.sum()), added=int(added.sum()),
        justified=int(justified.sum()), unjust=int(unjust.sum()),
        removed=int(removed.sum())))
    print('done', name, 'hole', hole0, '->', hole1, 'changed', int(changed.sum()))

print('SUMMARY', 'files', len(rows),
      'hole_before', sum(r['hole0'] for r in rows),
      'hole_after', sum(r['hole1'] for r in rows),
      'changed_files', sum(1 for r in rows if r['changed']),
      'added', sum(r['added'] for r in rows),
      'justified', sum(r['justified'] for r in rows),
      'unjust', sum(r['unjust'] for r in rows),
      'removed', sum(r['removed'] for r in rows),
      'alpha0_all_before', sum(r['a0all'] for r in rows),
      'alpha0_all_after', sum(r['a1all'] for r in rows))
os.makedirs(os.path.join(REPO, 'reports/konform/issue41'), exist_ok=True)
out = os.path.join(REPO, 'reports/konform/issue41/messung_kandidaten.csv')
with open(out, 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)
print('CSV', out)
