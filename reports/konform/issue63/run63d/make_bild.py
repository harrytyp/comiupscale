import numpy as np
from PIL import Image, ImageDraw

h=np.asarray(Image.open('run63d/scene/h_scene_f256.ppm').convert('RGB'))
r=np.asarray(Image.open('run63d/scene/r_scene_f256.ppm').convert('RGB'))
# Mort boxes in each PPM, plus margin
hm=(504,486,288,312); rm=(252,243,144,156)
m=8
hc=h[hm[1]-m:hm[1]+hm[3]+m, hm[0]-m:hm[0]+hm[2]+m]
rc=r[rm[1]-m:rm[1]+rm[3]+m, rm[0]-m:rm[0]+rm[2]+m]
# scale 8bit crop x2 to match HD crop (HD PPM is already 2x 8bit)
ri=Image.fromarray(rc).resize((rc.shape[1]*2, rc.shape[0]*2), Image.NEAREST)
hi=Image.fromarray(hc)
# white-block bbox in HD crop coords (54,138,114,99) plus margin offset
wb=(54+m,138+m,114,99)
canvas=Image.new('RGB',(hi.width+ri.width+12,max(hi.height,ri.height)),(30,30,30))
canvas.paste(hi,(0,0)); canvas.paste(ri,(hi.width+12,0))
d=ImageDraw.Draw(canvas)
d.rectangle([wb[0],wb[1],wb[0]+wb[2]-1,wb[1]+wb[3]-1],outline=(255,0,0),width=2)
d.text((4,4),'HD 1280x960 (Mort, cel 0)',fill=(255,255,0))
d.text((hi.width+16,4),'8-Bit 640x480 (x2)',fill=(255,255,0))
canvas.save('BILD_63d_mort_weissblock.png')
print('saved BILD_63d_mort_weissblock.png', canvas.size)
