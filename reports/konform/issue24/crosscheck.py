import os,json
from PIL import Image
import numpy as np
base='/opt/data/local/comi-hd-repo/hd'
ldir=os.path.join(base,'objects_layers'); odir=os.path.join(base,'objects')
files=sorted(f for f in os.listdir(ldir) if f.lower().endswith('.png'))
rows=[]
for f in files:
    lp=os.path.join(ldir,f); op=os.path.join(odir,f)
    if not os.path.exists(op):
        rows.append(dict(file=f,status='no_sibling')); continue
    lim=Image.open(lp).convert('RGBA'); oim=Image.open(op).convert('RGBA')
    la=np.array(lim.getchannel('A')); oa=np.array(oim.getchannel('A'))
    # layer object rectangle = bbox of alpha>0 (fix state)
    ys,xs=np.where(la>0)
    if len(xs)==0:
        rows.append(dict(file=f,status='layer_empty',obj_size=oim.size,
                         layer_bbox=None,obj_vis=int((oa>0).sum()))); continue
    x0,x1,y0,y1=int(xs.min()),int(xs.max())+1,int(ys.min()),int(ys.max())+1
    lw,lh=x1-x0,y1-y0
    crop=la[y0:y1,x0:x1]
    ow,oh=oim.size
    size_match=(lw==ow and lh==oh)
    if not size_match:
        # resize object nearest to crop for comparison? record raw
        rows.append(dict(file=f,status='size_mismatch',layer_bbox=[x0,y0,x1,y1],layer_size=[lw,lh],obj_size=[ow,oh],
                         layer_vis=int((crop>0).sum()),obj_vis=int((oa>0).sum()))); continue
    lv=(crop>0); ov=(oa>0)
    lvis=int(lv.sum()); ovis=int(ov.sum())
    xor=int(np.logical_xor(lv,ov).sum()); union=int(np.logical_or(lv,ov).sum())
    # area deviation relative to object visible
    dev_area=abs(lvis-ovis)/ovis*100 if ovis else 0.0
    dev_xor=xor/ovis*100 if ovis else 0.0
    rows.append(dict(file=f,status='ok',layer_bbox=[x0,y0,x1,y1],layer_size=[lw,lh],obj_size=[ow,oh],
                     layer_vis=lvis,obj_vis=ovis,area_dev_pct=dev_area,xor_pct=dev_xor,
                     xor_pixels=xor,union_pixels=union))
json.dump(rows,open('/opt/data/worktrees/comi-c/reports/konform/issue24/crosscheck.json','w'),indent=1)
ok=[r for r in rows if r['status']=='ok']
print('total',len(rows),'ok',len(ok))
from collections import Counter
print('status',Counter(r['status'] for r in rows))
if ok:
    ad=np.array([r['area_dev_pct'] for r in ok]); xd=np.array([r['xor_pct'] for r in ok])
    print('area_dev_pct median %.6f worst %.6f'%(np.median(ad),ad.max()))
    print('xor_pct median %.6f worst %.6f'%(np.median(xd),xd.max()))
    print('exact (xor=0) count %d / %d'%((xd==0).sum(),len(ok)))
    for r in sorted(ok,key=lambda r:-r['xor_pct'])[:15]:
        print('WORST',r['file'],'area %.6f'%r['area_dev_pct'],'xor %.6f'%r['xor_pct'],r['layer_vis'],r['obj_vis'])
# specified
print('--- specified ---')
for name in ['0022_clring-a-gb-banjo-object_0000.png','0009_cannon-door-keyhole_0000.png','0072_morts-lantern_0000.png']:
    r=[x for x in rows if x['file']==name][0]
    print(name,json.dumps(r))
