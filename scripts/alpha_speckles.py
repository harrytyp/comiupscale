#!/usr/bin/env python3
"""Kleine Alpha-0-Inseln (Sprenkel) in Masken/Objekttexturen finden und schliessen.

Eine Insel ist ein zusammenhaengender Alpha-0-Bereich (8er-Nachbarschaft), der den
Bildrand nicht beruehrt und weniger als ``max_hole`` Pixel gross ist. Gewollte
grosse Innenloecher (Rahmen, Fenster, Kranz) bleiben unangetastet.

Die Funktionen arbeiten nur auf dem Alpha-Kanal. RGB wird nie veraendert. Kleine
Inseln werden geglaettet geschlossen: jeder Lochpixel uebernimmt den Median (oder
Mittelwert) seiner bereits deckenden Nachbarn, schichtweise von aussen nach innen.
Der Median erhaelt Kanten; bei weichen Masken entstehen dadurch Zwischenwerte statt
eines harten Sprungs auf 255, bei binaeren Masken ist der Nachbarwert ohnehin 255.
"""
import numpy as np


def _label_zero(zero):
    """Labelt die True-Pixel in `zero` mit 8er-Nachbarschaft.

    Rueckgabe: (labels, areas, bboxes) wobei bboxes je Component
    (x, y, w, h) ist. Component 0 ist der Hintergrund.
    """
    if not zero.any():
        return np.zeros(zero.shape, dtype=np.int32), [0], [(0, 0, 0, 0)]
    h, w = zero.shape
    try:
        import cv2
        n, labels, stats, _ = cv2.connectedComponentsWithStats(
            zero.astype(np.uint8), connectivity=8)
        areas = [int(stats[i, cv2.CC_STAT_AREA]) for i in range(n)]
        bboxes = [(int(stats[i, cv2.CC_STAT_LEFT]), int(stats[i, cv2.CC_STAT_TOP]),
                   int(stats[i, cv2.CC_STAT_WIDTH]), int(stats[i, cv2.CC_STAT_HEIGHT]))
                  for i in range(n)]
        return labels.astype(np.int32), areas, bboxes
    except Exception:
        pass
    try:
        from scipy import ndimage
        labels, n = ndimage.label(zero, structure=np.ones((3, 3), dtype=np.uint8))
        labels = labels.astype(np.int32)
        areas = [0] + [int(v) for v in np.bincount(labels.ravel(), minlength=n + 1)[1:]]
        slices = ndimage.find_objects(labels)
        bboxes = [(0, 0, 0, 0)]
        for i in range(1, n + 1):
            sl = slices[i - 1]
            if sl is None:
                bboxes.append((0, 0, 0, 0))
                continue
            bboxes.append((sl[1].start, sl[0].start,
                           sl[1].stop - sl[1].start, sl[0].stop - sl[0].start))
        return labels, areas, bboxes
    except Exception:
        pass
    # Reiner Python-Fallback, nur fuer kleine Testbilder ohne cv2/scipy.
    labels = np.zeros(zero.shape, dtype=np.int32)
    areas = [0]
    bboxes = [(0, 0, 0, 0)]
    ys, xs = np.nonzero(zero)
    current = 0
    for sy, sx in zip(ys.tolist(), xs.tolist()):
        if labels[sy, sx]:
            continue
        current += 1
        stack = [(sy, sx)]
        labels[sy, sx] = current
        count = 0
        minx = maxx = sx
        miny = maxy = sy
        while stack:
            y, x = stack.pop()
            count += 1
            if x < minx: minx = x
            if x > maxx: maxx = x
            if y < miny: miny = y
            if y > maxy: maxy = y
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if not (dy or dx):
                        continue
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < h and 0 <= nx < w and zero[ny, nx] and not labels[ny, nx]:
                        labels[ny, nx] = current
                        stack.append((ny, nx))
        areas.append(count)
        bboxes.append((minx, miny, maxx - minx + 1, maxy - miny + 1))
    return labels, areas, bboxes


def analysiere_alpha(alpha, max_hole=64):
    """Zerlegt Alpha-0-Bereiche und trennt kleine Inseln von grossen Loechern.

    Rueckgabe (labels, small_ids, small_areas, big_areas). Randberuehrende
    Bereiche werden verworfen.
    """
    alpha = np.asarray(alpha)
    h, w = alpha.shape[:2]
    zero = alpha == 0
    labels, areas, bboxes = _label_zero(zero)
    small_ids = []
    small_areas = []
    big_areas = []
    for i in range(1, len(areas)):
        x, y, bw, bh = bboxes[i]
        if x == 0 or y == 0 or x + bw == w or y + bh == h:
            continue
        area = int(areas[i])
        if area < max_hole:
            small_ids.append(i)
            small_areas.append(area)
        else:
            big_areas.append(area)
    return labels, small_ids, small_areas, big_areas


def _naechster_wert(alpha, known):
    """Wert des naechsten bekannten (Alpha > 0) Pixels fuer jeden Bildpunkt."""
    src = np.where(known, 0, 255).astype(np.uint8)
    try:
        import cv2
        _, labels = cv2.distanceTransformWithLabels(
            src, cv2.DIST_L2, 3, labelType=cv2.DIST_LABEL_PIXEL)
        ys, xs = np.nonzero(known)
        if len(ys) == 0:
            return alpha
        zero_labels = labels[ys, xs]
        lut = np.zeros(int(labels.max()) + 1, dtype=alpha.dtype)
        lut[zero_labels] = alpha[ys, xs]
        return lut[labels].astype(alpha.dtype)
    except Exception:
        fallback = alpha.copy()
        fallback[~known] = 255
        return fallback


def _glaette_inseln(alpha, known, mask, methode="median"):
    """Fuellt `mask` schichtweise mit Median/Mittelwert der bekannten 8-Nachbarn."""
    if methode not in ("median", "mean"):
        raise ValueError("methode muss 'median' oder 'mean' sein")
    neu = alpha.copy()
    bekannt = known.copy()
    offen = mask.copy()
    h, w = alpha.shape
    offsets = ((-1, -1), (-1, 0), (-1, 1), (0, -1),
               (0, 1), (1, -1), (1, 0), (1, 1))
    while offen.any():
        ys, xs = np.nonzero(offen)
        vals = np.full((len(ys), len(offsets)), np.nan, dtype=np.float32)
        for k, (dy, dx) in enumerate(offsets):
            ny = ys + dy
            nx = xs + dx
            gueltig = (ny >= 0) & (ny < h) & (nx >= 0) & (nx < w)
            if not gueltig.any():
                continue
            nyc = np.clip(ny, 0, h - 1)
            nxc = np.clip(nx, 0, w - 1)
            gueltig &= bekannt[nyc, nxc]
            if gueltig.any():
                vals[gueltig, k] = neu[nyc[gueltig], nxc[gueltig]]
        hat_wert = ~np.isnan(vals).all(axis=1)
        if not hat_wert.any():
            break
        if methode == "mean":
            ersatz = np.nanmean(vals[hat_wert], axis=1)
        else:
            ersatz = np.nanmedian(vals[hat_wert], axis=1)
        yh = ys[hat_wert]
        xh = xs[hat_wert]
        neu[yh, xh] = np.clip(np.rint(ersatz), 0, 255).astype(neu.dtype)
        bekannt[yh, xh] = True
        offen[yh, xh] = False
    if offen.any():
        if known.any():
            ersatz = _naechster_wert(alpha, known)
            neu[offen] = ersatz[offen]
        else:
            neu[offen] = 255
    return neu


def schliesse_kleine_alpha_inseln(alpha, max_hole=64, methode="median"):
    """Schliesst kleine Alpha-0-Inseln geglaettet, ohne RGB oder grosse Loecher zu aendern.

    methode='median' (Standard) erhaelt Kanten, methode='mean' mittelt die Nachbarschaft.
    Rueckgabe: (alpha_neu, anzahl_inseln, insel_pixel, grosse_loecher, mask_gefuellt)
    """
    alpha = np.asarray(alpha)
    labels, small_ids, small_areas, big_areas = analysiere_alpha(alpha, max_hole)
    if not small_ids:
        return alpha.copy(), 0, 0, big_areas, np.zeros(alpha.shape, dtype=bool)
    mask = np.isin(labels, small_ids)
    known = alpha > 0
    neu = alpha.copy()
    if known.any():
        neu = _glaette_inseln(alpha, known, mask, methode)
    else:
        neu[mask] = 255
    return neu, len(small_ids), int(mask.sum()), big_areas, mask


def zaehle_alpha_sprenkel(alpha, max_hole=64):
    """Kennzahlen einer Alphamaske: kleine Inseln, Pixel, grosse Loecher."""
    _labels, small_ids, small_areas, big_areas = analysiere_alpha(alpha, max_hole)
    return {
        "small_holes": len(small_ids),
        "small_px": int(sum(small_areas)),
        "big_holes": len(big_areas),
        "big_max_px": int(max(big_areas)) if big_areas else 0,
    }
