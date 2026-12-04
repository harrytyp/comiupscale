import os
import numpy as np
from PIL import Image, ImageDraw
PROD='/opt/data/local/comi-hd-repo/comi-hd-final/hd/costumes'
CAND='/opt/data/cache/scratch/opencode/cand41'
OUT='/opt/data/worktrees/comi-c/reports/konform/issue41'
def checker(w,h,s=12):
    a=np.zeros((h,w,3),np.uint8); a[:]=235
    for y in range(0,h,s):
        for x in range(0,w,s):
            if ((x//s)+(y//s))%2: a[y:y+s,x:x+s]=200
    return Image.fromarray(a)
def over(rgba, bg):
    bg=bg.convert('RGBA'); fg=Image.fromarray(rgba,'RGBA')
    return Image.alpha_composite(bg,fg).convert('RGB')
def panel(name):
    p=np.array(Image.open(os.path.join(PROD,name)).convert('RGBA'))
    c=np.array(Image.open(os.path.join(CAND,name)).convert('RGBA'))
    diff=(p[:,:,3]==0) & (c[:,:,3]>0)
    ch=np.nonzero(diff)
    if len(ch[0])==0: return None
    y0,y1=ch[0].min(),ch[0].max(); x0,x1=ch[1].min(),ch[1].max()
    m=12; h,w=p.shape[:2]
    y0=max(0,y0-m); x0=max(0,x0-m); y1=min(h-1,y1+m); x1=min(w-1,x1+m)
    pb=over(p[y0:y1+1,x0:x1+1], checker(x1-x0+1,y1-y0+1))
    cb=over(c[y0:y1+1,x0:x1+1], checker(x1-x0+1,y1-y0+1))
    z=4
    pb=pb.resize((pb.width*z,pb.height*z),Image.NEAREST)
    cb=cb.resize((cb.width*z,cb.height*z),Image.NEAREST)
    return pb,cb,(x0,y0,x1,y1)
panels=[]
for name in ['LFLF_0014_AKOS_0068_aframe_4.png','LFLF_0014_AKOS_0070_aframe_0.png',
             'LFLF_0001_AKOS_0002_aframe_129.png']:
    r=panel(name)
    if r: panels.append((name,)+r)
W=max(p[1].width+p[2].width+30 for p in panels)
lab=26; rowH=[]
for name,pb,cb,bb in panels:
    rowH.append(max(pb.height,cb.height)+lab+16)
H=sum(rowH)+10
out=Image.new('RGB',(W,H),(30,30,30)); d=ImageDraw.Draw(out)
y=10
for (name,pb,cb,bb),rh in zip(panels,rowH):
    d.text((8,y),'VORHER (Produktionspack)   '+name,fill=(255,255,255))
    y2=y+lab
    out.paste(pb,(8,y2)); out.paste(cb,(pb.width+24,y2))
    d.text((pb.width+24,y),'NACHHER (Kandidat, Fuellung)',fill=(255,255,255))
    d.text((8,y2+max(pb.height,cb.height)+2),'bbox %d,%d..%d,%d  NEAREST 4x'%bb,fill=(200,200,200))
    y+=rh
out.save(os.path.join(OUT,'huhn_vorher_nachher_zoom4.png'))
print('wrote',out.size,'panels',[(p[0],p[3]) for p in panels])
