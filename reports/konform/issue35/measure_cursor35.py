from PIL import Image
import numpy as np
from scipy import ndimage
import glob, os

base = os.path.dirname(os.path.abspath(__file__))
for p in sorted(glob.glob(os.path.join(base, 'cursor_0000*_*.bmp'))):
    im = Image.open(p)
    a = np.asarray(im.convert('RGBA')).astype(int)
    on = a[..., 3] > 0
    ys, xs = np.where(on)
    lab, n = ndimage.label(on)
    big = []
    for i in range(1, n + 1):
        yy, xx = np.where(lab == i)
        if len(yy) > 5:
            big.append((int(xx.min()), int(xx.max()), int(yy.min()), int(yy.max()), len(yy)))
    print(os.path.basename(p), 'size=%dx%d' % im.size, 'mode=%s' % im.mode,
          'bytes_per_pixel=4', 'opaque=%d' % int(on.sum()),
          'bbox=%s' % ((int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())),),
          'components=%d' % len(big))
    print('  components:', big)

h = os.path.join(base, 'h00000_fresh_noclick.png')
a = np.asarray(Image.open(h).convert('RGB')).astype(int)
b = a.mean(2)
x0, x1, y0, y1 = 140, 300, 62, 90
sub = b[y0:y1, x0:x1]
lab, n = ndimage.label(sub < 100)
comps = []
for i in range(1, n + 1):
    yy, xx = np.where(lab == i)
    if len(yy) > 2:
        comps.append((int(xx.min() + x0), int(xx.max() + x0), int(yy.min() + y0), int(yy.max() + y0), len(yy)))
print('h00000 band', (x0, x1, y0, y1), 'white_frac=%.3f' % float((sub > 230).mean()))
print('h00000 dark components:', comps)
