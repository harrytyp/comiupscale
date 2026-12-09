import numpy as np
from PIL import Image
from scipy import ndimage

H='run63d/scene/h_scene_f256.ppm'
R='run63d/scene/r_scene_f256.ppm'
# DRAW kostuem actor=4 costume=0365 cel=0 hd=(1008,972) 8bit=(252,243) blit=576x624
# h-PPM = full HD / 2 ; r-PPM = full HD / 4
hb=(1008//2, 972//2, 576//2, 624//2)   # 504,486,288,312
rb=(252, 243, 576//4, 624//4)          # 252,243,144,156
h=np.asarray(Image.open(H).convert('RGB'))
r=np.asarray(Image.open(R).convert('RGB'))
print('shapes', h.shape, r.shape)

def whites(img, box, tag):
    x,y,w,hh=box
    sub=img[y:y+hh, x:x+w]
    m=(sub[:,:,0]>=250)&(sub[:,:,1]>=250)&(sub[:,:,2]>=250)
    area=int(m.sum())
    lab,n=ndimage.label(m)
    if n:
        sizes=ndimage.sum(m,lab,range(1,n+1))
        i=int(np.argmax(sizes))+1
        ys,xs=np.where(lab==i)
        bb=(int(xs.min()),int(ys.min()),int(xs.max()-xs.min()+1),int(ys.max()-ys.min()+1))
        big=int(sizes[i-1])
    else:
        bb=(0,0,0,0); big=0
    print(f"{tag}: box={w}x{hh}@{x},{y} weiss={area} px ({100*area/(w*hh):.2f}% der Box) groesste={big} bbox={bb}")
    return area,big,bb

whites(h,hb,'HD  (h_scene_f256, 1280x960)')
whites(r,rb,'8bit(r_scene_f256, 640x480)')
