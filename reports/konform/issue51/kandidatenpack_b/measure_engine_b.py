import glob, os, json
import numpy as np

VOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', '.variants', 'dumps_vorher')
NACH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', '.variants', 'dumps_nachher_b')
BOXES = {'fog': (608, 455, 736, 591), 'right_ships': (992, 336, 1184, 440),
         'bottomleft': (384, 616, 608, 896)}

def readppm(p):
    with open(p, 'rb') as fh:
        assert fh.readline().strip() == b'P6'
        line = fh.readline()
        while line.startswith(b'#'):
            line = fh.readline()
        w, hh = map(int, line.split())
        fh.readline()
        return np.frombuffer(fh.read(w*hh*3), dtype=np.uint8).reshape(hh, w, 3).astype(np.int16)

vor = sorted(glob.glob(os.path.join(VOR, 'h*.ppm')))
nch = sorted(glob.glob(os.path.join(NACH, 'h*.ppm')))
print('frames vor/nach', len(vor), len(nch))
a = open(os.path.join(VOR, 'frames.txt')).read(); b = open(os.path.join(NACH, 'frames.txt')).read()
print('frames.txt equal', a == b)
ca = open(os.path.join(VOR, 'cam.txt')).read().strip().splitlines()
cb = open(os.path.join(NACH, 'cam.txt')).read().strip().splitlines()
print('cam.txt lines', len(ca), len(cb), 'equal', ca == cb)

lum = {k: {'v': [], 'n': [], 'wv': [], 'wn': [], 'dv': []} for k in BOXES}
whole_diff = []
for i, (fv, fn) in enumerate(zip(vor, nch)):
    A = readppm(fv); B = readppm(fn)
    if A.shape != B.shape:
        print('shape mismatch', fv, A.shape, B.shape); break
    d = np.abs(A - B).sum(axis=2)
    whole_diff.append((d > 25).mean()*100)
    for k, (x0, y0, x1, y1) in BOXES.items():
        av = A[y0:y1, x0:x1]; bv = B[y0:y1, x0:x1]
        dd = d[y0:y1, x0:x1]
        lv = 0.299*av[:, :, 0]+0.587*av[:, :, 1]+0.114*av[:, :, 2]
        ln = 0.299*bv[:, :, 0]+0.587*bv[:, :, 1]+0.114*bv[:, :, 2]
        lum[k]['v'].append(float(lv.mean())); lum[k]['n'].append(float(ln.mean()))
        lum[k]['wv'].append(float((av.min(axis=2) > 200).mean()*100))
        lum[k]['wn'].append(float((bv.min(axis=2) > 200).mean()*100))
        lum[k]['dv'].append(float((dd > 25).mean()*100))

out = {'frames': len(vor), 'frames_txt_equal': a == b, 'cam_txt_equal': ca == cb,
       'whole_diff25_mean_pct': float(np.mean(whole_diff)),
       'whole_diff25_max_pct': float(np.max(whole_diff)), 'whole_diff25_argmax': int(np.argmax(whole_diff))}
for k in BOXES:
    v = np.array(lum[k]['v']); n = np.array(lum[k]['n'])
    sv = np.argsort(v)
    print(k, 'Luma mean %.1f -> %.1f, std %.2f -> %.2f, mean|step| %.2f -> %.2f, white %.3f%% -> %.3f%%, diff>25 %.2f%%' % (
        v.mean(), n.mean(), v.std(), n.std(), np.abs(np.diff(v)).mean(), np.abs(np.diff(n)).mean(),
        np.mean(lum[k]['wv']), np.mean(lum[k]['wn']), np.mean(lum[k]['dv'])))
    out[k] = {'luma_mean_vor': round(float(v.mean()), 2), 'luma_mean_nach': round(float(n.mean()), 2),
              'luma_std_vor': round(float(v.std()), 2), 'luma_std_nach': round(float(n.std()), 2),
              'luma_step_vor': round(float(np.abs(np.diff(v)).mean()), 2), 'luma_step_nach': round(float(np.abs(np.diff(n)).mean()), 2),
              'white_pct_vor': round(float(np.mean(lum[k]['wv'])), 3), 'white_pct_nach': round(float(np.mean(lum[k]['wn'])), 3),
              'diff25_pct': round(float(np.mean(lum[k]['dv'])), 2)}
print('whole diff>25 mean %.2f%% max %.2f%% at frame %d' % (out['whole_diff25_mean_pct'], out['whole_diff25_max_pct'], out['whole_diff25_argmax']))
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'messung_engine_b.json'), 'w'), indent=1)
