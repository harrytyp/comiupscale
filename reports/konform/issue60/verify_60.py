#!/usr/bin/env python3
"""Issue #60: nachrechenbare Belege fuer BEFUND_60.md.
- Raum der beiden Issue-Screenshots gegen alle hd/backgrounds
- Raumwechsel-Frames in run_switch/dumps
- native HD-vs-8-Bit-Abweichung je Frame, Plateau
- groesste Differenzcluster des gewaehlten Paares h00033/r00033
Aufruf (venv wegen scipy): /opt/data/local/comi-hd-repo/venv/bin/python verify_60.py
"""
import glob, os
import numpy as np
from PIL import Image
try:
    from scipy import ndimage
except Exception:
    ndimage = None

LANE = "/opt/data/worktrees/comi-c"
HERE = os.path.dirname(os.path.abspath(__file__))
DUMPS = os.path.join(HERE, "run_switch/dumps")

def L(p, size=(320, 240)):
    return np.asarray(Image.open(p).convert("L").resize(size, Image.BILINEAR), dtype=np.float32)

def corr(a, b):
    a = a.astype(np.float64).ravel(); b = b.astype(np.float64).ravel()
    a -= a.mean(); b -= b.mean()
    d = np.sqrt((a*a).sum() * (b*b).sum())
    return float((a*b).sum()/d) if d else 0.0

print("== 1. Raum der Issue-Screenshots (grau, 320x240, Korrelation) ==")
bgs = sorted(glob.glob(os.path.join(LANE, "hd/backgrounds/*.png")))
for sp in ["s60_1.png", "s60_2.png"]:
    sa = L(os.path.join(HERE, sp))
    res = []
    for b in bgs:
        try:
            res.append((corr(sa, L(b)), os.path.basename(b)))
        except Exception:
            pass
    res.sort(reverse=True)
    print(sp, "->", ", ".join("%s %.4f" % (n.replace(".png", ""), c) for c, n in res[:3]))
print("s60_1 gegen run_switch h00000(room30) / h00033(room29):",
      "%.4f" % corr(L(os.path.join(HERE, "s60_1.png")), L(os.path.join(DUMPS, "h00000.ppm"))),
      "/", "%.4f" % corr(L(os.path.join(HERE, "s60_1.png")), L(os.path.join(DUMPS, "h00033.ppm"))))

print("\n== 2. Raumwechsel-Frames in run_switch (r_i gegen r_(i-1), nativ 640x480) ==")
prev = None
for i in range(110):
    rp = os.path.join(DUMPS, "r%05d.ppm" % i)
    if not os.path.exists(rp):
        continue
    cur = np.asarray(Image.open(rp).convert("L"), dtype=np.float32)
    if prev is not None:
        m = float(np.mean(np.abs(cur - prev)))
        if m > 30:
            print("  idx=%d frame=%s r_i-r_(i-1) mae=%.2f corr=%+.4f" % (
                i, open(os.path.join(DUMPS, "frames.txt")).read().splitlines()[i] if os.path.exists(os.path.join(DUMPS, "frames.txt")) else "?",
                m, corr(cur, prev)))
    prev = cur

print("\n== 3. native HD-vs-8-Bit-Abweichung je Frame (r auf 1280x960 skaliert) ==")
rows = []
for i in range(110):
    hp = os.path.join(DUMPS, "h%05d.ppm" % i); rp = os.path.join(DUMPS, "r%05d.ppm" % i)
    if not (os.path.exists(hp) and os.path.exists(rp)):
        continue
    hi = Image.open(hp).convert("RGB"); ri = Image.open(rp).convert("RGB")
    rs = ri.resize(hi.size, Image.LANCZOS)
    A = np.asarray(hi, dtype=np.int16); B = np.asarray(rs, dtype=np.int16)
    D = np.abs(A - B).sum(2)
    rows.append((i, float(np.abs(np.asarray(hi, np.float32) - np.asarray(rs, np.float32)).mean()),
                 corr(np.asarray(hi), np.asarray(rs)), float((D > 25).mean()*100)))
mx = max(r[1] for r in rows)
plateau = [r for r in rows if r[1] >= mx*0.995]
print("  max_mae=%.4f, Plateau (>=99,5%%): idx %d..%d, n=%d" % (mx, plateau[0][0], plateau[-1][0], len(plateau)))
for i in [33, 46, 64, 70]:
    r = [x for x in rows if x[0] == i]
    if r:
        print("  idx=%3d mae=%.4f corr=%.4f pct>25=%.2f" % r[0])
print("  room30 idx0-32 mae=%.2f..%.2f ; room29 idx33-69 mae=%.2f..%.2f ; room30 idx70+ mae=%.2f..%.2f" % (
    min(r[1] for r in rows if r[0] < 33), max(r[1] for r in rows if r[0] < 33),
    min(r[1] for r in rows if 33 <= r[0] <= 69), max(r[1] for r in rows if 33 <= r[0] <= 69),
    min(r[1] for r in rows if r[0] >= 70), max(r[1] for r in rows if r[0] >= 70)))

print("\n== 4. Differenzcluster h00033/r00033 (Summe RGB > 60) ==")
hi = Image.open(os.path.join(DUMPS, "h00033.ppm")).convert("RGB")
ri = Image.open(os.path.join(DUMPS, "r00033.ppm")).convert("RGB").resize(hi.size, Image.LANCZOS)
D = np.abs(np.asarray(hi, np.int16) - np.asarray(ri, np.int16)).sum(2)
print("  flaeche=%dx%d mittlere_summe=%.2f pct>25=%.2f" % (hi.size[0], hi.size[1], D.mean(), (D > 25).mean()*100))
if ndimage:
    lab, n = ndimage.label(D > 60)
    cs = []
    for k, sl in enumerate(ndimage.find_objects(lab), 1):
        area = int((lab[sl] == k).sum())
        if area < 300:
            continue
        y0, y1 = sl[0].start, sl[0].stop; x0, x1 = sl[1].start, sl[1].stop
        cs.append((area, x0//2, y0//2, x1//2, y1//2, float(D[sl].max())))
    cs.sort(reverse=True)
    for area, x0, y0, x1, y1, mxx in cs[:6]:
        print("  area=%6d spiel(%d,%d)-(%d,%d) max=%d" % (area, x0, y0, x1, y1, mxx))


print("\n== 5. tatsaechlich dargestelltes Fenster (display/frames, 640x480, 30 fps) ==")
dfr = sorted(glob.glob(os.path.join(HERE, "display/frames/f*.png")))
def Ld(n):
    return np.asarray(Image.open(os.path.join(HERE, "display/frames/f%04d.png" % n)).convert("L"), dtype=np.float32)
if dfr:
    print("  frames=%d" % len(dfr))
    prev = None; pn = None; jumps = []
    for f in dfr:
        a = np.asarray(Image.open(f).convert("L"), dtype=np.float32)
        if prev is not None:
            jumps.append((float(np.mean(np.abs(a - prev))), pn, os.path.basename(f)))
        prev = a; pn = os.path.basename(f)
    jumps.sort(reverse=True)
    print("  groesste Bildsprunge:", ", ".join("%s->%s %.2f" % (a, b, m) for m, a, b in jumps[:2]))
    for n in [60, 62, 72, 73, 163, 169]:
        a = Ld(n)
        print("  f%04d mean=%.2f" % (n, a.mean()))
    a = Ld(60); b = Ld(62); c = Ld(80)
    print("  f0062 vs f0060(pre): corr=%+.4f mae=%.2f ; vs f0080(post): corr=%+.4f mae=%.2f" % (
        corr(b, a), float(np.mean(np.abs(b - a))), corr(b, c), float(np.mean(np.abs(b - c)))))
