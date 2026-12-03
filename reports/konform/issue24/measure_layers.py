import os, sys, json
from PIL import Image
import numpy as np
root='/opt/data/local/comi-hd-repo/hd/objects_layers'
files=sorted(f for f in os.listdir(root) if f.lower().endswith('.png'))
rows=[]
for f in files:
    im=Image.open(os.path.join(root,f))
    mode=im.mode
    a=np.array(im.getchannel('A')) if 'A' in im.getbands() else None
    n=im.width*im.height
    if a is None:
        op=n; tr=0; full=True
    else:
        op=int((a==255).sum()); tr=int((a==0).sum()); full=bool((a==255).all())
    rows.append(dict(file=f,mode=mode,w=im.width,h=im.height,n=n,opaque=op,transparent=tr,
                     frac_opaque=op/n,frac_transparent=tr/n,fully_opaque=full))
fully=[r for r in rows if r['fully_opaque']]
print('files',len(rows))
print('fully_opaque',len(fully))
print('modes',sorted(set(r['mode'] for r in rows)))
print('total_pixels',sum(r['n'] for r in rows))
print('total_opaque',sum(r['opaque'] for r in rows))
print('total_transparent',sum(r['transparent'] for r in rows))
# summary stats
fo=np.array([r['frac_opaque'] for r in rows]); ft=np.array([r['frac_transparent'] for r in rows])
print('frac_opaque min/median/max %.6f %.6f %.6f'%(fo.min(),np.median(fo),fo.max()))
print('frac_transparent min/median/max %.6f %.6f %.6f'%(ft.min(),np.median(ft),ft.max()))
json.dump(rows,open('/opt/data/worktrees/comi-c/reports/konform/issue24/layers_stats.json','w'),indent=1)
if fully:
    print('FULLY_OPAQUE_FILES:')
    for r in fully: print(r['file'],r['mode'],r['w'],r['h'])
