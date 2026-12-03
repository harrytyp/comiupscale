#!/usr/bin/env python3
"""Reproduziert die Messwerte fuer Issue #27 (Raum 25, Banjo).

Aufruf (venv mit Pillow/numpy):
  /opt/data/local/comi-hd-repo/venv/bin/python \
      reports/konform/issue27/measure_issue27.py

Die h-Dumps sind 1280x960, also 2x Bildschirm (640x480); ein h-Pixel ist ein
2x2-Block des 2560x1920-Komposits. Kamera in Raum 25: xstart=344, also
camX=1376 im HD-Hintergrund. Die 8-Bit-Vorlage liegt in dieser Kamera links in
den ersten 296 Bildschirmspalten; die rechten 344 Spalten waren vor dem Fix
reiner HD-Hintergrund.
"""
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
HD = Path('/opt/data/local/comi-hd-repo/release/linux/game/hd')
CAM_X = 344
CAM_Y = 0
HD_SCALE = 4


def rgb(path):
    return np.asarray(Image.open(path).convert('RGB')).astype(np.float32)


def rgba(path):
    return np.asarray(Image.open(path).convert('RGBA')).astype(np.float32)


def bg_crop(path, cam_x=CAM_X, cam_y=CAM_Y):
    """HD-Bild an der Kamera auf die h-Dump-Aufloesung bringen (2x2-Mittel)."""
    bg = rgb(path)
    sub = bg[cam_y * HD_SCALE:cam_y * HD_SCALE + 1920,
             cam_x * HD_SCALE:cam_x * HD_SCALE + 2560]
    return sub.reshape(960, 2, 1280, 2, 3).mean(axis=(1, 3))


def region_mad(img, ref, x0, x1):
    d = np.abs(img[:, x0:x1] - ref[:, x0:x1]).mean(axis=2)
    return float(d.mean()), float(100 * (d > 10).mean())


def main():
    before = rgb(HERE / 'before_h.png')
    after = rgb(HERE / 'after_h.png')
    bg = bg_crop(HD / 'backgrounds' / 'bg_0025.png')
    wrong = bg_crop(HD / 'backgrounds' / '0025_banjo.png')
    extract = rgb(HERE / 'extract_0025_bg.png')

    print('== Kamera / Vordergrundanteil (cam.txt)')
    for name in ('before_cam.txt', 'after_cam.txt'):
        print(' ', name, (HERE / name).read_text().splitlines()[0])

    print('\n== Hintergrunddateien (HD gegen Extraktion, 1280x480)')
    bg_small = np.asarray(Image.fromarray(rgb(HD / 'backgrounds' / 'bg_0025.png')
                                          .astype(np.uint8)).resize((1280, 480), Image.BOX))
    wrong_small = np.asarray(Image.fromarray(rgb(HD / 'backgrounds' / '0025_banjo.png')
                                             .astype(np.uint8)).resize((1280, 480), Image.BOX))
    for label, img in (('bg_0025.png', bg_small), ('0025_banjo.png', wrong_small)):
        d = np.abs(img.astype(np.float32) - extract).mean(axis=2)
        print(f'  {label:14s} vs Extraktion 0025_bg.png: MAD {d.mean():7.2f}')

    print('\n== h-Dump vor/nach Fix (Fenster links 0..295, rechts 296..639)')
    for name, img in (('vorher ', before), ('nachher', after)):
        print(f'  {name}: gesamt')
        for label, (x0, x1) in (('links 0..295', (0, 592)), ('rechts 296..639', (592, 1280))):
            m_bg, p_bg = region_mad(img, bg, x0, x1)
            m_wr, p_wr = region_mad(img, wrong, x0, x1)
            print(f'    {label:14s} bg_0025 MAD {m_bg:6.2f} (>10 {p_bg:5.1f}%)  '
                  f'0025_banjo MAD {m_wr:6.2f} (>10 {p_wr:5.1f}%)')

    changed = int((np.abs(before - after).mean(axis=2) > 10).sum())
    print(f'\n== Vorher/Nachher: {changed} h-Pixel (>10) geaendert')

    print('\n== Banjo-Koerper (akos 0146): HD-Textur an hdCX=-1376, hdCY=0')
    tex = rgba(HD / 'costumes' / 'LFLF_0025_AKOS_0146_aframe_1.png')
    part = tex[:, 1376:2560]
    placed = part[:, :, :3][:1920, :1184].reshape(960, 2, 592, 2, 3).mean(axis=(1, 3))
    alpha = part[:, :, 3][:1920, :1184].reshape(960, 2, 592, 2).min(axis=(1, 3)) > 128
    for name, img in (('vorher ', before), ('nachher', after)):
        d = np.abs(img[:, :592] - placed).mean(axis=2)
        print(f'  {name}: MAD {d[alpha].mean():7.2f} auf {int(alpha.sum())} sichtbaren h-Pixeln')

    print('\n== Roh-Cel gegen HD-Textur (Issue-Kandidat 4: Weisser Hals)')
    for raw_name, hd_name in (('rawcel_0146_aframe_1.png', 'LFLF_0025_AKOS_0146_aframe_1.png'),
                              ('rawcel_0149_aframe_0.png', 'LFLF_0025_AKOS_0149_aframe_0.png')):
        raw = rgba(HERE / raw_name)
        hd = rgba(HD / 'costumes' / hd_name)
        rep = np.repeat(np.repeat(raw, 4, axis=0), 4, axis=1)
        vis = rep[:, :, 3] > 0
        d = np.abs(rep[:, :, :3] - hd[:, :, :3]).mean(axis=2)
        f = hd[:, :, :3][hd[:, :, 3] > 0]
        white = 100 * (f.min(axis=1) > 210).mean() if len(f) else 0.0
        print(f'  {hd_name:36s} raw*4 vs HD MAD {d[vis].mean():5.2f}, '
              f'sichtbar {100 * (hd[:, :, 3] > 0).mean():4.1f}%, '
              f'Mittel {f.mean(axis=0).round(1)}, weiss {white:4.1f}%')


if __name__ == '__main__':
    main()
