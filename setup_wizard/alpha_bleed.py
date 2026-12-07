"""Alpha bleed for object cels: fill colour below alpha 0 before the 4x upscale.

The 1x RGB cel keeps the mask colour below transparent pixels. This helper
replaces that colour with the nearest visible border colour, leaves the alpha
untouched, upscales the filled RGB and carries the alpha separately (bilinear
plus a hard 50 percent cut). Only files in the output directory are written.

Alpha basis is the shipped 4x alpha downsampled to 1x with INTER_AREA. That
keeps the existing mask shape (including the alpha hole fixes from issue 34)
and makes the bleed the only changed variable.

This module is importable and has no CLI and no argument parsing of its own.
The pipeline calls :func:`upscale_objects`.
"""

import os
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

_SOURCE = _REFERENCE = _OUTPUT = _ALPHA_MODE = None
_KEYFILL = True
_KEY_DISTANCE = 20
_KEY_ALPHA = True
_ESRGAN = None


def key_alpha(im):
    """Alpha 0 on every palette entry whose colour is a measured mask colour.

    Die Maske wird je Raum aus den Randpixeln gewaehlt (mask_detect.room_mask_index). Trifft die
    Wahl einen anderen Eintrag als den Schluesselfarb-Eintrag des Bildes, bleibt dessen Flaeche
    deckend und wird als gruenes oder magentafarbenes Rechteck hochskaliert (Issue #44). Der
    Schluessel ist hier keine Farbfrage: die Palette steht im Bild, der Eintrag ist exakt
    vergleichbar. Rueckgabe 255 = deckend, 0 = transparent, in Cel-Groesse.
    """
    import numpy as np

    w, h = im.size
    if im.mode != "P":
        return np.full((h, w), 255, dtype=np.uint8)
    from mask_detect import MASK_COLOURS

    pal = np.array(im.getpalette()[:768]).reshape(-1, 3)
    idx = [i for i in range(len(pal)) if tuple(int(v) for v in pal[i]) in MASK_COLOURS]
    return np.where(np.isin(np.array(im), idx), 0, 255).astype(np.uint8)


def key_colour(rgb, alpha=None):
    """Dominant green key colour on the cel border, or None if there is none."""
    import numpy as np

    border = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]])
    if alpha is not None:
        aborder = np.concatenate([alpha[0], alpha[-1], alpha[:, 0], alpha[:, -1]])
        if (aborder < 128).any():
            border = border[aborder < 128]
    if border.size == 0:
        return None
    uniq, counts = np.unique(border, axis=0, return_counts=True)
    key = uniq[int(counts.argmax())].astype(int)
    r, g, b = key
    if g <= r + 40 or g <= b + 40:
        return None
    return key


def clean_key_mask(rgb, alpha, distance):
    """Fill the 1x key colour below transparency with the nearest border colour.

    ``alpha`` is the 1x alpha basis. Only pixels within ``distance`` of the green
    border key colour are replaced. This happens before scaling so the upscaler
    cannot mix key colour into the visible edge.
    """
    import numpy as np

    key = key_colour(rgb, alpha)
    if key is None:
        return rgb.copy()
    d = np.sqrt(((rgb.astype(int) - key) ** 2).sum(2))
    return flood_fill_border(rgb, d <= distance)


def flood_fill_border(rgb, holes):
    """Colour of the nearest visible pixel in every transparent pixel."""
    import cv2
    import numpy as np

    if not holes.any() or holes.all():
        return rgb.copy()
    dist, labels = cv2.distanceTransformWithLabels(
        (holes * 255).astype(np.uint8), cv2.DIST_L2, 3,
        labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(~holes)
    lookup = np.zeros(int(labels.max()) + 1, dtype=np.int64)
    lookup[labels[ys, xs]] = np.arange(len(ys))
    out = rgb.copy()
    my, mx = np.nonzero(holes)
    src = lookup[labels[my, mx]]
    out[my, mx] = rgb[ys[src], xs[src]]
    return out


def alpha_up(alpha, out_w, out_h, mode="bilinear"):
    """Carry the 1x alpha to the output size and cut it hard at 50 percent."""
    import cv2
    import numpy as np

    if mode == "nearest":
        soft = cv2.resize(alpha, (out_w, out_h), interpolation=cv2.INTER_NEAREST)
    else:
        soft = cv2.resize(alpha, (out_w, out_h), interpolation=cv2.INTER_LINEAR)
    return np.where(soft >= 128, 255, 0).astype(np.uint8)


def _load_esrgan():
    import sys

    scripts = os.path.join(ROOT, "scripts")
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    import upscale_esrgan
    return upscale_esrgan


def _init_worker(source, reference, output, alpha_mode, keyfill=True,
                 key_distance=20, key_transparent=True):
    global _SOURCE, _REFERENCE, _OUTPUT, _ALPHA_MODE, _KEYFILL, _KEY_DISTANCE, _ESRGAN, _KEY_ALPHA
    _SOURCE, _REFERENCE, _OUTPUT, _ALPHA_MODE = (
        source, reference, output, alpha_mode)
    _KEYFILL, _KEY_DISTANCE = bool(keyfill), int(key_distance)
    _KEY_ALPHA = bool(key_transparent)
    _ESRGAN = _load_esrgan()
    try:
        import torch
        torch.set_num_threads(int(os.environ.get("COMI_TORCH_THREADS", "1")))
    except Exception:
        pass


def _process_one(name):
    import cv2
    import numpy as np
    from PIL import Image

    src_path = os.path.join(_SOURCE, name)
    hd_path = os.path.join(_REFERENCE, name)
    out_path = os.path.join(_OUTPUT, name)
    if os.path.exists(out_path):
        return name, "skip", 0, 0

    src_im = Image.open(src_path)
    rgb = np.array(src_im.convert("RGB"))
    h, w = rgb.shape[:2]
    ref = np.array(Image.open(hd_path).convert("RGBA"))
    oh, ow = ref.shape[:2]
    down = cv2.INTER_NEAREST if _ALPHA_MODE == "nearest" else cv2.INTER_AREA
    src_alpha = cv2.resize(ref[:, :, 3], (w, h), interpolation=down)
    if _KEY_ALPHA:
        src_alpha = np.minimum(src_alpha, key_alpha(src_im))
    holes = src_alpha < 128

    if _KEYFILL:
        rgb = clean_key_mask(rgb, src_alpha, _KEY_DISTANCE)

    # Nur den belegten Teil durch das Netz schicken. Eine Objektebene ist eine 640x480-Leinwand,
    # auf der oft nur ein kleiner Ausschnitt Inhalt hat (gemessen 0,05 Prozent Flaeche). Die leere
    # Flaeche zu skalieren kostet Minuten je Datei und das Ergebnis ist dort ohnehin transparent.
    y0 = x0 = 0
    y1, x1 = h, w
    content = src_alpha >= 128
    if content.any():
        ys, xs = np.nonzero(content)
        m = 2
        cy0, cy1 = max(0, int(ys.min()) - m), min(h, int(ys.max()) + 1 + m)
        cx0, cx1 = max(0, int(xs.min()) - m), min(w, int(xs.max()) + 1 + m)
        if (cy1 - cy0) * (cx1 - cx0) < 0.4 * h * w:
            y0, y1, x0, x1 = cy0, cy1, cx0, cx1

    part_rgb = rgb[y0:y1, x0:x1]
    part_alpha = src_alpha[y0:y1, x0:x1]
    part_holes = part_alpha < 128
    filled = flood_fill_border(part_rgb, part_holes)
    # upscale_bgr erwartet BGR und gibt RGB zurueck (siehe model_forward), deshalb hier
    # nur der eine Weg RGB->BGR und kein Rueckweg.
    part_rgb4 = np.clip(_ESRGAN.upscale_bgr(filled[:, :, ::-1].copy()), 0, 255).astype(np.uint8)
    part_alpha4 = alpha_up(part_alpha, part_rgb4.shape[1], part_rgb4.shape[0], _ALPHA_MODE)

    out_rgb = np.zeros((oh, ow, 3), dtype=np.uint8)
    out_alpha = np.zeros((oh, ow), dtype=np.uint8)
    py, px = y0 * 4, x0 * 4
    out_rgb[py:py + part_rgb4.shape[0], px:px + part_rgb4.shape[1]] = part_rgb4

    # Alpha: die vorhandene 4x-Ebene ist die genaue Form. Sie durch Herunterskalieren und
    # Wiederhochskalieren zu schicken verschiebt Kanten um ein Pixel, und an diesen Kanten
    # zieht der Upscaler dann Randfarben ins Motiv (Farbsprenkel am Hut). Deshalb wird sie
    # uebernommen, nur die Schluesselfarben werden zusaetzlich transparent.
    if oh == h * 4 and ow == w * 4:
        out_alpha = ref[:, :, 3].copy()
        if _KEY_ALPHA:
            keys = np.repeat(np.repeat(key_alpha(src_im) == 0, 4, axis=0), 4, axis=1)
            out_alpha[keys] = 0
    else:
        out_alpha[py:py + part_alpha4.shape[0], px:px + part_alpha4.shape[1]] = part_alpha4
    rgba = np.dstack([out_rgb, out_alpha]).astype(np.uint8)
    Image.fromarray(rgba, "RGBA").save(out_path, optimize=True)
    return name, "ok", int((out_alpha != ref[:, :, 3]).sum()), int((src_alpha < 128).sum())


def upscale_objects(source, reference_hd, output, alpha_interp="bilinear",
                    workers=2, limit=0, progress=None, keyfill=True,
                    key_distance=20, key_transparent=True):
    """Bleed 1x object cels and write the 4x RGBA result to ``output``.

    With ``keyfill`` the green key colour is filled on the 1x cel before the
    alpha bleed and the upscale. ``reference_hd`` supplies the shipped 4x alpha
    basis. ``progress`` is an optional callable ``(done, total, name)``.
    Returns a stats dictionary.
    """
    names = sorted(n for n in os.listdir(source) if n.endswith(".png"))
    if limit:
        names = names[:limit]
    os.makedirs(output, exist_ok=True)

    t0 = time.time()
    written = skipped = filled_total = alpha_diff = 0
    if workers and workers > 1:
        import multiprocessing as mp

        with mp.Pool(workers, initializer=_init_worker,
                     initargs=(source, reference_hd, output, alpha_interp,
                               keyfill, key_distance, key_transparent)) as pool:
            results = pool.imap_unordered(_process_one, names, chunksize=1)
            for i, (name, status, adiff, nfill) in enumerate(results, 1):
                if status == "ok":
                    written += 1
                    alpha_diff += adiff
                    filled_total += nfill
                else:
                    skipped += 1
                if progress:
                    progress(i, len(names), name)
    else:
        _init_worker(source, reference_hd, output, alpha_interp, keyfill,
                     key_distance, key_transparent)
        for i, name in enumerate(names, 1):
            name, status, adiff, nfill = _process_one(name)
            if status == "ok":
                written += 1
                alpha_diff += adiff
                filled_total += nfill
            else:
                skipped += 1
            if progress:
                progress(i, len(names), name)

    return {
        "files": len(names),
        "written": written,
        "skipped": skipped,
        "alpha_diff": alpha_diff,
        "filled": filled_total,
        "seconds": time.time() - t0,
    }
