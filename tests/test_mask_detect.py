#!/usr/bin/env python3
"""Regeln der Maskenerkennung aus scripts/mask_detect.py.

Aufruf: ./venv/bin/python3 tests/test_mask_detect.py
"""
import os
import sys
import unittest

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import mask_detect  # noqa: E402


def make_palette(mask_index=255, mask_colour=(227, 0, 195)):
    palette = [0] * (256 * 3)
    palette[5 * 3:5 * 3 + 3] = [0, 0, 0]
    palette[mask_index * 3:mask_index * 3 + 3] = list(mask_colour)
    return palette


def make_p_image(border_index, interior_index=0, size=10, palette=None):
    im = Image.new("P", (size, size), interior_index)
    pixels = im.load()
    for x in range(size):
        pixels[x, 0] = border_index
        pixels[x, size - 1] = border_index
    for y in range(size):
        pixels[0, y] = border_index
        pixels[size - 1, y] = border_index
    im.putpalette(palette if palette is not None else make_palette())
    return im


def make_mixed_border_p_image(size=10):
    im = make_p_image(0, size=size)
    pixels = im.load()
    half = size // 2
    for x in range(half, size):
        pixels[x, 0] = 1
        pixels[x, size - 1] = 1
    for y in range(half, size):
        pixels[0, y] = 1
        pixels[size - 1, y] = 1
    return im


class MaskDetectTest(unittest.TestCase):
    def test_dominant_border_index_uniform_all_seven(self):
        arr = np.full((10, 10), 7, dtype=np.uint8)
        self.assertEqual(mask_detect.dominant_border_index(arr), (7, 1.0, 1.0))

    def test_dominant_border_index_mixed_border_returns_none(self):
        arr = np.zeros((10, 10), dtype=np.uint8)
        arr[0, :5] = 0
        arr[0, 5:] = 1
        arr[-1, :5] = 0
        arr[-1, 5:] = 1
        arr[:5, 0] = 0
        arr[5:, 0] = 1
        arr[:5, -1] = 0
        arr[5:, -1] = 1
        self.assertIsNone(mask_detect.dominant_border_index(arr))

    def test_dominant_border_index_small_area_island_returns_none(self):
        arr = np.full((30, 30), 5, dtype=np.uint8)
        arr[0, :] = 7
        arr[-1, :] = 7
        arr[:, 0] = 7
        arr[:, -1] = 7
        arr[15:17, 15:17] = 7
        self.assertIsNone(mask_detect.dominant_border_index(arr))

    def test_dominant_border_index_custom_border_min_shifts_threshold(self):
        arr = np.full((10, 10), 5, dtype=np.uint8)
        arr[0, :] = 7
        arr[-1, :] = 7
        arr[:, 0] = 7
        expected = (7, 0.8, 0.28)
        self.assertEqual(mask_detect.dominant_border_index(arr), expected)
        self.assertEqual(
            mask_detect.dominant_border_index(arr, border_min=0.8), expected
        )
        self.assertIsNone(mask_detect.dominant_border_index(arr, border_min=0.9))

    def test_colour_is_mask_like_accepts_known_mask_colours(self):
        for colour in ((227, 0, 195), (107, 199, 27), (0, 255, 0)):
            with self.subTest(colour=colour):
                self.assertTrue(mask_detect.colour_is_mask_like(colour))

    def test_colour_is_mask_like_tolerance_boundary(self):
        self.assertTrue(mask_detect.colour_is_mask_like((227 + 24, 0, 195)))
        self.assertTrue(mask_detect.colour_is_mask_like((227, 0, 195 + 24)))

    def test_colour_is_mask_like_rejects_beyond_tolerance(self):
        self.assertFalse(mask_detect.colour_is_mask_like((227 + 25, 0, 195)))
        self.assertFalse(mask_detect.colour_is_mask_like((227, 0, 195 + 25)))

    def test_colour_is_mask_like_rejects_logo_blue(self):
        self.assertFalse(mask_detect.colour_is_mask_like((0, 87, 171)))

    def test_colour_is_mask_like_rejects_none(self):
        self.assertFalse(mask_detect.colour_is_mask_like(None))

    def test_room_mask_index_requires_vote_share(self):
        images = [
            make_p_image(255),
            make_p_image(255),
            make_p_image(255),
            make_p_image(5),
        ]
        self.assertEqual(mask_detect.room_mask_index(images), (None, 3, 4))

    def test_room_mask_index_accepts_lower_vote_share_with_palette(self):
        images = [
            make_p_image(255),
            make_p_image(255),
            make_p_image(255),
            make_p_image(5),
        ]
        self.assertEqual(
            mask_detect.room_mask_index(images, vote_min_share=0.5, palette=make_palette()),
            (255, 3, 4),
        )

    def test_room_mask_index_uses_first_image_palette_when_none(self):
        images = [
            make_p_image(255),
            make_p_image(255),
            make_p_image(255),
            make_p_image(5),
        ]
        self.assertEqual(
            mask_detect.room_mask_index(images, vote_min_share=0.5),
            (255, 3, 4),
        )

    def test_room_mask_index_rejects_unsuitable_palette_colour(self):
        images = [
            make_p_image(255),
            make_p_image(255),
            make_p_image(255),
            make_p_image(5),
        ]
        palette = make_palette(mask_colour=(0, 0, 0))
        self.assertEqual(
            mask_detect.room_mask_index(images, vote_min_share=0.5, palette=palette),
            (None, 3, 4),
        )

    def test_room_mask_index_without_votes_returns_zero(self):
        images = [make_mixed_border_p_image(), make_mixed_border_p_image()]
        self.assertEqual(
            mask_detect.room_mask_index(images),
            (None, 0, 2),
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
