import sys, os, json
from pathlib import Path
sys.path.insert(0, '/opt/data/worktrees/comi-c/tools')
import numpy as np
from PIL import Image
from nutcracker.sputm.tree import open_game_resource
from nutcracker.sputm.costume.akos import akos_header_from_bytes, akof_from_bytes, construct_palette
from nutcracker.sputm.room.pproom import get_rooms
from nutcracker.sputm import preset
sputm=preset.sputm
GAME='/opt/data/local/comi-hd-final/COMI.LA0'
g=open_game_resource(GAME); root=g.read_resources()
lflf=None
for t in root:
  for l in get_rooms(t.children()):
    if l.attribs.get('path','').endswith('0013'): lflf=l
room=sputm.find('ROOM',lflf); wrap=sputm.find('WRAP',sputm.find('PALS',room))
apals=list(sputm.findall('APAL',wrap))
print('APAL count',len(apals),[len(a.data) for a in apals])
akos=[a for a in sputm.findall('AKOS',lflf) if os.path.basename(a.attribs.get('path','')).endswith('0063')][0]
akhd=akos_header_from_bytes(sputm.find('AKHD',akos).data)
akpl=sputm.find('AKPL',akos); rgbs=sputm.find('RGBS',akos)
akof=list(akof_from_bytes(sputm.find('AKOF',akos).data)); akci=sputm.find('AKCI',akos); akcd=sputm.find('AKCD',akos)
fi=67; cs,cis=akof[fi]; ce=akof[fi+1][0] if fi+1<len(akof) else len(akcd.data)
idx=np.frombuffer(__import__('nutcracker.codex.bomp',fromlist=['decode_image']).decode_image(akcd.data[cs:ce],int.from_bytes(akci.data[cis:cis+2],'little'),int.from_bytes(akci.data[cis+2:cis+4],'little'),fill_value=b'\xff'),dtype=np.uint8).reshape((int.from_bytes(akci.data[cis+2:cis+4],'little'),int.from_bytes(akci.data[cis:cis+2],'little')))
op=idx!=255
def L(rgb): return float((0.299*rgb[...,0]+0.587*rgb[...,1]+0.114*rgb[...,2])[op].mean())
res={}
for i,a in enumerate(apals):
    pal=np.frombuffer(bytes(a.data[:768]),dtype=np.uint8).reshape(256,3)
    res['APAL_%d'%i]={'L':L(pal[idx]),'rgb':[float(x) for x in pal[idx][op].mean(0)]}
# old RGBS
pal=np.frombuffer(bytes(construct_palette(akpl.data,rgbs.data)),dtype=np.uint8).reshape(256,3)
res['RGBS_old']={'L':L(pal[idx]),'rgb':[float(x) for x in pal[idx][op].mean(0)]}
# also EPAL of room if any
for tag in ('EPAL',):
    nodes=list(sputm.findall(tag,lflf))
    print(tag,'count',len(nodes),[len(n.data) for n in nodes][:5])
    for i,n in enumerate(nodes[:4]):
        if len(n.data)>=768:
            pal=np.frombuffer(bytes(n.data[:768]),dtype=np.uint8).reshape(256,3)
            res['%s_%d'%(tag,i)]={'L':L(pal[idx]),'rgb':[float(x) for x in pal[idx][op].mean(0)]}
print(json.dumps(res,indent=2))
json.dump(res,open('/opt/data/worktrees/comi-c/reports/konform/issue51i/work/palette_probe.json','w'),indent=2)
