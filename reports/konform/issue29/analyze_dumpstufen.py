#!/usr/bin/env python3
"""Issue #29: die 8 offenen Braunpixel anhand der vier Rohkomposit-Stufen aufloesen.

Erwartet die mit HD_DUMP_STEPS=1 HD_DUMP_FULL=1 HD_DUMP_DIV=1 erzeugten
2560x1920-Stufen (hd_step_1_hintergrund.ppm .. hd_step_4_kostueme.ppm) eines
frischen Sichtlaufs. Die 8 Zielkoordinaten sind die aus
reports/sicht/29-ab-default (hd.png, 1188x960) reproduzierten offenen Pixel;
jede Koordinate (x,y) entspricht im Vollaufloesungs-Komposit dem 2x2-Block
(2*x .. 2*x+1, 2*y .. 2*y+1).

Die HD-Kostuemflaeche wird vor der Einordnung wie im Engine-Ladepfad
aufbereitet (hdFillAlphaHoles 3 Durchgaenge, removeWhiteFringe), weil sonst
gefuellte Loecher und Fransen als unbekannt erscheinen.

Aufruf (Repo-Root):
  python3 reports/konform/issue29/analyze_dumpstufen.py \
    --stage-dir /opt/data/cache/scratch/29-dumpstufen/stufen \
    --old-hd reports/sicht/29-ab-default/hd.png \
    --old-8bit-nativ reports/sicht/29-ab-default/8bit_nativ.png \
    --assets /opt/data/local/comi-hd-repo/release/linux/hd
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

OPEN = [
    (610, 592),
    (607, 595),
    (665, 598),
    (604, 599),
    (602, 601),
    (595, 604),
    (595, 607),
    (599, 608),
]

STAGES = [
    ("s1", "hd_step_1_hintergrund.ppm"),
    ("s2", "hd_step_2_vordergrund.ppm"),
    ("s3", "hd_step_3_objekte.ppm"),
    ("s4", "hd_step_4_kostueme.ppm"),
]

BLIT_X, BLIT_Y = 1156, 576
SCL = 200
BG_CAM_X = 184
SHADOW_MIN_Y = 512


def load_rgb(path):
    im = Image.open(path).convert("RGB")
    return np.asarray(im).astype(int)


def tup(a):
    return tuple(int(v) for v in a)


def fill_alpha_holes(rgba, passes=3):
    a = rgba.copy()
    h, w = a.shape[:2]

    def pick(y, x):
        vals = (a[y, x - 1], a[y, x + 1], a[y - 1, x], a[y + 1, x])
        s = None
        n = 0
        for v in vals:
            if v[3] >= 128:
                s = v.copy()
                n += 1
        return s if n >= 2 else None

    letzte = []
    for pas in range(passes):
        neu = []
        if pas == 0:
            for y in range(1, h - 1):
                for x in range(1, w - 1):
                    if a[y, x, 3] >= 128:
                        continue
                    s = pick(y, x)
                    if s is not None:
                        neu.append((y, x, s))
        else:
            for y, x in letzte:
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if nx < 1 or ny < 1 or nx + 1 >= w or ny + 1 >= h:
                        continue
                    if a[ny, nx, 3] >= 128:
                        continue
                    s = pick(ny, nx)
                    if s is not None:
                        neu.append((ny, nx, s))
        if not neu:
            break
        for y, x, s in neu:
            a[y, x] = s
        letzte = [(y, x) for y, x, _ in neu]
    return a


def remove_white_fringe(a):
    a = a.copy()
    h, w = a.shape[:2]

    def weiss(y, x):
        return a[y, x, 0] >= 190 and a[y, x, 1] >= 190 and a[y, x, 2] >= 190

    def hat_rand(y, x):
        if x > 0 and a[y, x - 1, 3] < 32:
            return True
        if x + 1 < w and a[y, x + 1, 3] < 32:
            return True
        if y > 0 and a[y - 1, x, 3] < 32:
            return True
        if y + 1 < h and a[y + 1, x, 3] < 32:
            return True
        return False

    kand = []
    for y in range(h):
        for x in range(w):
            if a[y, x, 3] == 0:
                continue
            if weiss(y, x) and hat_rand(y, x):
                kand.append((y, x))
    for pas in range(10):
        if not kand:
            break
        for y, x in kand:
            a[y, x, 3] = 0
        if pas + 1 >= 10:
            break
        naechste = []
        for y, x in kand:
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if nx < 0 or nx >= w or ny < 0 or ny >= h:
                    continue
                al = a[ny, nx, 3]
                if al == 0 or al == 255:
                    continue
                if weiss(ny, nx) and hat_rand(ny, nx):
                    naechste.append((ny, nx))
        kand = naechste
    return a


def load_costume(assets):
    if not assets:
        return None
    p = Path(assets) / "costumes" / "LFLF_0001_AKOS_0002_aframe_22.png"
    if not p.is_file():
        return None
    raw = np.asarray(Image.open(p).convert("RGBA")).astype(int)
    return remove_white_fringe(fill_alpha_holes(raw, 3))


def load_background(assets):
    if not assets:
        return None
    p = Path(assets) / "backgrounds" / "0044_armsdlr.png"
    if not p.is_file():
        return None
    return np.asarray(Image.open(p).convert("RGB")).astype(int)


def costume_sample(cost, cx, cy):
    if cost is None:
        return None
    ox = cx - BLIT_X
    oy = cy - BLIT_Y
    if ox < 0 or oy < 0:
        return None
    sx = (ox * 255) // SCL
    sy = (oy * 255) // SCL
    if not (0 <= sx < cost.shape[1] and 0 <= sy < cost.shape[0]):
        return None
    return tup(cost[sy, sx])


def bg_sample(bg, cx, cy):
    if bg is None:
        return None
    ax = cx + BG_CAM_X
    if not (0 <= ax < bg.shape[1] and 0 <= cy < bg.shape[0]):
        return None
    return tup(bg[cy, ax])


def shadow_k(base, target):
    for k in range(256):
        exp = np.array([(base[i] * k) // 255 for i in range(3)])
        if np.array_equal(target, exp):
            return k
    return None


def label_subpixel(s1, s2, s3, s4, tex, native, y):
    if np.array_equal(s4, s3) and np.array_equal(s3, s2) and np.array_equal(s2, s1):
        return "hintergrund_unveraendert"
    if tex is not None:
        r, g, b, a = tex
        brown = 140 <= r <= 205 and 30 <= g <= 80 and b <= 15
        if a == 255 and brown and y >= SHADOW_MIN_Y and np.array_equal(s4, s3):
            return "step2.6_schattenmaske_mode3_braun_unveraendert"
        if a == 255 and np.array_equal(s4, (r, g, b)):
            return "step2.6_kostuem_deckend_a255"
        if 0 < a < 255:
            exp = np.array([
                (r * a + s3[0] * (255 - a)) // 255,
                (g * a + s3[1] * (255 - a)) // 255,
                (b * a + s3[2] * (255 - a)) // 255,
            ])
            if np.array_equal(s4, exp):
                return f"step2.6_kostuem_halb_a{a}"
        if a == 0:
            k = shadow_k(s1, s4)
            if k is not None:
                return f"step2.6_shadowblend_k{k}_auf_hintergrund"
            if np.array_equal(s4, s1):
                return "step2.6_alpha0_hintergrund_restore"
    if np.array_equal(s4, s3):
        if np.array_equal(s3, s2) and not np.array_equal(s2, s1):
            if tex is not None and tex[3] == 0:
                return "step2.6_alpha0_8bit_vordergrund_erhalten"
            return "step2_8bit_vordergrund_erhalten"
        return "step2.6_s3_erhalten"
    if native is not None and np.array_equal(s4, native):
        return "step2.6_8bit_rest"
    if np.array_equal(s4, s1):
        return "step2.6_hintergrund_restore"
    return "step2.6_unbekannt"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage-dir", required=True)
    ap.add_argument("--old-hd", default="reports/sicht/29-ab-default/hd.png")
    ap.add_argument("--old-8bit-nativ", default="reports/sicht/29-ab-default/8bit_nativ.png")
    ap.add_argument("--assets", default="/opt/data/local/comi-hd-repo/release/linux/hd")
    args = ap.parse_args()

    sd = Path(args.stage_dir)
    stages = {}
    for key, name in STAGES:
        p = sd / name
        if not p.is_file():
            raise SystemExit(f"FEHLER: Stufe fehlt: {p}")
        arr = load_rgb(p)
        if arr.shape[:2] != (1920, 2560):
            raise SystemExit(f"FEHLER: {p} ist {arr.shape[1]}x{arr.shape[0]}, erwartet 2560x1920")
        stages[key] = arr
        print(f"Stufe {key}: {p} {arr.shape[1]}x{arr.shape[0]}")

    old_hd = load_rgb(args.old_hd)
    native = load_rgb(args.old_8bit_nativ) if args.old_8bit_nativ and Path(args.old_8bit_nativ).is_file() else None
    cost = load_costume(args.assets)
    bg = load_background(args.assets)

    print()
    print("| # | alt (x,y) | Vollblock (2x,2y) | alt hd RGB | s4-2x2-Mittel | ok |")
    print("|---:|---|---|---|---|---|")
    for i, (x, y) in enumerate(OPEN, 1):
        blk = stages["s4"][2 * y:2 * y + 2, 2 * x:2 * x + 2]
        mean = blk.reshape(-1, 3).sum(axis=0) // 4
        ok = "OK" if np.array_equal(mean, old_hd[y, x]) else "ABWEICHUNG"
        print(f"| {i} | ({x},{y}) | ({2*x},{2*y}) | {tup(old_hd[y, x])} | {tup(mean)} | {ok} |")

    resolved = 0
    unresolved = 0
    print()
    for idx, (x, y) in enumerate(OPEN, 1):
        s4blk = stages["s4"][2 * y:2 * y + 2, 2 * x:2 * x + 2]
        s4mean = s4blk.reshape(-1, 3).sum(axis=0) // 4
        match = np.array_equal(s4mean, old_hd[y, x])
        stages_mean = {k: tup(stages[k][2 * y:2 * y + 2, 2 * x:2 * x + 2].reshape(-1, 3).sum(axis=0) // 4) for k, _ in STAGES}
        print(f"## {idx}: alt ({x},{y}), Block ({2*x},{2*y})..({2*x+1},{2*y+1}), "
              f"alt_hd={tup(old_hd[y, x])}, s4_mittel={tup(s4mean)}, {'OK' if match else 'ABWEICHUNG'}")
        print(f"  Mittel s1={stages_mean['s1']} s2={stages_mean['s2']} s3={stages_mean['s3']} s4={stages_mean['s4']}")
        labels = []
        unknown = False
        for dy in range(2):
            for dx in range(2):
                cx, cy = 2 * x + dx, 2 * y + dy
                vals = {k: tup(stages[k][cy, cx]) for k, _ in STAGES}
                tex = costume_sample(cost, cx, cy)
                bgs = bg_sample(bg, cx, cy)
                nat = tup(native[y // 2, x // 2]) if native is not None else None
                lab = label_subpixel(
                    stages["s1"][cy, cx], stages["s2"][cy, cx],
                    stages["s3"][cy, cx], stages["s4"][cy, cx],
                    tex, nat, cy,
                )
                labels.append(lab)
                if "unbekannt" in lab:
                    unknown = True
                pos = "tl" if (dx, dy) == (0, 0) else "tr" if (dx, dy) == (1, 0) else "bl" if (dx, dy) == (0, 1) else "br"
                print(f"  {pos} ({cx},{cy}): s1={vals['s1']} s2={vals['s2']} s3={vals['s3']} s4={vals['s4']} "
                      f"tex={tex} bg={bgs} native={nat} -> {lab}")
        if match and not unknown:
            resolved += 1
            status = "aufgeloest"
        else:
            unresolved += 1
            status = "nicht aufloesbar/Abweichung"
        print(f"  Labels: {', '.join(labels)} -> {status}")
        print()

    print(f"Summe: {len(OPEN)} Pixel; aufgeloest={resolved}, offen={unresolved}")


if __name__ == "__main__":
    main()
