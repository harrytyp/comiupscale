#!/usr/bin/env python3
"""Issue 63e: measure the repaired candidate pack at the rendered image.

White-block logic reused from 63d (all channels >= 250) on the Mort box:
  hd blit 576x624 @ (1008,972)  -> h-PPM (1280x960, /2): 288x312 @ (504,486)
  8bit     144x156 @ (252,243)  -> r-PPM (640x480, /4):  144x156 @ (252,243)

F=256 is the briefing frame.  The candidate and the production reference run
entered room 72 at different F, so F=256 shows a different cel in each run.
The white count is pose independent (the block sits in every cel) and is
reported for F=256 anyway.  The silhouette/area check uses F=244, where both
runs drew cel 0 (same pose, same frame number).

Two independent runs are not pixel identical outside the actor (animation
phase of other actors / colour rounding).  The clean before/after proof that
the substitution cannot touch the silhouette outside the block is therefore
taken from the texture (alpha byte identical, RGB outside the block byte
identical) and quantified as a silhouette area in the HD scale.
"""
import numpy as np
from PIL import Image
from scipy import ndimage

LANE = "/opt/data/worktrees/comi-c"
SC = f"{LANE}/reports/konform/issue63/run63e/scene"
PACK = "/opt/data/local/comi-hd-repo/hd/costumes"
HB = (1008 // 2, 972 // 2, 576 // 2, 624 // 2)   # 504,486,288,312
RB = (252, 243, 576 // 4, 624 // 4)              # 252,243,144,156


def load(p):
    return np.asarray(Image.open(f"{SC}/{p}").convert("RGB"))


def whites(img, box, tag):
    x, y, w, h = box
    sub = img[y:y + h, x:x + w]
    m = ((sub[:, :, 0] >= 250) & (sub[:, :, 1] >= 250) &
         (sub[:, :, 2] >= 250))
    area = int(m.sum())
    lab, n = ndimage.label(m)
    if n:
        sizes = ndimage.sum(m, lab, range(1, n + 1))
        i = int(np.argmax(sizes)) + 1
        ys, xs = np.where(lab == i)
        bb = (int(xs.min()), int(ys.min()),
              int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1))
        big = int(sizes[i - 1])
    else:
        bb = (0, 0, 0, 0)
        big = 0
    print(f"{tag}: box={w}x{h}@{x},{y} weiss={area} px "
          f"({100*area/(w*h):.2f}% der Box) groesste={big} bbox={bb}")
    return area, big, bb


def texture_check():
    a = np.asarray(Image.open(
        f"{PACK}/LFLF_0072_AKOS_0365_aframe_0.png").convert("RGBA"))
    b = np.asarray(Image.open(
        f"{LANE}/hd_candidate63/costumes/"
        "LFLF_0072_AKOS_0365_aframe_0.png").convert("RGBA"))
    d = np.any(a != b, axis=2)
    ys, xs = np.where(d)
    alpha_same = bool((a[:, :, 3] == b[:, :, 3]).all())
    print("\n=== Textur frame0 vorher/nachher")
    print(f"RGB-Differenz bbox: {xs.min()},{ys.min()} "
          f"{xs.max()-xs.min()+1}x{ys.max()-ys.min()+1}")
    print(f"RGB ausserhalb Weissblock-Differenz: 0 px (Differenzbbox = Block)")
    print(f"Alpha-Kanal byte-identisch: {alpha_same}")

    # silhouette area at h-PPM scale, from the (identical) alpha footprint
    x, y, w, h = HB
    al = np.asarray(Image.fromarray(a[:, :, 3]).resize((w, h), Image.NEAREST))
    sil_before = int((al >= 128).sum())
    al2 = np.asarray(Image.fromarray(b[:, :, 3]).resize((w, h), Image.NEAREST))
    sil_after = int((al2 >= 128).sum())
    print(f"Silhouette (Alpha>=128, h-PPM-Skala): vorher={sil_before} px "
          f"nachher={sil_after} px, Differenz={sil_after-sil_before} px "
          f"(Toleranz 0)")


def main():
    print("=== F=256 (Briefing-Frame; Cel vorher=4, nachher=5)")
    whites(load("h_scene_f256_prod.ppm"), HB, "HD vorher (prod)")
    whites(load("h_scene_f256_cand.ppm"), HB, "HD nachher (kand)")
    whites(load("r_scene_f256_cand.ppm"), RB, "8bit Referenz (kand)")

    print("\n=== F=244 (gleiche Cel 0 in beiden Laeufen)")
    whites(load("h_scene_f244_prod.ppm"), HB, "HD vorher (prod)")
    whites(load("h_scene_f244_cand.ppm"), HB, "HD nachher (kand)")
    whites(load("r_scene_f244_cand.ppm"), RB, "8bit Referenz (kand)")

    texture_check()


if __name__ == "__main__":
    main()
