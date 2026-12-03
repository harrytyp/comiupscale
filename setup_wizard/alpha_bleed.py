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
_ESRGAN = None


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


def _init_worker(source, reference, output, alpha_mode):
    global _SOURCE, _REFERENCE, _OUTPUT, _ALPHA_MODE, _ESRGAN
    _SOURCE, _REFERENCE, _OUTPUT, _ALPHA_MODE = (
        source, reference, output, alpha_mode)
    _ESRGAN = _load_esrgan()
    try:
        import torch
        torch.set_num_threads(1)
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

    rgb = np.array(Image.open(src_path).convert("RGB"))
    h, w = rgb.shape[:2]
    ref = np.array(Image.open(hd_path).convert("RGBA"))
    oh, ow = ref.shape[:2]
    down = cv2.INTER_NEAREST if _ALPHA_MODE == "nearest" else cv2.INTER_AREA
    src_alpha = cv2.resize(ref[:, :, 3], (w, h), interpolation=down)
    holes = src_alpha < 128

    filled = flood_fill_border(rgb, holes)
    # upscale_bgr erwartet BGR und gibt RGB zurueck (siehe model_forward), deshalb hier
    # nur der eine Weg RGB->BGR und kein Rueckweg.
    out_rgb = np.clip(_ESRGAN.upscale_bgr(filled[:, :, ::-1].copy()), 0, 255).astype(np.uint8)
    out_alpha = alpha_up(src_alpha, ow, oh, _ALPHA_MODE)
    rgba = np.dstack([out_rgb, out_alpha]).astype(np.uint8)
    Image.fromarray(rgba, "RGBA").save(out_path, optimize=True)
    return name, "ok", int((out_alpha != ref[:, :, 3]).sum()), int(holes.sum())


def upscale_objects(source, reference_hd, output, alpha_interp="bilinear",
                    workers=2, limit=0, progress=None):
    """Bleed 1x object cels and write the 4x RGBA result to ``output``.

    ``reference_hd`` supplies the shipped 4x alpha basis. ``progress`` is an
    optional callable ``(done, total, name)``. Returns a stats dictionary.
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
                     initargs=(source, reference_hd, output, alpha_interp)) as pool:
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
        _init_worker(source, reference_hd, output, alpha_interp)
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
