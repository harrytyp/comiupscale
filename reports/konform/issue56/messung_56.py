#!/usr/bin/env python3
# Issue #56: Ist das Item am Cursor im HD-Komposit HD-Asset oder 4x-SD?
# Liest die vorhandenen Dumps unter reports/konform/issue56/dumps/.
# Keine Aenderung an Assets, keine neue Engine-Aufnahme.
from PIL import Image
import numpy as np

D = '/opt/data/worktrees/comi-b/reports/konform/issue56/dumps/'
ASSET = '/opt/data/local/comi-hd-repo/release/linux/game/hd/objects/0003_system-cursor-icon_0000.png'
# PPM-Konvention der Dumps: interner Komposit ist 4x SD (2560x1920) und wird
# beim Schreiben durch 2 geteilt -> PPM = 2x SD. r*.ppm = 1x SD, linker 378-Spalten-Ausschnitt.

def L(n):
    return np.asarray(Image.open(D + n).convert('RGB')).astype(float)

asset = np.asarray(Image.open(ASSET).convert('RGBA')).astype(float)

def hand_asset_ppm():
    # obj=105 Asset 320x224, opake bbox x108..171, y64..139 (SD-Hand x27..42,y16..34 *4)
    sub = asset[64:140, 108:172, :3]
    a = asset[64:140, 108:172, 3] >= 128
    ds = sub.reshape(38, 2, 32, 2, 3).mean((1, 3))       # 2x2 -> PPM-Aufloesung
    backed = a.reshape(38, 2, 32, 2).all((1, 3))         # nur voll opake PPM-Pixel
    return ds, backed

def match(img, ox, oy):
    ds, backed = hand_asset_ppm()
    reg = img[oy:oy + 38, ox:ox + 32]
    err = np.abs(reg - ds).max(2)
    return float((err[backed] < 3).mean()), float(np.abs(reg - ds)[backed].mean())

def blockfrac(arr, bs):
    H, W, _ = arr.shape
    H -= H % bs; W -= W % bs
    b = arr[:H, :W].reshape(H // bs, bs, W // bs, bs, 3)
    ref = b[:, 0:1, :, 0:1, :]
    same = (b == ref).all(-1)
    return float(same.mean()), float(same.all(axis=(1, 3)).mean())

def edge(arr):
    g = arr.mean(2)
    return float(np.abs(np.diff(g, axis=1)).mean()), float(np.abs(np.diff(g, axis=0)).mean())

h45 = L('h00045.ppm')   # frames.txt idx45 frame=179, CURSOR_TRACE F=179 obj=105 hd=1
h40 = L('h00040.ppm')   # Nachbar, Cursor an anderer Stelle -> Hintergrund
h83 = L('h00083.ppm')   # frames.txt idx83 frame=255, CURSOR_TRACE F=255 obj=0 hd=0
r83 = L('r00083.ppm')

print('== 1. Geometrie / Bezug HD-PPM <-> 8-Bit-Referenz ==')
hsd = h83.reshape(480, 2, 640, 2, 3).mean((1, 3))
best = min(((x, float(np.abs(hsd[:, x:x + r83.shape[1]] - r83).mean()))
            for x in range(0, 640 - r83.shape[1] + 1)), key=lambda t: t[1])
print('r00083 ist h00083/2 ab SD-Spalte sdX=%d, mittlere |Diff| je Kanal=%.3f' % best)
print('=> PPM = 2x SD; r = SD-Spalten 0..377; HD-Cursor-Rechteck PPM = 2 * SD-Rechteck')

print('\n== 2. Fall A: obj=105 mit HD-Asset (F=179, h00045) ==')
# Hand per Frame-Differenz h45-h40 nur im Cursor-Rechteck lokalisieren
d = np.abs(h45 - h40).sum(2) > 20
sub = d[366:478, 572:732]
ys, xs = np.where(sub)
print('h00045 vs h00040 im Cursor-Rechteck geaendert=%d bbox global=(%d,%d,%d,%d)'
      % (sub.sum(), xs.min() + 572, ys.min() + 366, xs.max() + 572, ys.max() + 366))
m, mae = match(h45, 626, 398)
print('Hand 32x38 PPM an (626,398) gegen Asset 0003_system-cursor-icon_0000:')
print('  opake Pixel exakt (<3) = %.4f   MAE = %.2f' % (m, mae))
hand = h45[398:436, 626:658]
print('  Blockigkeit Hand: 2x2 pixel=%.3f voll=%.3f | 4x4 pixel=%.3f voll=%.3f'
      % (blockfrac(hand, 2) + blockfrac(hand, 4)))
print('  Kantenenergie Hand: gx=%.2f gy=%.2f' % edge(hand))

print('\n== 3. Fall B: Fallback 8-Bit-Cursor (F=255, h00083) ==')
# CURSOR_TRACE F=255: obj=0 hd=0 rect internal (1124,944,320x224) -> PPM (562,472,160x112)
rect = h83[472:584, 562:722]
print('Cursor-Rechteck PPM (562,472)-(722,584) = 160x112 (SD 80x56, bilinear 4x)')
m2, mae2 = match(h83, 616, 504)  # Asset-Hand waere hier, falls HD-Asset
print('gegen dasselbe HD-Asset an erwarteter Stelle (616,504):')
print('  opake Pixel exakt (<3) = %.4f   MAE = %.2f' % (m2, mae2))
print('  Blockigkeit Rechteck: 2x2 pixel=%.3f voll=%.3f | 4x4 pixel=%.3f voll=%.3f'
      % (blockfrac(rect, 2) + blockfrac(rect, 4)))
print('  Kantenenergie Rechteck: gx=%.2f gy=%.2f' % edge(rect))

# Gegenprobe: das fuer img=118 vorhandene HD-Asset wird ebenfalls nicht benutzt
asset118 = np.asarray(Image.open(
    '/opt/data/local/comi-hd-repo/release/linux/game/hd/objects/0003_skeleton-arm-icon-object_0000.png'
).convert('RGBA')).astype(float)
bx0, by0, bx1, by1 = 40, 52, 268, 184
sub118 = asset118[by0:by1, bx0:bx1, :3]
a118 = asset118[by0:by1, bx0:bx1, 3] >= 128
H = (by1 - by0) - (by1 - by0) % 2; W = (bx1 - bx0) - (bx1 - bx0) % 2
ds118 = sub118[:H, :W].reshape(H // 2, 2, W // 2, 2, 3).mean((1, 3))
backed118 = a118[:H, :W].reshape(H // 2, 2, W // 2, 2).all((1, 3))
reg118 = h83[472 + by0 // 2:472 + by0 // 2 + ds118.shape[0],
             562 + bx0 // 2:562 + bx0 // 2 + ds118.shape[1]]
err118 = np.abs(reg118 - ds118).max(2)
print('obj=118 Asset 0003_skeleton-arm-icon-object_0000 (320x224, bbox 40,52,268,184):')
print('  opake Pixel exakt (<3) = %.4f   MAE = %.2f (an der Stelle, an der es laege)'
      % (float((err118[backed118] < 3).mean()), float(np.abs(reg118 - ds118)[backed118].mean())))

print('\n== 4. Vergleich mit 8-Bit-Referenz (r00083 = Hintergrund ohne Cursor) ==')
# Rechteck PPM -> SD -> r (sdX=0): 80x56 an (281,236)
rr = r83[236:292, 281:361]
print('r00083 Ausschnitt (281,236)-(361,292) = 80x56, ohne Mauszeiger')
print('  Blockigkeit r: 2x2 pixel=%.3f voll=%.3f | 4x4 pixel=%.3f voll=%.3f'
      % (blockfrac(rr, 2) + blockfrac(rr, 4)))
print('  Kantenenergie r: gx=%.2f gy=%.2f' % edge(rr))
for meth, name in [(Image.NEAREST, 'nearest'), (Image.BILINEAR, 'bilinear')]:
    up = np.asarray(Image.fromarray(rr.astype(np.uint8)).resize((160, 112), meth)).astype(float)
    print('  %-8s 2x hoch: Blockigkeit 2x2 pixel=%.3f voll=%.3f | 4x4 pixel=%.3f voll=%.3f | Kanten gx=%.2f gy=%.2f'
          % ((name,) + blockfrac(up, 2) + blockfrac(up, 4) + edge(up)))

print('\n== 5. HD-Rechteck aus Fall A gegen dieselben Referenzen ==')
h45rect = h45[366:478, 572:732]
print('h00045 Cursor-Rechteck PPM (572,366)-(732,478) = 160x112 (obj=105 HD-Asset)')
print('  Blockigkeit h45: 2x2 pixel=%.3f voll=%.3f | 4x4 pixel=%.3f voll=%.3f'
      % (blockfrac(h45rect, 2) + blockfrac(h45rect, 4)))
print('  Kantenenergie h45: gx=%.2f gy=%.2f' % edge(h45rect))
rr45 = r83[183:239, 286:366]
print('  r00083 gleiche Stelle (286,183)-(366,239), ohne Mauszeiger:')
print('    Blockigkeit r: 2x2 pixel=%.3f voll=%.3f | 4x4 pixel=%.3f voll=%.3f | Kanten gx=%.2f gy=%.2f'
      % (blockfrac(rr45, 2) + blockfrac(rr45, 4) + edge(rr45)))
for meth, name in [(Image.NEAREST, 'nearest'), (Image.BILINEAR, 'bilinear')]:
    up = np.asarray(Image.fromarray(rr45.astype(np.uint8)).resize((160, 112), meth)).astype(float)
    print('    %-8s 2x hoch: Blockigkeit 2x2 pixel=%.3f voll=%.3f | 4x4 pixel=%.3f voll=%.3f | Kanten gx=%.2f gy=%.2f'
          % ((name,) + blockfrac(up, 2) + blockfrac(up, 4) + edge(up)))
