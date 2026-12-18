#!/usr/bin/env python3
"""Selbsttests fuer scripts/apply_chaikin_alpha.py.

Aufruf:  python3 tests/test_apply_chaikin_alpha.py
Braucht numpy, cv2, PIL und tqdm (wird beim Modulimport mitgeladen).
"""
import os
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

SCRIPTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

from apply_chaikin_alpha import chaikin_smooth, extract_mask  # noqa: E402

SCRATCH_DIR = "/opt/data/cache/scratch"
QUADRAT = np.array([(0, 0), (4, 0), (4, 4), (0, 4)], dtype=np.int64)


class ChaikinSmoothTest(unittest.TestCase):
    def test_zero_iterations_gives_input_shape_and_values(self):
        out = chaikin_smooth(QUADRAT, iterations=0)
        self.assertEqual(out.shape, (4, 2))
        self.assertTrue(np.array_equal(out, QUADRAT.astype(np.float64)))

    def test_one_iteration_gives_eight_points(self):
        out = chaikin_smooth(QUADRAT, iterations=1)
        self.assertEqual(out.shape, (8, 2))

    def test_two_iterations_give_sixteen_points(self):
        out = chaikin_smooth(QUADRAT, iterations=2)
        self.assertEqual(out.shape, (16, 2))

    def test_first_edge_midpoints(self):
        out = chaikin_smooth(QUADRAT, iterations=1)
        self.assertTrue(np.allclose(out[0], (3.0, 0.0)))
        self.assertTrue(np.allclose(out[1], (1.0, 0.0)))

    def test_square_stays_inside_bounds(self):
        out = chaikin_smooth(QUADRAT, iterations=2)
        self.assertGreaterEqual(float(out.min()), 0.0)
        self.assertLessEqual(float(out.max()), 4.0)

    def test_return_dtype_is_float(self):
        out = chaikin_smooth(QUADRAT, iterations=1)
        self.assertTrue(np.issubdtype(out.dtype, np.floating))
        self.assertEqual(out.dtype, np.float64)

    def test_triangle_gives_six_points(self):
        triangle = np.array([(0, 0), (4, 0), (2, 4)], dtype=np.int64)
        out = chaikin_smooth(triangle, iterations=1)
        self.assertEqual(out.shape, (6, 2))


class ExtractMaskTest(unittest.TestCase):
    def setUp(self):
        os.makedirs(SCRATCH_DIR, exist_ok=True)
        self._tmp = tempfile.TemporaryDirectory(dir=SCRATCH_DIR)

    def tearDown(self):
        self._tmp.cleanup()

    def _mask_from_png(self, arr, mode, name):
        path = os.path.join(self._tmp.name, name)
        Image.fromarray(arr, mode).save(path)
        with Image.open(path) as img:
            return extract_mask(img)

    def test_rgba_transparent_pixel_is_zero(self):
        arr = np.zeros((8, 8, 4), dtype=np.uint8)
        arr[0, 0] = (10, 20, 30, 0)
        mask = self._mask_from_png(arr, "RGBA", "rgba_zero.png")
        self.assertEqual(int(mask[0, 0]), 0)

    def test_rgba_opaque_pixel_is_255(self):
        arr = np.zeros((8, 8, 4), dtype=np.uint8)
        arr[0, 0] = (10, 20, 30, 255)
        mask = self._mask_from_png(arr, "RGBA", "rgba_full.png")
        self.assertEqual(int(mask[0, 0]), 255)

    def test_rgba_alpha_128_is_255(self):
        arr = np.zeros((8, 8, 4), dtype=np.uint8)
        arr[0, 0] = (10, 20, 30, 128)
        mask = self._mask_from_png(arr, "RGBA", "rgba_128.png")
        self.assertEqual(int(mask[0, 0]), 255)

    def test_rgba_alpha_127_is_zero(self):
        arr = np.zeros((8, 8, 4), dtype=np.uint8)
        arr[0, 0] = (10, 20, 30, 127)
        mask = self._mask_from_png(arr, "RGBA", "rgba_127.png")
        self.assertEqual(int(mask[0, 0]), 0)

    def test_gray_zero_and_255(self):
        arr = np.zeros((8, 8), dtype=np.uint8)
        arr[0, 0] = 0
        arr[0, 1] = 255
        mask = self._mask_from_png(arr, "L", "gray_0_255.png")
        self.assertEqual(int(mask[0, 0]), 0)
        self.assertEqual(int(mask[0, 1]), 255)

    def test_gray_127_is_zero(self):
        arr = np.full((8, 8), 127, dtype=np.uint8)
        mask = self._mask_from_png(arr, "L", "gray_127.png")
        self.assertEqual(int(mask[0, 0]), 0)

    def test_rgb_white_border_black_field(self):
        arr = np.full((8, 8, 3), 255, dtype=np.uint8)
        arr[0, 0] = (255, 255, 250)
        arr[2:6, 2:6] = 0
        mask = self._mask_from_png(arr, "RGB", "rgb_border_field.png")
        self.assertEqual(int(mask[0, 0]), 0)
        self.assertEqual(int(mask[0, 7]), 0)
        self.assertEqual(int(mask[7, 0]), 0)
        self.assertEqual(int(mask[7, 7]), 0)
        self.assertEqual(int(mask[3, 3]), 255)

    def test_rgb_uniform_is_all_255(self):
        arr = np.full((8, 8, 3), (12, 34, 56), dtype=np.uint8)
        mask = self._mask_from_png(arr, "RGB", "rgb_uniform.png")
        self.assertTrue(np.all(mask == 255))

    def test_shape_dtype_and_only_binary_values(self):
        arr = np.zeros((5, 7, 4), dtype=np.uint8)
        arr[1:4, 2:6, 3] = 255
        mask = self._mask_from_png(arr, "RGBA", "shape_dtype.png")
        self.assertEqual(mask.shape, (5, 7))
        self.assertEqual(mask.dtype, np.uint8)
        self.assertTrue(set(np.unique(mask).tolist()).issubset({0, 255}))


if __name__ == "__main__":
    unittest.main(verbosity=2)
