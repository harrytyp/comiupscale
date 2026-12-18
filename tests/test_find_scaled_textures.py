#!/usr/bin/env python3
"""Selbsttest fuer scripts/find_scaled_textures.anteil (stdlib unittest, numpy, Pillow).

Aufruf: ./venv/bin/python3 tests/test_find_scaled_textures.py

Getestet wird nur anteil(); main() und echte HD-/1x-Ordner werden nicht beruehrt.
"""
import os
import sys
import tempfile
import unittest

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(ROOT, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

from find_scaled_textures import anteil  # noqa: E402

SCRATCH = "/opt/data/cache/scratch"
C = (10, 20, 30)


def make_tmpdir():
    parent = SCRATCH if os.path.isdir(SCRATCH) else None
    return tempfile.TemporaryDirectory(dir=parent)


def write_png(path, width, height, pixel):
    image = Image.new("RGBA", (width, height))
    for y in range(height):
        for x in range(width):
            image.putpixel((x, y), pixel(x, y) if callable(pixel) else pixel)
    image.save(path)


class AnteilTest(unittest.TestCase):
    def setUp(self):
        self._tmp = make_tmpdir()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = self._tmp.name

    def path(self, name):
        return os.path.join(self.tmp, name)

    def run_anteil(self, one, hd):
        one_path = self.path("one.png")
        hd_path = self.path("hd.png")
        one_path_ok, hd_path_ok = False, False
        try:
            write_png(one_path, *one)
            one_path_ok = True
            write_png(hd_path, *hd)
            hd_path_ok = True
            return anteil(hd_path, one_path)
        finally:
            if not (one_path_ok and hd_path_ok):
                raise AssertionError("Bilddatei konnte nicht geschrieben werden")

    def test_exact_fourfold_match_is_one(self):
        wert = self.run_anteil((2, 2, C), (8, 8, C))
        self.assertEqual(wert, 1.0)

    def test_deviation_of_exactly_four_still_counts(self):
        def pixel(x, y):
            return (14, 20, 30) if (x, y) == (0, 0) else C

        wert = self.run_anteil((2, 2, C), (8, 8, pixel))
        self.assertEqual(wert, 1.0)

    def test_deviation_of_five_is_not_equal(self):
        def pixel(x, y):
            return (15, 20, 30) if (x, y) == (0, 0) else C

        wert = self.run_anteil((2, 2, C), (8, 8, pixel))
        self.assertAlmostEqual(wert, 1.0 - 1.0 / 64.0, places=2)

    def test_completely_different_colour_is_zero(self):
        wert = self.run_anteil((2, 2, C), (8, 8, (200, 100, 50)))
        self.assertEqual(wert, 0.0)

    def test_onex_three_by_three_is_not_fourfold_returns_none(self):
        wert = self.run_anteil((3, 3, C), (8, 8, C))
        self.assertIsNone(wert)

    def test_hd_seven_by_eight_returns_none(self):
        wert = self.run_anteil((2, 2, C), (7, 8, C))
        self.assertIsNone(wert)

    def test_float_not_int_for_matching_size(self):
        wert = self.run_anteil((2, 2, C), (8, 8, C))
        self.assertIsInstance(wert, float)
        self.assertNotIsInstance(wert, int)

    def test_result_stays_in_unit_interval(self):
        def pixel(x, y):
            return (15, 20, 30) if (x, y) == (0, 0) else C

        for wert in (
            self.run_anteil((2, 2, C), (8, 8, C)),
            self.run_anteil((2, 2, C), (8, 8, pixel)),
            self.run_anteil((2, 2, C), (8, 8, (200, 100, 50))),
        ):
            self.assertGreaterEqual(wert, 0.0)
            self.assertLessEqual(wert, 1.0)

    def test_single_pixel_source_with_4x4_hd_works(self):
        wert = self.run_anteil((1, 1, C), (4, 4, C))
        self.assertEqual(wert, 1.0)

    def test_alpha_zero_is_ignored_for_transparent_pixel(self):
        one_pixel = lambda x, y: (10, 20, 30, 0)
        hd_pixel = lambda x, y: (10, 20, 30, 255)
        wert = self.run_anteil((2, 2, one_pixel), (8, 8, hd_pixel))
        self.assertEqual(wert, 1.0)

    def test_colour_still_counts_despite_alpha_zero(self):
        one_pixel = lambda x, y: (10, 20, 30, 0)

        def hd_pixel(x, y):
            if (x, y) == (0, 0):
                return (15, 20, 30, 0)
            return (10, 20, 30, 0)

        wert = self.run_anteil((2, 2, one_pixel), (8, 8, hd_pixel))
        self.assertAlmostEqual(wert, 1.0 - 1.0 / 64.0, places=2)

    def test_rgba_alpha_zero_next_to_opaque_pixel(self):
        def one_pixel(x, y):
            if (x, y) == (0, 0):
                return (10, 20, 30, 0)
            return (10, 20, 30, 255)

        def hd_pixel(x, y):
            if x < 4 and y < 4:
                return (15, 20, 30, 0)
            return (10, 20, 30, 255)

        wert = self.run_anteil((2, 2, one_pixel), (8, 8, hd_pixel))
        self.assertAlmostEqual(wert, 1.0 - 16.0 / 64.0, places=2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
