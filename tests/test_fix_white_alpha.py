#!/usr/bin/env python3
import contextlib
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np
from PIL import Image

SCRIPTS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"
)
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

from fix_white_alpha import main, repariere, zaehle

TEMP_ROOT = "/opt/data/cache/scratch"


def write_rgba(path, pixels):
    height = len(pixels)
    width = len(pixels[0])
    image = Image.new("RGBA", (width, height))
    for y, row in enumerate(pixels):
        for x, pixel in enumerate(row):
            image.putpixel((x, y), pixel)
    image.save(path)


class TestZaehle(unittest.TestCase):
    def make_temp_png(self, pixels):
        tmp = tempfile.TemporaryDirectory(dir=TEMP_ROOT)
        self.addCleanup(tmp.cleanup)
        path = os.path.join(tmp.name, "image.png")
        write_rgba(path, pixels)
        return path

    def test_white_transparent_pixel_counted(self):
        path = self.make_temp_png(
            [
                [(255, 255, 255, 0), (10, 20, 30, 255)],
                [(10, 20, 30, 255), (40, 50, 60, 255)],
            ]
        )
        self.assertEqual(zaehle(path), (1, 1))

    def test_alpha_16_is_not_transparent(self):
        path = self.make_temp_png(
            [
                [(255, 255, 255, 16), (10, 20, 30, 255)],
                [(10, 20, 30, 255), (40, 50, 60, 255)],
            ]
        )
        self.assertEqual(zaehle(path), (0, 0))

    def test_alpha_15_is_transparent(self):
        path = self.make_temp_png(
            [
                [(255, 255, 255, 15), (10, 20, 30, 255)],
                [(10, 20, 30, 255), (40, 50, 60, 255)],
            ]
        )
        self.assertEqual(zaehle(path), (1, 1))

    def test_white_threshold_250(self):
        path = self.make_temp_png(
            [
                [(250, 250, 250, 0), (249, 255, 255, 0)],
                [(255, 255, 250, 0), (10, 20, 30, 255)],
            ]
        )
        self.assertEqual(zaehle(path), (3, 2))

    def test_opaque_white_alpha_200_not_in_leer(self):
        path = self.make_temp_png(
            [
                [(255, 255, 255, 200), (10, 20, 30, 0)],
                [(10, 20, 30, 255), (40, 50, 60, 255)],
            ]
        )
        self.assertEqual(zaehle(path), (1, 0))

    def test_no_transparent_pixels_returns_zero(self):
        path = self.make_temp_png(
            [
                [(255, 255, 255, 255), (10, 20, 30, 255)],
                [(40, 50, 60, 255), (70, 80, 90, 255)],
            ]
        )
        self.assertEqual(zaehle(path), (0, 0))


class TestRepariere(unittest.TestCase):
    def make_temp_png(self, pixels):
        tmp = tempfile.TemporaryDirectory(dir=TEMP_ROOT)
        self.addCleanup(tmp.cleanup)
        path = os.path.join(tmp.name, "image.png")
        write_rgba(path, pixels)
        return path

    def read_rgba(self, path):
        with Image.open(path) as image:
            self.assertEqual(image.mode, "RGBA")
            return np.asarray(image).copy()

    def test_center_pixel_filled_from_border_keeps_alpha(self):
        path = self.make_temp_png(
            [
                [(10, 20, 30, 255), (10, 20, 30, 255), (10, 20, 30, 255)],
                [(10, 20, 30, 255), (255, 255, 255, 0), (10, 20, 30, 255)],
                [(10, 20, 30, 255), (10, 20, 30, 255), (10, 20, 30, 255)],
            ]
        )
        self.assertTrue(repariere(path))
        arr = self.read_rgba(path)
        self.assertEqual(tuple(int(v) for v in arr[1, 1]), (10, 20, 30, 0))

    def test_fully_transparent_image_returns_false_and_unchanged(self):
        path = self.make_temp_png(
            [
                [(255, 255, 255, 0), (250, 250, 250, 0)],
                [(249, 255, 255, 0), (255, 255, 250, 0)],
            ]
        )
        with open(path, "rb") as fh:
            before = fh.read()
        self.assertFalse(repariere(path))
        with open(path, "rb") as fh:
            after = fh.read()
        self.assertEqual(after, before)

    def test_no_transparent_pixels_returns_false(self):
        path = self.make_temp_png(
            [
                [(10, 20, 30, 255), (40, 50, 60, 255)],
                [(70, 80, 90, 255), (100, 110, 120, 255)],
            ]
        )
        self.assertFalse(repariere(path))

    def test_single_opaque_pixel_fills_all_transparent(self):
        path = self.make_temp_png(
            [
                [(7, 8, 9, 255), (255, 255, 255, 0)],
                [(1, 2, 3, 0), (4, 5, 6, 0)],
            ]
        )
        self.assertTrue(repariere(path))
        arr = self.read_rgba(path)
        self.assertEqual(tuple(int(v) for v in arr[0, 0]), (7, 8, 9, 255))
        for y, x in ((0, 1), (1, 0), (1, 1)):
            self.assertEqual(tuple(int(v) for v in arr[y, x]), (7, 8, 9, 0))


class TestMain(unittest.TestCase):
    def make_temp_dir(self):
        tmp = tempfile.TemporaryDirectory(dir=TEMP_ROOT)
        self.addCleanup(tmp.cleanup)
        return tmp.name

    def write_case_png(self, folder, name="case.png"):
        path = os.path.join(folder, name)
        write_rgba(
            path,
            [
                [(255, 255, 255, 0), (10, 20, 30, 255)],
                [(10, 20, 30, 255), (40, 50, 60, 255)],
            ],
        )
        return path

    def run_main(self, argv):
        out = io.StringIO()
        with mock.patch.object(sys, "argv", ["fix_white_alpha.py"] + argv):
            with contextlib.redirect_stdout(out):
                code = main()
        return code, out.getvalue()

    def test_schwelle_200_skips_case_returns_zero(self):
        folder = self.make_temp_dir()
        self.write_case_png(folder)
        code, out = self.run_main([folder, "--schwelle", "200"])
        self.assertEqual(code, 0)
        self.assertIn("Dateien 1, mit weissem Rand 0, repariert 0", out)

    def test_default_schwelle_counts_case(self):
        folder = self.make_temp_dir()
        self.write_case_png(folder)
        code, out = self.run_main([folder])
        self.assertEqual(code, 0)
        self.assertIn("Befund", out)
        self.assertIn("100.0 % weiss (1 von 1)", out)
        self.assertIn("Dateien 1, mit weissem Rand 1, repariert 0", out)

    def test_reparieren_recolors_transparent_pixel(self):
        folder = self.make_temp_dir()
        path = self.write_case_png(folder)
        code, out = self.run_main([folder, "--reparieren"])
        self.assertEqual(code, 0)
        self.assertIn("gefuellt", out)
        self.assertIn("Dateien 1, mit weissem Rand 1, repariert 1", out)
        with Image.open(path) as image:
            arr = np.asarray(image).copy()
        self.assertEqual(tuple(int(v) for v in arr[0, 0]), (10, 20, 30, 0))

    def test_folder_without_png_counts_zero(self):
        folder = self.make_temp_dir()
        with open(os.path.join(folder, "note.txt"), "w", encoding="utf-8") as fh:
            fh.write("kein bild\n")
        code, out = self.run_main([folder])
        self.assertEqual(code, 0)
        self.assertIn("Dateien 0, mit weissem Rand 0, repariert 0", out)

    def test_two_folders_read_sequentially(self):
        root = self.make_temp_dir()
        first = os.path.join(root, "eins")
        second = os.path.join(root, "zwei")
        os.makedirs(first)
        os.makedirs(second)
        self.write_case_png(first, "a.png")
        self.write_case_png(second, "b.png")
        code, out = self.run_main([first, second])
        self.assertEqual(code, 0)
        self.assertIn("Dateien 2, mit weissem Rand 2, repariert 0", out)


if __name__ == "__main__":
    unittest.main()
