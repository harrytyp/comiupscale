#!/usr/bin/env python3
"""Selbsttest fuer scripts/mask_index.py (stdlib unittest, kein pytest noetig).

Aufruf:  python3 tests/test_mask_index.py
Braucht Pillow und numpy.
"""
import os
import sys
import unittest

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import mask_index as mi  # noqa: E402


def flat_palette():
    return [0] * 768


def set_palette_entry(pal, idx, rgb):
    pal[idx * 3:idx * 3 + 3] = list(rgb)


def palette_image(width, height, fill, pal, pixels=()):
    im = Image.new("P", (width, height), fill)
    im.putpalette(pal)
    px = im.load()
    for x, y, idx in pixels:
        px[x, y] = idx
    return im


def border_corner_image(idx, width=10, height=10):
    pal = flat_palette()
    pixels = []
    for x in range(width):
        pixels.append((x, 0, idx))
        pixels.append((x, height - 1, idx))
    for y in range(height):
        pixels.append((0, y, idx))
        pixels.append((width - 1, y, idx))
    for y in range(1, 5):
        for x in range(1, 7):
            pixels.append((x, y, idx))
    return palette_image(width, height, 7, pal, pixels)


class MaskIndexTest(unittest.TestCase):
    def test_magenta_palette_entries_finds_magenta_and_respects_boundaries(self):
        pal = flat_palette()
        set_palette_entry(pal, 10, (201, 59, 151))   # R>200, B>150, G<60 -> Treffer
        set_palette_entry(pal, 20, (200, 0, 200))    # R=200 ist kein Treffer
        set_palette_entry(pal, 30, (255, 60, 255))   # G=60 ist kein Treffer
        set_palette_entry(pal, 40, (255, 0, 150))    # B=150 ist kein Treffer
        set_palette_entry(pal, 50, (255, 0, 151))    # Treffer
        set_palette_entry(pal, 255, (255, 0, 255))   # Treffer
        self.assertEqual(mi.magenta_palette_entries(pal), [10, 50, 255])

    def test_border_pixels_3x3_returns_duplicated_corners_and_edges(self):
        arr = np.arange(9, dtype=np.uint8).reshape(3, 3)
        border = mi.border_pixels(arr)
        self.assertEqual(border.shape, (12,))
        np.testing.assert_array_equal(
            border,
            [0, 1, 2, 6, 7, 8, 0, 3, 6, 2, 5, 8],
        )
        self.assertEqual(int((border == 0).sum()), 2)
        self.assertEqual(int((border == 2).sum()), 2)
        self.assertEqual(int((border == 6).sum()), 2)
        self.assertEqual(int((border == 8).sum()), 2)
        self.assertNotIn(4, border)

    def test_mask_index_magenta_255_on_border_returns_255(self):
        pal = flat_palette()
        set_palette_entry(pal, 255, (255, 0, 255))
        pixels = []
        for x in range(10):
            pixels.append((x, 0, 255))
            pixels.append((x, 9, 255))
        for y in range(10):
            pixels.append((0, y, 255))
            pixels.append((9, y, 255))
        for y in range(1, 5):
            for x in range(1, 7):
                pixels.append((x, y, 255))
        im = palette_image(10, 10, 7, pal, pixels)
        info = mi.mask_index(im)
        self.assertIsNotNone(info)
        self.assertEqual(info["index"], 255)
        self.assertFalse(info["from_extra"])
        self.assertAlmostEqual(info["border_share"], 1.0)
        self.assertAlmostEqual(info["image_share"], 0.60)

    def test_mask_index_extra_index_39_on_border_returns_39(self):
        pal = flat_palette()
        set_palette_entry(pal, 39, (1, 2, 3))
        im = border_corner_image(39)
        info = mi.mask_index(im, extra_indices=(39,))
        self.assertIsNotNone(info)
        self.assertEqual(info["index"], 39)
        self.assertTrue(info["from_extra"])
        self.assertAlmostEqual(info["border_share"], 1.0)
        self.assertAlmostEqual(info["image_share"], 0.60)

    def test_mask_index_border_share_below_threshold_returns_none(self):
        pal = flat_palette()
        set_palette_entry(pal, 255, (255, 0, 255))
        pixels = [(x, 0, 255) for x in range(1, 10)]
        im = palette_image(25, 25, 7, pal, pixels)
        arr = np.array(im)
        self.assertAlmostEqual(float((mi.border_pixels(arr) == 255).mean()), 0.09)
        self.assertIsNone(mi.mask_index(im, border_min_share=0.10))

    def test_mask_index_magenta_only_inside_returns_none(self):
        pal = flat_palette()
        set_palette_entry(pal, 255, (255, 0, 255))
        pixels = [(x, y, 255) for y in range(2, 5) for x in range(2, 5)]
        im = palette_image(10, 10, 7, pal, pixels)
        self.assertIsNone(mi.mask_index(im))

    def test_mask_index_rgb_image_returns_none(self):
        im = Image.new("RGB", (4, 4), (255, 0, 255))
        self.assertIsNone(mi.mask_index(im))

    def test_mask_index_palette_image_without_palette_returns_none(self):
        im = Image.new("P", (4, 4), 255)
        self.assertFalse(im.getpalette())
        self.assertIsNone(mi.mask_index(im))

    def test_mask_index_higher_border_share_wins(self):
        pal = flat_palette()
        set_palette_entry(pal, 10, (255, 0, 255))
        set_palette_entry(pal, 20, (210, 0, 160))
        pixels = [(x, 0, 10) for x in range(10)]
        pixels.extend((x, y, 10) for y in range(1, 8) for x in range(1, 9))
        for y in range(1, 10):
            pixels.append((0, y, 20))
            pixels.append((9, y, 20))
        for x in range(1, 9):
            pixels.append((x, 9, 20))
        im = palette_image(10, 10, 7, pal, pixels)
        info = mi.mask_index(im)
        self.assertIsNotNone(info)
        self.assertEqual(info["index"], 20)
        self.assertFalse(info["from_extra"])
        self.assertAlmostEqual(info["border_share"], 0.70)
        self.assertAlmostEqual(info["image_share"], 0.26)

    def test_mask_index_border_share_at_threshold_is_accepted(self):
        pal = flat_palette()
        set_palette_entry(pal, 255, (255, 0, 255))
        pixels = [(x, 0, 255) for x in range(1, 11)]
        im = palette_image(25, 25, 7, pal, pixels)
        info = mi.mask_index(im)
        self.assertIsNotNone(info)
        self.assertEqual(info["index"], 255)
        self.assertAlmostEqual(info["border_share"], 0.10)


if __name__ == "__main__":
    unittest.main()
