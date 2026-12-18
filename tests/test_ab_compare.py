#!/usr/bin/env python3
import os
import sys
import tempfile
import unittest

HARNESS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "harness")
if HARNESS_DIR not in sys.path:
    sys.path.insert(0, HARNESS_DIR)

import numpy as np
from PIL import Image

import ab_compare


def make_pattern(height, width):
    ys, xs = np.mgrid[0:height, 0:width]
    r = (xs * 8) % 256
    g = (ys * 8) % 256
    b = ((xs + ys) * 4) % 256
    return np.stack([r, g, b], axis=2).astype(np.uint8)


def save_ppm(path, image):
    Image.fromarray(image).save(path, format="PPM")


class GrayTests(unittest.TestCase):
    def test_gray_weights_on_unit_primaries(self):
        cases = [
            ([[[1, 0, 0]]], 0.299),
            ([[[0, 1, 0]]], 0.587),
            ([[[0, 0, 1]]], 0.114),
        ]
        for pixels, expected in cases:
            with self.subTest(pixels=pixels):
                result = ab_compare.gray(np.array(pixels, dtype=np.uint8))
                self.assertAlmostEqual(float(result[0, 0]), expected, places=6)

    def test_gray_full_uint8_primaries_are_not_normalised(self):
        cases = [
            ([[[255, 0, 0]]], 255 * 0.299),
            ([[[0, 255, 0]]], 255 * 0.587),
            ([[[0, 0, 255]]], 255 * 0.114),
        ]
        for pixels, expected in cases:
            with self.subTest(pixels=pixels):
                result = ab_compare.gray(np.array(pixels, dtype=np.uint8))
                self.assertAlmostEqual(float(result[0, 0]), expected, places=6)

    def test_gray_preserves_shape_and_returns_float(self):
        image = np.zeros((2, 3, 3), dtype=np.uint8)
        result = ab_compare.gray(image)
        self.assertEqual(result.shape, (2, 3))
        self.assertTrue(np.issubdtype(result.dtype, np.floating))


class ShiftedTests(unittest.TestCase):
    def test_shifted_2x2_by_one_column_wraps(self):
        image = np.array([[1, 2], [3, 4]], dtype=np.uint8)
        result = ab_compare.shifted(image, 1, 0)
        expected = np.array([[2, 1], [4, 3]], dtype=np.uint8)
        np.testing.assert_array_equal(result, expected)

    def test_shifted_negative_shift_moves_columns_other_way(self):
        image = np.array([[1, 2], [3, 4]], dtype=np.uint8)
        result = ab_compare.shifted(image, -1, 0)
        expected = np.array([[2, 1], [4, 3]], dtype=np.uint8)
        np.testing.assert_array_equal(result, expected)

    def test_shifted_moves_rows_with_wrap(self):
        image = np.array([[1, 2], [3, 4]], dtype=np.uint8)
        result = ab_compare.shifted(image, 0, 1)
        expected = np.array([[3, 4], [1, 2]], dtype=np.uint8)
        np.testing.assert_array_equal(result, expected)


class SobelTests(unittest.TestCase):
    def test_sobel_horizontal_ramp_zero_in_y_and_increasing_in_x(self):
        row = np.arange(6, dtype=np.float32) ** 2
        gradient = np.tile(row, (4, 1))
        result = ab_compare.sobel(gradient)
        self.assertEqual(result.shape, gradient.shape)
        np.testing.assert_allclose(result[:, 0], 0.0)
        np.testing.assert_allclose(result[:, -1], 0.0)
        for r in range(1, result.shape[0]):
            np.testing.assert_allclose(result[r, 1:-1], result[0, 1:-1])
        interior = result[1, 1:-1]
        self.assertTrue(np.all(np.diff(interior) > 0))
        np.testing.assert_allclose(interior, [4.0, 8.0, 12.0, 16.0])

    def test_sobel_vertical_ramp_has_zero_border_rows(self):
        column = np.arange(6, dtype=np.float32)
        gradient = np.tile(column[:, None], (1, 4))
        result = ab_compare.sobel(gradient)
        np.testing.assert_allclose(result[0, :], 0.0)
        np.testing.assert_allclose(result[-1, :], 0.0)
        np.testing.assert_allclose(result[1:-1, 1:-1], 2.0)

    def test_sobel_flat_image_is_zero(self):
        result = ab_compare.sobel(np.full((5, 5), 7.0))
        np.testing.assert_array_equal(result, np.zeros((5, 5)))


class DilateTests(unittest.TestCase):
    def test_dilate_single_cell_r1_sets_four_neighbours(self):
        mask = np.zeros((7, 7), dtype=bool)
        mask[3, 3] = True
        result = ab_compare.dilate(mask, 1)
        expected = np.zeros_like(mask)
        expected[3, 3] = True
        expected[2, 3] = True
        expected[4, 3] = True
        expected[3, 2] = True
        expected[3, 4] = True
        np.testing.assert_array_equal(result, expected)
        self.assertEqual(int(mask.sum()), 1)

    def test_dilate_single_cell_r2_includes_diagonals(self):
        mask = np.zeros((7, 7), dtype=bool)
        mask[3, 3] = True
        result = ab_compare.dilate(mask, 2)
        self.assertEqual(int(result.sum()), 13)
        self.assertTrue(result[2, 2])
        self.assertTrue(result[2, 4])
        self.assertTrue(result[4, 2])
        self.assertTrue(result[4, 4])
        self.assertFalse(result[1, 1])
        self.assertEqual(int(mask.sum()), 1)

    def test_dilate_leaves_input_unchanged(self):
        mask = np.zeros((5, 5), dtype=bool)
        mask[2, 2] = True
        snapshot = mask.copy()
        ab_compare.dilate(mask, 3)
        np.testing.assert_array_equal(mask, snapshot)


class BestShiftTests(unittest.TestCase):
    def test_best_shift_identical_images_returns_zero_shift(self):
        image = make_pattern(32, 32)
        dx, dy, quality = ab_compare.best_shift(image, image)
        self.assertEqual(dx, 0)
        self.assertEqual(dy, 0)
        self.assertGreater(quality, 1.05)

    def test_best_shift_recovers_roll_shift(self):
        pattern = make_pattern(32, 32)
        moved = np.roll(pattern, (2, 3), axis=(0, 1))
        dx, dy, quality = ab_compare.best_shift(moved, pattern)
        self.assertEqual(dx, 3)
        self.assertEqual(dy, 2)
        self.assertGreater(quality, 1.05)

    def test_best_shift_independent_random_flat_images_low_quality_zero_shift(self):
        rng = np.random.default_rng(20261218)
        first_color = rng.integers(0, 256, size=3, dtype=np.uint8)
        second_color = rng.integers(0, 256, size=3, dtype=np.uint8)
        first = np.broadcast_to(first_color, (8, 8, 3)).copy()
        second = np.broadcast_to(second_color, (8, 8, 3)).copy()
        dx, dy, quality = ab_compare.best_shift(first, second)
        self.assertEqual((dx, dy), (0, 0))
        self.assertLess(quality, 1.05)

    def test_best_shift_unrelated_noise_never_returns_shift_below_threshold(self):
        rng = np.random.default_rng(7)
        first = rng.integers(0, 256, size=(32, 32, 3), dtype=np.uint8)
        second = rng.integers(0, 256, size=(32, 32, 3), dtype=np.uint8)
        dx, dy, quality = ab_compare.best_shift(first, second)
        if quality < 1.05:
            self.assertEqual((dx, dy), (0, 0))
        else:
            self.assertIsInstance(dx, int)
            self.assertIsInstance(dy, int)


class CompareTests(unittest.TestCase):
    def test_compare_row_fields_and_output_files(self):
        ref = make_pattern(32, 32)
        hd = make_pattern(64, 64)
        with tempfile.TemporaryDirectory() as tmp:
            ref_path = os.path.join(tmp, "ref.ppm")
            hd_path = os.path.join(tmp, "hd.ppm")
            outdir = os.path.join(tmp, "out")
            save_ppm(ref_path, ref)
            save_ppm(hd_path, hd)
            row, nohd_pct, edge_mismatch = ab_compare.compare(
                ref_path, hd_path, outdir, "fall"
            )
            self.assertEqual(row["name"], "fall")
            self.assertEqual(row["ref"], "32x32")
            self.assertEqual(row["hd"], "64x64")
            self.assertEqual(row["faktor"], 2)
            self.assertIsInstance(row["ohne_hd"], str)
            self.assertIsInstance(row["kanten"], str)
            self.assertIsInstance(row["farbe"], str)
            self.assertIsInstance(row["versatz"], str)
            self.assertIsInstance(float(row["ohne_hd"]), float)
            self.assertIsInstance(float(row["kanten"]), float)
            self.assertIsInstance(float(row["farbe"]), float)
            self.assertAlmostEqual(float(row["ohne_hd"]), nohd_pct, places=1)
            self.assertAlmostEqual(float(row["kanten"]), edge_mismatch, places=1)
            ab_path = os.path.join(outdir, "fall_ab.png")
            diff_path = os.path.join(outdir, "fall_diff.png")
            self.assertTrue(os.path.isfile(ab_path))
            self.assertTrue(os.path.isfile(diff_path))
            with Image.open(ab_path) as ab_img:
                self.assertEqual(ab_img.size, (64 + 4 + 64, 64))
            with Image.open(diff_path) as diff_img:
                self.assertEqual(diff_img.size, (64, 64))

    def test_compare_identical_upscaled_ref_gives_full_ohne_hd(self):
        ref = make_pattern(32, 32)
        hd = np.repeat(np.repeat(ref, 2, axis=0), 2, axis=1)
        with tempfile.TemporaryDirectory() as tmp:
            ref_path = os.path.join(tmp, "ref.ppm")
            hd_path = os.path.join(tmp, "hd.ppm")
            outdir = os.path.join(tmp, "out")
            save_ppm(ref_path, ref)
            save_ppm(hd_path, hd)
            row, nohd_pct, edge_mismatch = ab_compare.compare(
                ref_path, hd_path, outdir, "gleich"
            )
            self.assertEqual(row["versatz"], "(0,0)")
            self.assertEqual(row["ohne_hd"], "100.0")
            self.assertEqual(row["kanten"], "0.0")
            self.assertEqual(row["farbe"], "0.0")
            self.assertAlmostEqual(nohd_pct, 100.0)
            self.assertAlmostEqual(edge_mismatch, 0.0)
            self.assertTrue(os.path.isfile(os.path.join(outdir, "gleich_ab.png")))
            self.assertTrue(os.path.isfile(os.path.join(outdir, "gleich_diff.png")))


if __name__ == "__main__":
    unittest.main()
