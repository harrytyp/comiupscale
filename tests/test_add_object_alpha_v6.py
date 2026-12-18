#!/usr/bin/env python3
"""Selbsttests fuer scripts/add_object_alpha_v6.py.

Aufruf:  python3 tests/test_add_object_alpha_v6.py
Braucht numpy, PIL und tqdm (Modulimport des Skripts).
Getestet werden nur die reinen Array-/Dateifunktionen; main und
multiprocessing werden nicht aufgerufen.
"""
import os
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))

import add_object_alpha_v6  # noqa: E402

GREEN = (0, 200, 0)
GREY = (120, 120, 120)
BROWN = (200, 100, 50)


def rgba_fill(h, w, rgb=GREY, alpha=255):
    arr = np.empty((h, w, 4), dtype=np.uint8)
    arr[:, :, 0] = rgb[0]
    arr[:, :, 1] = rgb[1]
    arr[:, :, 2] = rgb[2]
    arr[:, :, 3] = alpha
    return arr


class HasGreenBorderTest(unittest.TestCase):
    def test_all_green_4x4_is_true(self):
        arr = rgba_fill(4, 4, GREEN)
        self.assertTrue(add_object_alpha_v6.has_green_border(arr))

    def test_all_grey_4x4_is_false(self):
        arr = rgba_fill(4, 4, GREY)
        self.assertFalse(add_object_alpha_v6.has_green_border(arr))

    def test_only_top_row_green_true_and_threshold_half_false(self):
        arr = rgba_fill(4, 4, GREY)
        arr[0, :, :3] = GREEN
        self.assertTrue(add_object_alpha_v6.has_green_border(arr))
        self.assertFalse(add_object_alpha_v6.has_green_border(arr, threshold=0.5))

    def test_g_equals_r_is_not_green(self):
        arr = rgba_fill(4, 4, (150, 150, 150))
        self.assertFalse(add_object_alpha_v6.has_green_border(arr))

    def test_g_100_is_not_green_strict(self):
        arr = rgba_fill(4, 4, (0, 100, 0))
        self.assertFalse(add_object_alpha_v6.has_green_border(arr))


class FixGreenBackgroundTest(unittest.TestCase):
    def test_green_border_cleared_center_kept(self):
        arr = rgba_fill(3, 3, GREEN)
        arr[1, 1, :3] = BROWN
        fixed, removed = add_object_alpha_v6.fix_green_background(arr)
        self.assertEqual(fixed[0, 0, 3], 0)
        self.assertEqual(fixed[1, 1, 3], 255)
        self.assertEqual(fixed[1, 1, :3].tolist(), list(BROWN))
        self.assertIsInstance(removed, int)
        self.assertEqual(removed, 8)

    def test_near_background_filled_image_becomes_transparent(self):
        arr = rgba_fill(3, 3, (200, 200, 200))
        fixed, removed = add_object_alpha_v6.fix_green_background(arr, bg_tolerance=80)
        self.assertTrue((fixed[:, :, 3] == 0).all())
        self.assertEqual(removed, 9)

    def test_brown_center_survives_tolerance_10(self):
        arr = rgba_fill(3, 3, GREEN)
        arr[1, 1, :3] = BROWN
        fixed, removed = add_object_alpha_v6.fix_green_background(arr, bg_tolerance=10)
        self.assertEqual(fixed[1, 1, 3], 255)
        self.assertEqual(removed, 8)

    def test_modifies_input_array_in_place(self):
        arr = rgba_fill(3, 3, GREEN)
        arr[1, 1, :3] = BROWN
        result, _ = add_object_alpha_v6.fix_green_background(arr)
        self.assertIs(result, arr)
        self.assertEqual(arr[0, 0, 3], 0)

    def test_return_is_pair_with_int_counter(self):
        arr = rgba_fill(3, 3, GREEN)
        arr[1, 1, :3] = BROWN
        result = add_object_alpha_v6.fix_green_background(arr)
        self.assertIsInstance(result, tuple)
        self.assertEqual(len(result), 2)
        self.assertIsInstance(result[1], int)

    def test_alpha_130_survives_when_not_to_fix(self):
        arr = rgba_fill(3, 3, GREEN)
        arr[1, 1, :3] = BROWN
        arr[1, 1, 3] = 130
        fixed, removed = add_object_alpha_v6.fix_green_background(arr)
        self.assertEqual(fixed[1, 1, 3], 130)
        self.assertEqual(removed, 8)


class ProcessFileTest(unittest.TestCase):
    def test_missing_hd_file_returns_false(self):
        with tempfile.TemporaryDirectory() as tmp:
            src_dir = os.path.join(tmp, 'src')
            hd_dir = os.path.join(tmp, 'hd')
            os.makedirs(src_dir)
            os.makedirs(hd_dir)
            result = add_object_alpha_v6.process_file('fehlt.png', src_dir, hd_dir)
            self.assertEqual(result, ('fehlt.png', False, 0))

    def test_2x2_hd_without_source_saved_as_rgba(self):
        with tempfile.TemporaryDirectory() as tmp:
            src_dir = os.path.join(tmp, 'src')
            hd_dir = os.path.join(tmp, 'hd')
            os.makedirs(src_dir)
            os.makedirs(hd_dir)
            hd_path = os.path.join(hd_dir, 'obj.png')
            Image.fromarray(rgba_fill(2, 2, GREY)[:, :, :3], 'RGB').save(hd_path)
            result = add_object_alpha_v6.process_file('obj.png', src_dir, hd_dir)
            self.assertEqual(result, ('obj.png', True, 0))
            with Image.open(hd_path) as img:
                self.assertEqual(img.mode, 'RGBA')

    def test_palette_source_builds_mask_on_hd_8x8(self):
        with tempfile.TemporaryDirectory() as tmp:
            src_dir = os.path.join(tmp, 'src')
            hd_dir = os.path.join(tmp, 'hd')
            os.makedirs(src_dir)
            os.makedirs(hd_dir)
            idx = np.full((4, 4), 5, dtype=np.uint8)
            idx[1:3, 1:3] = 7
            palette = [0] * 768
            palette[5 * 3:5 * 3 + 3] = list(GREEN)
            palette[7 * 3:7 * 3 + 3] = list(BROWN)
            orig = Image.fromarray(idx, 'P')
            orig.putpalette(palette)
            orig.save(os.path.join(src_dir, 'obj.png'))
            hd_path = os.path.join(hd_dir, 'obj.png')
            Image.fromarray(np.full((8, 8, 3), 255, dtype=np.uint8), 'RGB').save(hd_path)
            result = add_object_alpha_v6.process_file('obj.png', src_dir, hd_dir)
            self.assertEqual(result, ('obj.png', True, 0))
            with Image.open(hd_path) as img:
                saved = np.array(img.convert('RGBA'))
            self.assertEqual(saved.shape, (8, 8, 4))
            self.assertEqual(saved[0, 0, 3], 0)
            self.assertEqual(saved[0, 7, 3], 0)
            self.assertEqual(saved[7, 0, 3], 0)
            self.assertEqual(saved[7, 7, 3], 0)
            self.assertEqual(saved[4, 4, 3], 255)

    def test_corrupt_hd_png_returns_false(self):
        with tempfile.TemporaryDirectory() as tmp:
            src_dir = os.path.join(tmp, 'src')
            hd_dir = os.path.join(tmp, 'hd')
            os.makedirs(src_dir)
            os.makedirs(hd_dir)
            hd_path = os.path.join(hd_dir, 'kaputt.png')
            with open(hd_path, 'wb') as fh:
                fh.write(b'not a png')
            result = add_object_alpha_v6.process_file('kaputt.png', src_dir, hd_dir)
            self.assertEqual(result, ('kaputt.png', False, 0))

    def test_green_border_hd_without_source_reports_removed_pixels(self):
        with tempfile.TemporaryDirectory() as tmp:
            src_dir = os.path.join(tmp, 'src')
            hd_dir = os.path.join(tmp, 'hd')
            os.makedirs(src_dir)
            os.makedirs(hd_dir)
            hd_path = os.path.join(hd_dir, 'gruen.png')
            Image.fromarray(rgba_fill(4, 4, GREEN)[:, :, :3], 'RGB').save(hd_path)
            result = add_object_alpha_v6.process_file('gruen.png', src_dir, hd_dir)
            self.assertEqual(result, ('gruen.png', True, 16))
            with Image.open(hd_path) as img:
                saved = np.array(img.convert('RGBA'))
            self.assertTrue((saved[:, :, 3] == 0).all())


if __name__ == '__main__':
    unittest.main(verbosity=2)
