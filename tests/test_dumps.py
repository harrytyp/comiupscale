#!/usr/bin/env python3
"""Selbsttests fuer harness/dumps.py.

Aufruf:  python3 tests/test_dumps.py
Braucht numpy.
"""
import os
import sys
import tempfile
import unittest

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "harness"))

import dumps  # noqa: E402


class DumpsTest(unittest.TestCase):
    def _write_ppm(self, data, tmp):
        path = os.path.join(tmp, "aufnahme.ppm")
        with open(path, "wb") as f:
            f.write(data)
        return path

    def test_load_ppm_reads_synthetic_2x2(self):
        pixel = bytes([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12])
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write_ppm(b"P6\n2 2\n255\n" + pixel, tmp)
            img = dumps.load_ppm(path)
        self.assertEqual(img.shape, (2, 2, 3))
        self.assertEqual(img.dtype, np.uint8)
        self.assertEqual(img.tolist()[0][0], [1, 2, 3])
        self.assertEqual(img.tolist()[1][1], [10, 11, 12])

    def test_load_ppm_rejects_p3_magic(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write_ppm(b"P3\n2 2\n255\n" + bytes(12), tmp)
            with self.assertRaisesRegex(dumps.DumpError, "kein Binaer-PPM"):
                dumps.load_ppm(path)

    def test_load_ppm_rejects_short_header(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write_ppm(b"P6\n2 2\n", tmp)
            with self.assertRaisesRegex(dumps.DumpError, "Kopf unvollstaendig"):
                dumps.load_ppm(path)

    def test_load_ppm_rejects_unreadable_dims(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write_ppm(b"P6\nx y\n255\n" + bytes(12), tmp)
            with self.assertRaisesRegex(dumps.DumpError, "Kopf unlesbar"):
                dumps.load_ppm(path)

    def test_load_ppm_rejects_missing_pixel_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write_ppm(b"P6\n2 2\n255\n" + bytes(3), tmp)
            with self.assertRaisesRegex(
                dumps.DumpError, r"unvollstaendig \(3 von 12 Bytes\)"
            ):
                dumps.load_ppm(path)

    def test_compare_identical_images(self):
        img = np.arange(2 * 2 * 3, dtype=np.uint8).reshape(2, 2, 3)
        self.assertEqual(dumps.compare(img, img.copy()), (0.0, 0.0))

    def test_compare_single_pixel_diff_41(self):
        a = np.zeros((2, 1, 3), dtype=np.uint8)
        b = np.zeros((2, 1, 3), dtype=np.uint8)
        b[0, 0, 0] = 41
        mean, percent = dumps.compare(a, b)
        self.assertAlmostEqual(mean, 20.5)
        self.assertGreater(percent, 0.0)
        self.assertAlmostEqual(percent, 50.0)

    def test_compare_diff_40_is_not_strong(self):
        a = np.zeros((1, 1, 3), dtype=np.uint8)
        b = np.zeros((1, 1, 3), dtype=np.uint8)
        b[0, 0, 0] = 40
        mean, percent = dumps.compare(a, b)
        self.assertAlmostEqual(mean, 40.0)
        self.assertEqual(percent, 0.0)

    def test_compare_shape_mismatch_raises(self):
        a = np.zeros((2, 2, 3), dtype=np.uint8)
        b = np.zeros((1, 1, 3), dtype=np.uint8)
        with self.assertRaisesRegex(dumps.DumpError, "Bildgroessen passen nicht"):
            dumps.compare(a, b)

    def test_scale_to_factor_four_yields_1x1(self):
        img = np.arange(4 * 4 * 3, dtype=np.uint8).reshape(4, 4, 3)
        out = dumps.scale_to(img, 1, 1)
        self.assertEqual(out.shape, (1, 1, 3))
        self.assertEqual(out.tolist(), [[[0, 1, 2]]])

    def test_scale_to_factor_four_8x8_to_2x2(self):
        img = np.arange(8 * 8 * 3, dtype=np.uint8).reshape(8, 8, 3)
        out = dumps.scale_to(img, 2, 2)
        self.assertEqual(out.shape, (2, 2, 3))
        self.assertEqual(out.tolist()[0][0], img[0, 0].tolist())
        self.assertEqual(out.tolist()[1][1], img[4, 4].tolist())

    def test_scale_to_same_size_returns_same_object(self):
        img = np.arange(2 * 2 * 3, dtype=np.uint8).reshape(2, 2, 3)
        self.assertIs(dumps.scale_to(img, 2, 2), img)

    def test_scale_to_non_integer_factor_unchanged(self):
        img = np.arange(4 * 4 * 3, dtype=np.uint8).reshape(4, 4, 3)
        self.assertIs(dumps.scale_to(img, 3, 3), img)


if __name__ == "__main__":
    unittest.main()
