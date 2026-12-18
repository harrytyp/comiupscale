#!/usr/bin/env python3
import os
import sys
import tempfile
import types
import unittest
from unittest import mock

from PIL import Image

SCRIPTS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"
)
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import asset_review_sheets as ars


BG = (45, 45, 45)


def write_png(path, pixels):
    width = len(pixels[0])
    height = len(pixels)
    image = Image.new("RGBA", (width, height))
    for y, row in enumerate(pixels):
        for x, pixel in enumerate(row):
            image.putpixel((x, y), pixel)
    image.save(path)


def write_solid(path, size, color):
    Image.new("RGBA", size, color).save(path)


class TestMagentaCount(unittest.TestCase):
    def count_pixels(self, pixels):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "image.png")
            write_png(path, pixels)
            return ars.magenta_count(path)

    def count_one_target(self, pixel):
        pixels = [
            [pixel, (0, 0, 0, 255)],
            [(0, 0, 0, 255), (0, 0, 0, 255)],
        ]
        return self.count_pixels(pixels)

    def test_confirmed_magenta_pixel_counts_one(self):
        self.assertEqual(self.count_one_target((141, 0, 121, 129)), 1)

    def test_r_140_is_not_counted(self):
        self.assertEqual(self.count_one_target((140, 0, 121, 129)), 0)

    def test_b_120_is_not_counted(self):
        self.assertEqual(self.count_one_target((141, 0, 120, 129)), 0)

    def test_alpha_128_is_not_counted(self):
        self.assertEqual(self.count_one_target((141, 0, 121, 128)), 0)

    def test_g_99_is_counted(self):
        self.assertEqual(self.count_one_target((141, 99, 121, 255)), 1)

    def test_g_100_is_not_counted(self):
        self.assertEqual(self.count_one_target((141, 100, 121, 255)), 0)

    def test_opaque_full_magenta_counts_one(self):
        self.assertEqual(self.count_one_target((255, 0, 255, 255)), 1)

    def test_image_without_hits_is_zero(self):
        pixels = [
            [(0, 0, 0, 255), (255, 255, 255, 255)],
            [(45, 45, 45, 255), (255, 0, 0, 255)],
        ]
        self.assertEqual(self.count_pixels(pixels), 0)


class TestCell(unittest.TestCase):
    def test_400x200_red_scales_to_250_rgb_with_bg_borders(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "wide.png")
            write_solid(path, (400, 200), (255, 0, 0, 255))
            out = ars.cell(path)
        self.assertEqual(out.mode, "RGB")
        self.assertEqual(out.size, (250, 250))
        self.assertEqual(out.getpixel((0, 0)), BG)
        self.assertEqual(out.getpixel((249, 249)), BG)
        self.assertEqual(out.getpixel((125, 125)), (255, 0, 0))

    def test_250x250_input_fills_result_completely(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "square.png")
            write_solid(path, (250, 250), (0, 255, 0, 255))
            out = ars.cell(path)
        self.assertEqual(out.size, (250, 250))
        self.assertEqual(out.getpixel((0, 0)), (0, 255, 0))
        self.assertEqual(out.getpixel((249, 249)), (0, 255, 0))
        self.assertEqual(out.getpixel((125, 125)), (0, 255, 0))

    def test_2x2_input_stays_centered_and_corners_are_bg(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "tiny.png")
            write_solid(path, (2, 2), (255, 0, 0, 255))
            out = ars.cell(path)
        self.assertEqual(out.size, (250, 250))
        self.assertEqual(out.getpixel((0, 0)), BG)
        self.assertEqual(out.getpixel((249, 249)), BG)
        self.assertEqual(out.getpixel((124, 124)), (255, 0, 0))
        self.assertEqual(out.getpixel((125, 125)), (255, 0, 0))

    def test_transparent_pixels_appear_as_bg(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "clear.png")
            write_solid(path, (250, 250), (255, 0, 0, 0))
            out = ars.cell(path)
        self.assertEqual(out.getpixel((125, 125)), BG)
        self.assertEqual(out.getpixel((0, 0)), BG)
        self.assertEqual(out.getpixel((249, 249)), BG)


class TestSheet(unittest.TestCase):
    def setUp(self):
        self._had_args = hasattr(ars, "ARGS")
        self._old_args = getattr(ars, "ARGS", None)
        self._tmp = tempfile.TemporaryDirectory()
        self.before = os.path.join(self._tmp.name, "before")
        self.after = os.path.join(self._tmp.name, "after")
        self.out = os.path.join(self._tmp.name, "out")
        os.makedirs(self.before)
        os.makedirs(self.after)
        os.makedirs(self.out)
        ars.ARGS = types.SimpleNamespace(before=self.before, after=self.after)

    def tearDown(self):
        if self._had_args:
            ars.ARGS = self._old_args
        elif hasattr(ars, "ARGS"):
            del ars.ARGS
        self._tmp.cleanup()

    def add_pair(self, name):
        write_solid(os.path.join(self.before, name), (2, 2), (255, 0, 255, 255))
        write_solid(os.path.join(self.after, name), (2, 2), (0, 255, 0, 255))

    def test_one_row_creates_530x310_rgb_and_returns_path(self):
        self.add_pair("a.png")
        out_path = os.path.join(self.out, "one.png")
        result = ars.sheet([("a.png", 4, 0)], "Titel", out_path)
        self.assertEqual(result, out_path)
        self.assertTrue(os.path.exists(out_path))
        with Image.open(out_path) as image:
            self.assertEqual(image.mode, "RGB")
            self.assertEqual(image.size, (530, 310))

    def test_two_rows_create_530x580_rgb(self):
        self.add_pair("a.png")
        self.add_pair("b.png")
        out_path = os.path.join(self.out, "two.png")
        ars.sheet([("a.png", 4, 0), ("b.png", 4, 0)], "Titel", out_path)
        with Image.open(out_path) as image:
            self.assertEqual(image.mode, "RGB")
            self.assertEqual(image.size, (530, 580))

    def test_missing_before_file_raises(self):
        write_solid(os.path.join(self.after, "nur_after.png"), (2, 2), (0, 255, 0, 255))
        out_path = os.path.join(self.out, "fehlt.png")
        with self.assertRaises(FileNotFoundError):
            ars.sheet([("nur_after.png", 4, 0)], "Titel", out_path)


class TestMain(unittest.TestCase):
    def setUp(self):
        self._had_args = hasattr(ars, "ARGS")
        self._old_args = getattr(ars, "ARGS", None)

    def tearDown(self):
        if self._had_args:
            ars.ARGS = self._old_args
        elif hasattr(ars, "ARGS"):
            del ars.ARGS

    def test_main_uses_temp_dirs_and_writes_group_sheets(self):
        with tempfile.TemporaryDirectory() as tmp:
            before = os.path.join(tmp, "before")
            after = os.path.join(tmp, "after")
            out = os.path.join(tmp, "out")
            os.makedirs(before)
            os.makedirs(after)
            name = "0003_system_demo.png"
            write_solid(os.path.join(before, name), (30, 30), (255, 0, 255, 255))
            write_solid(os.path.join(after, name), (30, 30), (0, 255, 0, 255))
            argv = [
                "asset_review_sheets.py",
                "--before",
                before,
                "--after",
                after,
                "--out",
                out,
            ]
            with mock.patch.object(sys, "argv", argv):
                ars.main()
            self.assertTrue(os.path.exists(os.path.join(out, "1_system_ui.png")))
            self.assertTrue(os.path.exists(os.path.join(out, "5_alle_top.png")))
            with Image.open(os.path.join(out, "1_system_ui.png")) as image:
                self.assertEqual(image.size, (530, 310))


if __name__ == "__main__":
    unittest.main()
