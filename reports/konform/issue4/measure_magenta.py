import sys, os, numpy as np
from PIL import Image

def load(p):
    im=Image.open(p).convert('RGB')
    return np.asarray(im).astype(np.int16)

def count_magenta(a):
    return int(np.sum((a[:,:,0]>=250)&(a[:,:,1]<=4)&(a[:,:,2]>=250)))

def bbox(mask):
    ys,xs=np.where(mask)
    if len(xs)==0: return None
    return (int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max()))

if __name__=='__main__':
    d=sys.argv[1] if len(sys.argv)>1 else '/opt/data/projects/comi-hd/work/dumps'
    names=['1_hintergrund','2_vordergrund','3_objekte','4_kostueme']
    arrs={}
    for n in names:
        p=os.path.join(d,'hd_step_%s.ppm'%n)
        if not os.path.exists(p):
            print('MISSING',p); continue
        a=load(p); arrs[n]=a
        m=(a[:,:,0]>=250)&(a[:,:,1]<=4)&(a[:,:,2]>=250)
        print('%-16s magenta=%8d / %8d (%.3f%%) bbox=%s'%(n,count_magenta(a),a.shape[0]*a.shape[1],100*count_magenta(a)/(a.shape[0]*a.shape[1]),bbox(m)))
    if '2_vordergrund' in arrs and '4_kostueme' in arrs:
        a2=arrs['2_vordergrund']; a4=arrs['4_kostueme']
        m2=(a2[:,:,0]>=250)&(a2[:,:,1]<=4)&(a2[:,:,2]>=250)
        m4=(a4[:,:,0]>=250)&(a4[:,:,1]<=4)&(a4[:,:,2]>=250)
        print('step2 magenta covered by step4: %d of %d (%.1f%%)'%(int(np.sum(m2&~m4)),int(np.sum(m2)),100*int(np.sum(m2&~m4))/max(1,int(np.sum(m2)))))
        print('step4 remaining magenta bbox: %s'%(bbox(m4),))
