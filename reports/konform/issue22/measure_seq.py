import glob, os, sys
import numpy as np
from PIL import Image
d=sys.argv[1]
rows=[]
tot=0
for p in sorted(glob.glob(os.path.join(d,"h*.ppm"))):
    a=np.array(Image.open(p).convert("RGB")).astype(int)
    r,g,b=a[:,:,0],a[:,:,1],a[:,:,2]
    m=(r>200)&(b>150)&(g<60)
    n=int(m.sum()); tot+=n
    rows.append((n,os.path.basename(p)))
rows.sort(reverse=True)
print("total opaque magenta (all pixels are opaque in ppm):",tot)
for n,f in rows[:15]: print(f,n)
