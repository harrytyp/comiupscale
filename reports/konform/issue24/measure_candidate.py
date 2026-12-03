import os,json,sys
from PIL import Image
import numpy as np
BASE='/opt/data/local/comi-hd-repo/hd'; ldir=sys.argv[1] if len(sys.argv)>1 else BASE+'/objects_layers_candidate24'; odir=BASE+'/objects'
files=sorted(f for f in os.listdir(ldir) if f.lower().endswith('.png'))
rows=[]
for f in files:
    la=np.array(Image.open(os.path.join(ldir,f)).convert('RGBA').getchannel('A'))
    oa=np.array(Image.open(os.path.join(odir,f)).convert('RGBA').getchannel('A'))
    def tight(a):
        ys,xs=np.where(a>0)
        if len(xs)==0: return None
        return a[ys.min():ys.max()+1,xs.min():xs.max()+1]
    lt,ot=tight(la),tight(oa)
    if lt is None and ot is None: rows.append(dict(file=f,status='both_empty')); continue
    if lt is None or ot is None or lt.shape!=ot.shape:
        rows.append(dict(file=f,status='shape',layer=None if lt is None else list(lt.shape),obj=None if ot is None else list(ot.shape))); continue
    lv=lt>0; ov=ot>0; ovis=int(ov.sum()); xor=int(np.logical_xor(lv,ov).sum())
    rows.append(dict(file=f,status='ok',area_dev_pct=abs(int(lv.sum())-ovis)/ovis*100 if ovis else 0,xor_pct=xor/ovis*100 if ovis else 0))
ok=[r for r in rows if r['status']=='ok']; xd=np.array([r['xor_pct'] for r in ok])
print(ldir,'ok',len(ok),'exact',int((xd==0).sum()),'median %.6f worst %.6f'%(np.median(xd),xd.max()))
json.dump(rows,open('/opt/data/worktrees/comi-c/reports/konform/issue24/candidate24_crosscheck.json','w'),indent=1)
