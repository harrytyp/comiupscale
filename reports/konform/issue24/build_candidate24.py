import os,sys,io,json,shutil
import numpy as np
from PIL import Image
sys.path.insert(0,'/opt/data/worktrees/comi-c/scripts')
from fix_mask_alpha import source_bytes
from mask_index import mask_index
BASE='/opt/data/local/comi-hd-repo/hd'
SRC='/opt/data/dist/comi-original-assets.zip'
LDIR=os.path.join(BASE,'objects_layers'); ODIR=os.path.join(BASE,'objects')
OUT=os.path.join(BASE,'objects_layers_candidate24')
os.makedirs(OUT,exist_ok=True)
files=sorted(f for f in os.listdir(LDIR) if f.lower().endswith('.png'))
report=[]
for f in files:
    lp=os.path.join(LDIR,f); op=os.path.join(ODIR,f); out=os.path.join(OUT,f)
    if os.path.lexists(out): os.remove(out)
    if not os.path.exists(op):
        os.link(lp,out); report.append(dict(file=f,action='hardlink_no_sibling')); continue
    raw=source_bytes(SRC,None,'objects_layers',f)
    info=mask_index(Image.open(io.BytesIO(raw)),extra_indices=(39,)) if raw else None
    obj=Image.open(op).convert('RGBA'); oa=np.array(obj.getchannel('A'))
    ship=Image.open(lp).convert('RGBA'); arr=np.array(ship)
    h,w=arr.shape[:2]
    if info is not None:
        src=np.array(Image.open(io.BytesIO(raw))); mask=(src==info['index'])
        ys,xs=np.nonzero(~mask)
        if len(xs):
            x0,x1,y0,y1=int(xs.min()),int(xs.max()),int(ys.min()),int(ys.max())
            want=(4*(x1-x0+1),4*(y1-y0+1))
            oa2=oa
            if oa2.shape[::-1]!=want:
                oa2=np.array(Image.fromarray(oa2).resize(want,Image.Resampling.NEAREST))
            cv=np.zeros((h,w),dtype=np.uint8)
            hh=min(oa2.shape[0],h-4*y0); ww=min(oa2.shape[1],w-4*x0)
            if hh>0 and ww>0: cv[4*y0:4*y0+hh,4*x0:4*x0+ww]=oa2[:hh,:ww]
            newa=cv
        else:
            newa=np.zeros((h,w),dtype=np.uint8)
    else:
        # direct: object texture covers the whole canvas
        if obj.size!=(w,h): obj=obj.resize((w,h),Image.Resampling.NEAREST)
        newa=np.array(obj.getchannel('A'))
    changed=int((newa!=arr[:,:,3]).sum())
    if changed==0:
        os.link(lp,out); report.append(dict(file=f,action='hardlink',changed=0))
    else:
        data=arr.copy(); data[:,:,3]=newa
        Image.fromarray(data,'RGBA').save(out)
        report.append(dict(file=f,action='corrected',changed=changed,
                           vis_before=int((arr[:,:,3]>0).sum()),vis_after=int((newa>0).sum()),
                           obj_vis=int((oa>0).sum())))
json.dump(report,open('/opt/data/worktrees/comi-c/reports/konform/issue24/candidate24_report.json','w'),indent=1)
print('files',len(files),'hardlinked',sum(1 for r in report if r['action'].startswith('hardlink')),'corrected',sum(1 for r in report if r['action']=='corrected'))
for r in report:
    if r['action']=='corrected': print(r)
