from PIL import Image
import numpy as np
a=np.asarray(Image.open('/opt/data/worktrees/comi-b/reports/konform/issue46/room25-8bit.png').convert('RGB')).astype(np.float64)
b=np.asarray(Image.open('/opt/data/worktrees/comi-b/reports/konform/issue46/room25-hd.png').convert('RGB')).astype(np.float64)
A=a[:, :640]; B=b[:, :640]
for c,name in enumerate('RGB'):
    print('%s ref_mean=%.1f hd_mean=%.1f corr=%.3f' % (name, A[...,c].mean(), B[...,c].mean(), np.corrcoef(A[...,c].ravel(),B[...,c].ravel())[0,1]))
