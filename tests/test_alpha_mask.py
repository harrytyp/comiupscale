#!/usr/bin/env python3
"""Selbsttests fuer die Maskenhilfen in setup_wizard/alpha_bleed.py.

Aufruf:  python3 tests/test_alpha_mask.py
Braucht numpy und cv2.
"""
import os
import sys
import unittest

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from setup_wizard import alpha_bleed  # noqa: E402

KEY = (107, 199, 27)
GREEN = (0, 200, 0)
GREY = (128, 128, 128)
ART = (180, 120, 60)
SRC = (20, 30, 40)


class KeyColourTest(unittest.TestCase):
    def test_green_border_returns_int_triple(self):
        rgb = np.empty((4, 4, 3), dtype=np.uint8)
        rgb[:] = KEY
        key = alpha_bleed.key_colour(rgb)
        self.assertIsNotNone(key)
        self.assertEqual(key.tolist(), list(KEY))
        self.assertTrue(all(isinstance(v, int) for v in key.tolist()))

    def test_grey_border_returns_none(self):
        rgb = np.empty((4, 4, 3), dtype=np.uint8)
        rgb[:] = GREY
        self.assertIsNone(alpha_bleed.key_colour(rgb))

    def test_alpha_uses_only_transparent_border(self):
        rgb = np.empty((4, 4, 3), dtype=np.uint8)
        rgb[:] = KEY
        rgb[0, :] = GREEN
        alpha = np.full((4, 4), 255, dtype=np.uint8)
        alpha[0, :] = 0
        self.assertEqual(alpha_bleed.key_colour(rgb).tolist(), list(KEY))
        self.assertEqual(alpha_bleed.key_colour(rgb, alpha).tolist(), list(GREEN))


class CleanKeyMaskTest(unittest.TestCase):
    def test_replaces_green_key_with_border_colour(self):
        rgb = np.empty((4, 4, 3), dtype=np.uint8)
        rgb[:] = KEY
        rgb[0, 0] = ART
        alpha = np.full((4, 4), 255, dtype=np.uint8)
        out = alpha_bleed.clean_key_mask(rgb, alpha, 20)
        self.assertEqual(out.shape, rgb.shape)
        self.assertTrue((out == np.array(ART, dtype=np.uint8)).all())
        self.assertEqual(tuple(int(v) for v in rgb[0, 1]), KEY)

    def test_without_key_colour_is_unchanged(self):
        rgb = np.empty((4, 4, 3), dtype=np.uint8)
        rgb[:] = GREY
        alpha = np.full((4, 4), 255, dtype=np.uint8)
        out = alpha_bleed.clean_key_mask(rgb, alpha, 20)
        self.assertTrue(np.array_equal(out, rgb))


class FloodFillBorderTest(unittest.TestCase):
    def test_hole_takes_nearest_visible_neighbour(self):
        rgb = np.empty((4, 4, 3), dtype=np.uint8)
        rgb[:] = ART
        rgb[0, 1] = SRC
        rgb[1, 0] = SRC
        holes = np.zeros((4, 4), dtype=bool)
        holes[0, 0] = True
        out = alpha_bleed.flood_fill_border(rgb, holes)
        self.assertEqual(out[0, 0].tolist(), list(SRC))
        self.assertTrue(np.array_equal(out[1:, :], rgb[1:, :]))
        self.assertTrue(np.array_equal(out[0, 1:], rgb[0, 1:]))
        self.assertEqual(tuple(int(v) for v in rgb[0, 0]), ART)

    def test_all_holes_false_unchanged(self):
        rgb = np.empty((4, 4, 3), dtype=np.uint8)
        rgb[:] = ART
        holes = np.zeros((4, 4), dtype=bool)
        out = alpha_bleed.flood_fill_border(rgb, holes)
        self.assertTrue(np.array_equal(out, rgb))

    def test_all_holes_true_unchanged(self):
        rgb = np.empty((4, 4, 3), dtype=np.uint8)
        rgb[:] = ART
        holes = np.ones((4, 4), dtype=bool)
        out = alpha_bleed.flood_fill_border(rgb, holes)
        self.assertTrue(np.array_equal(out, rgb))


class AlphaUpTest(unittest.TestCase):
    def test_255_stays_255(self):
        alpha = np.full((4, 4), 255, dtype=np.uint8)
        out = alpha_bleed.alpha_up(alpha, 8, 8)
        self.assertEqual(out.shape, (8, 8))
        self.assertEqual(out.dtype, np.uint8)
        self.assertTrue((out == 255).all())

    def test_zero_stays_zero(self):
        alpha = np.zeros((4, 4), dtype=np.uint8)
        out = alpha_bleed.alpha_up(alpha, 8, 8)
        self.assertEqual(out.shape, (8, 8))
        self.assertTrue((out == 0).all())

    def test_cut_at_128(self):
        low = np.full((4, 4), 127, dtype=np.uint8)
        high = np.full((4, 4), 128, dtype=np.uint8)
        out_low = alpha_bleed.alpha_up(low, 8, 8)
        out_high = alpha_bleed.alpha_up(high, 8, 8)
        self.assertTrue((out_low == 0).all())
        self.assertTrue((out_high == 255).all())

    def test_nearest_mode(self):
        alpha = np.zeros((4, 4), dtype=np.uint8)
        alpha[:, :2] = 255
        out = alpha_bleed.alpha_up(alpha, 8, 8, mode="nearest")
        expected = np.zeros((8, 8), dtype=np.uint8)
        expected[:, :4] = 255
        self.assertTrue(np.array_equal(out, expected))


if __name__ == "__main__":
    unittest.main()
