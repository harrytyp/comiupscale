#!/usr/bin/env python3
import os
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

SCRIPTS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"
)
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

from fix_magenta import inpaint_from_neighbours, magenta_mask, process

TEMP_ROOT = "/opt/data/cache/scratch"


def write_rgba(path, pixels):
    height = len(pixels)
    width = len(pixels[0])
    image = Image.new("RGBA", (width, height))
    for y, row in enumerate(pixels):
        for x, pixel in enumerate(row):
            image.putpixel((x, y), pixel)
    image.save(path)


class TestMagentaMask(unittest.TestCase):
    def test_pure_magenta_is_detected(self):
        rgb = np.array([[[255, 0, 255]]], dtype=np.uint8)
        self.assertTrue(bool(magenta_mask(rgb)[0, 0]))

    def test_boundary_240_20_240_is_not_magenta(self):
        rgb = np.array([[[240, 20, 240]]], dtype=np.uint8)
        self.assertFalse(bool(magenta_mask(rgb)[0, 0]))

    def test_green_equal_20_is_not_magenta(self):
        rgb = np.array([[[255, 20, 255]]], dtype=np.uint8)
        self.assertFalse(bool(magenta_mask(rgb)[0, 0]))

    def test_near_magenta_250_5_250_is_detected(self):
        rgb = np.array([[[250, 5, 250]]], dtype=np.uint8)
        self.assertTrue(bool(magenta_mask(rgb)[0, 0]))

    def test_low_blue_200_is_not_magenta(self):
        rgb = np.array([[[255, 0, 200]]], dtype=np.uint8)
        self.assertFalse(bool(magenta_mask(rgb)[0, 0]))

    def test_mask_returns_bool_array_with_input_shape(self):
        rgb = np.zeros((3, 4, 3), dtype=np.uint8)
        rgb[1, 2] = (255, 0, 255)
        mask = magenta_mask(rgb)
        self.assertEqual(mask.shape, (3, 4))
        self.assertEqual(mask.dtype, bool)
        self.assertEqual(int(mask.sum()), 1)
        self.assertTrue(bool(mask[1, 2]))


class TestInpaintFromNeighbours(unittest.TestCase):
    def test_single_center_pixel_filled_with_border_colour(self):
        rgb = np.full((5, 5, 3), (10, 20, 30), dtype=np.uint8)
        rgb[2, 2] = (255, 0, 255)
        mask = magenta_mask(rgb)
        fixed = inpaint_from_neighbours(rgb, mask)
        self.assertEqual(tuple(int(v) for v in fixed[2, 2]), (10, 20, 30))

    def test_3x3_magenta_block_filled_over_multiple_passes(self):
        rgb = np.full((7, 7, 3), (10, 20, 30), dtype=np.uint8)
        rgb[2:5, 2:5] = (255, 0, 255)
        mask = magenta_mask(rgb)
        self.assertEqual(int(mask.sum()), 9)
        fixed = inpaint_from_neighbours(rgb, mask)
        self.assertTrue(np.all(fixed[2:5, 2:5] == np.array([10, 20, 30], dtype=np.uint8)))

    def test_all_magenta_image_stays_unfilled(self):
        rgb = np.full((3, 3, 3), (255, 0, 255), dtype=np.uint8)
        mask = magenta_mask(rgb)
        fixed = inpaint_from_neighbours(rgb, mask)
        self.assertTrue(np.array_equal(fixed, rgb))

    def test_input_array_is_not_modified(self):
        rgb = np.full((5, 5, 3), (10, 20, 30), dtype=np.uint8)
        rgb[2, 2] = (255, 0, 255)
        before = rgb.copy()
        mask = magenta_mask(rgb)
        fixed = inpaint_from_neighbours(rgb, mask)
        self.assertTrue(np.array_equal(rgb, before))
        self.assertIsNot(fixed, rgb)


class TestProcess(unittest.TestCase):
    def make_temp_png(self, pixels):
        tmp = tempfile.TemporaryDirectory(dir=TEMP_ROOT)
        self.addCleanup(tmp.cleanup)
        path = os.path.join(tmp.name, "image.png")
        write_rgba(path, pixels)
        return path

    def test_rgba_without_magenta_returns_zero_and_file_unchanged(self):
        path = self.make_temp_png(
            [[(10, 20, 30, 255), (40, 50, 60, 255)]]
        )
        with open(path, "rb") as fh:
            before = fh.read()
        result = process(path, False)
        with open(path, "rb") as fh:
            after = fh.read()
        self.assertEqual(result, ("RGBA", 0, 0))
        self.assertEqual(after, before)

    def test_two_visible_magenta_pixels_counted(self):
        pixels = [
            [(255, 0, 255, 255), (10, 20, 30, 255)],
            [(10, 20, 30, 255), (250, 5, 250, 255)],
        ]
        path = self.make_temp_png(pixels)
        result = process(path, False)
        self.assertEqual(result, ("RGBA", 2, 0))

    def test_hidden_magenta_pixels_count_as_hidden_not_visible(self):
        pixels = [
            [(255, 0, 255, 255), (10, 20, 30, 255)],
            [(10, 20, 30, 255), (255, 0, 255, 255)],
        ]
        pixels.append([(255, 0, 255, 0), (10, 20, 30, 255)])
        pixels.append([(10, 20, 30, 255), (250, 5, 250, 0)])
        path = self.make_temp_png(pixels)
        result = process(path, False)
        self.assertEqual(result, ("RGBA", 2, 2))

    def test_apply_false_leaves_visible_magenta_file_byte_equal(self):
        pixels = [
            [(10, 20, 30, 255), (10, 20, 30, 255), (10, 20, 30, 255)],
            [(10, 20, 30, 255), (255, 0, 255, 255), (10, 20, 30, 255)],
            [(10, 20, 30, 255), (10, 20, 30, 255), (10, 20, 30, 255)],
        ]
        path = self.make_temp_png(pixels)
        with open(path, "rb") as fh:
            before = fh.read()
        result = process(path, False)
        with open(path, "rb") as fh:
            after = fh.read()
        self.assertEqual(result, ("RGBA", 1, 0))
        self.assertEqual(after, before)

    def test_apply_true_removes_magenta_keeps_rgba_and_alpha(self):
        pixels = [
            [(10, 20, 30, 255), (10, 20, 30, 255), (10, 20, 30, 255)],
            [(10, 20, 30, 255), (255, 0, 255, 128), (10, 20, 30, 255)],
            [(10, 20, 30, 255), (10, 20, 30, 255), (10, 20, 30, 255)],
        ]
        path = self.make_temp_png(pixels)
        result = process(path, True)
        self.assertEqual(result, ("RGBA", 1, 0))
        with Image.open(path) as image:
            self.assertEqual(image.mode, "RGBA")
            arr = np.asarray(image)
        self.assertFalse(bool(magenta_mask(arr[..., :3]).any()))
        self.assertEqual(int(arr[1, 1, 3]), 128)


if __name__ == "__main__":
    unittest.main()
