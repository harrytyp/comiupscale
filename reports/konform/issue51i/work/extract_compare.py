import sys, io, os, json
from pathlib import Path
sys.path.insert(0, str(Path('/opt/data/worktrees/comi-c/tools')))
import numpy as np
from PIL import Image
from nutcracker.sputm.tree import open_game_resource
from nutcracker.sputm.costume.akos import akos_header_from_bytes, akof_from_bytes, construct_palette
from nutcracker.sputm.room.pproom import get_rooms
from nutcracker.sputm import preset
sputm = preset.sputm

GAME='/opt/data/local/comi-hd-final/COMI.LA0'
OUT=Path('/opt/data/worktrees/comi-c/reports/konform/issue51i/work')

def room_palette(lflf):
    room=sputm.find('ROOM',lflf)
    if not room: return None
    pals=sputm.find('PALS',room)
    if not pals: return None
    wrap=sputm.find('WRAP',pals)
    if not wrap: return None
    apals=list(sputm.findall('APAL',wrap))
    if not apals: return None
    return list(apals[0].data)

def decode_idx(akhd, ci, cd, num_colors):
    w=int.from_bytes(ci[0:2],'little'); h=int.from_bytes(ci[2:4],'little')
    if akhd.codec==5:
        from nutcracker.codex import bomp
        out=bomp.decode_image(cd,w,h,fill_value=b'\xff')
        return np.frombuffer(out,dtype=np.uint8).reshape((h,w)),w,h
    raise SystemExit('codec %d'%akhd.codec)

gameres=open_game_resource(GAME); root=gameres.read_resources()
found=None
for t in root:
    for lflf in get_rooms(t.children()):
        rid=lflf.attribs.get('path','')
        if not rid.endswith('0013'): continue
        for akos in sputm.findall('AKOS',lflf):
            name=os.path.basename(akos.attribs.get('path',''))
            if name.endswith('0063'):
                found=(lflf,akos,rid,name)
if not found: raise SystemExit('not found')
lflf,akos,rid,name=found
print('found',rid,name)
rp=room_palette(lflf)
akhd=akos_header_from_bytes(sputm.find('AKHD',akos).data)
akpl=sputm.find('AKPL',akos); rgbs=sputm.find('RGBS',akos)
print('codec',akhd.codec,'akpl len',len(akpl.data),'rgbs',None if not rgbs else len(rgbs.data),'maxakpl',max(akpl.data))
P_room=bytearray(rp[:768])
P_old=bytearray(construct_palette(akpl.data, rgbs.data)) if rgbs else P_room
# also dense-akpl->room mapping branch (old 'room' branch)
P_dense=bytearray(768)
for i,idx in enumerate(akpl.data):
    P_dense[i*3]=rp[idx*3]; P_dense[i*3+1]=rp[idx*3+1]; P_dense[i*3+2]=rp[idx*3+2]
akof=list(akof_from_bytes(sputm.find('AKOF',akos).data))
akci=sputm.find('AKCI',akos); akcd=sputm.find('AKCD',akos)
res={}
for fi in (67,57):
    cd_start,ci_start=akof[fi]
    cd_end=akof[fi+1][0] if fi+1<len(akof) else len(akcd.data)
    ci=akci.data[ci_start:ci_start+8]; cd=akcd.data[cd_start:cd_end]
    idx,w,h=decode_idx(akhd,ci,cd,len(akpl.data))
    res[fi]={'shape':[h,w],'unique':int(len(np.unique(idx))),'fill255':float((idx==255).mean())}
    for pname,pal in [('room',P_room),('old_rgbs',P_old),('dense_room',P_dense)]:
        rgb=np.frombuffer(bytes(pal),dtype=np.uint8).reshape(256,3)[idx]
        rgba=np.dstack([rgb,(np.where(idx==255,0,255)).astype(np.uint8)])
        v=float((0.299*rgb[...,0]+0.587*rgb[...,1]+0.114*rgb[...,2])[idx!=255].mean())
        res[fi][pname]={'opaque_luma':v,'opaque_rgb':[float(x) for x in rgb[idx!=255].mean(0)]}
        Image.fromarray(rgba,'RGBA').save(OUT/f'sd_{pname}_{fi}.png')
json.dump(res,open(OUT/'extract_compare.json','w'),indent=2)
print(json.dumps(res,indent=2))
