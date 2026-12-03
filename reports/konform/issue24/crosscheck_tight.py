import os,json
from PIL import Image
import numpy as np
base='/opt/data/local/comi-hd-repo/hd'; ldir=base+'/objects_layers'; odir=base+'/objects'
files=sorted(f for f in os.listdir(ldir) if f.lower().endswith('.png'))
rows=[]
for f in files:
    if not os.path.exists(os.path.join(odir,f)):
        rows.append(dict(file=f,status='no_sibling')); continue
    la=np.array(Image.open(os.path.join(ldir,f)).convert('RGBA').getchannel('A'))
    oa=np.array(Image.open(os.path.join(odir,f)).convert('RGBA').getchannel('A'))
    def tight(a):
        ys,xs=np.where(a>0)
        if len(xs)==0: return None,None
        return a[ys.min():ys.max()+1, xs.min():xs.max()+1], (int(xs.min()),int(ys.min()),int(xs.max())+1,int(ys.max())+1)
    lt,lb=tight(la); ot,ob=tight(oa)
    if lt is None and ot is None:
        rows.append(dict(file=f,status='both_empty',layer_bbox=lb,obj_bbox=ob)); continue
    if lt is None or ot is None:
        rows.append(dict(file=f,status='one_empty',layer_bbox=lb,obj_bbox=ob,
                         layer_vis=int((la>0).sum()),obj_vis=int((oa>0).sum()))); continue
    if lt.shape!=ot.shape:
        rows.append(dict(file=f,status='tight_shape_mismatch',layer_bbox=lb,obj_bbox=ob,
                         layer_tight=list(lt.shape),obj_tight=list(ot.shape),
                         layer_vis=int(lt.size and (lt>0).sum()),obj_vis=int(ot.size and (ot>0).sum()))); continue
    lv=lt>0; ov=ot>0; lvis=int(lv.sum()); ovis=int(ov.sum())
    xor=int(np.logical_xor(lv,ov).sum())
    rows.append(dict(file=f,status='ok',layer_bbox=lb,obj_bbox=ob,layer_tight=list(lt.shape),obj_tight=list(ot.shape),
                     layer_vis=lvis,obj_vis=ovis,area_dev_pct=(abs(lvis-ovis)/ovis*100 if ovis else 0.0),
                     xor_pct=(xor/ovis*100 if ovis else 0.0),xor_pixels=xor))
json.dump(rows,open('/opt/data/worktrees/comi-c/reports/konform/issue24/crosscheck_tight.json','w'),indent=1)
from collections import Counter
print('total',len(rows),Counter(r['status'] for r in rows))
ok=[r for r in rows if r['status']=='ok']
ad=np.array([r['area_dev_pct'] for r in ok]); xd=np.array([r['xor_pct'] for r in ok])
print('ok',len(ok),'area median %.6f worst %.6f'%(np.median(ad),ad.max()),'xor median %.6f worst %.6f'%(np.median(xd),xd.max()))
print('exact',int((xd==0).sum()))
for r in sorted(ok,key=lambda r:-r['xor_pct'])[:10]:
    print('WORST',r['file'],'area %.6f xor %.6f'%(r['area_dev_pct'],r['xor_pct']))
