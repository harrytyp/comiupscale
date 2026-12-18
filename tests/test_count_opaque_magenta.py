#!/usr/bin/env python3
import contextlib
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

from PIL import Image

SCRIPTS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"
)
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import count_opaque_magenta as com


def write_png(path, pixels):
    width = len(pixels[0])
    height = len(pixels)
    image = Image.new("RGBA", (width, height))
    for y, row in enumerate(pixels):
        for x, pixel in enumerate(row):
            image.putpixel((x, y), pixel)
    image.save(path)


def run_main(argv):
    stdout = io.StringIO()
    stderr = io.StringIO()
    with mock.patch.object(sys, "argv", ["count_opaque_magenta.py"] + argv):
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            rc = com.main()
    return rc, stdout.getvalue(), stderr.getvalue()


class TestPathsFor(unittest.TestCase):
    def test_directory_returns_sorted_png_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = os.path.join(tmp, "a.png")
            b = os.path.join(tmp, "b.png")
            c = os.path.join(tmp, "c.txt")
            for path in (b, c, a):
                with open(path, "wb") as f:
                    f.write(b"x")
            self.assertEqual(com.paths_for(tmp), [a, b])

    def test_single_file_returns_exactly_that_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "single.png")
            with open(path, "wb") as f:
                f.write(b"x")
            self.assertEqual(com.paths_for(path), [path])

    def test_glob_without_matches_returns_none(self):
        with tempfile.TemporaryDirectory() as tmp:
            pattern = os.path.join(tmp, "*.png")
            self.assertIsNone(com.paths_for(pattern))

    def test_glob_returns_sorted_matches(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = os.path.join(tmp, "one.png")
            second = os.path.join(tmp, "two.png")
            for path in (second, first):
                with open(path, "wb") as f:
                    f.write(b"x")
            self.assertEqual(
                com.paths_for(os.path.join(tmp, "*.png")), [first, second]
            )


class TestCount(unittest.TestCase):
    def count_pixels(self, pixels):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "image.png")
            write_png(path, pixels)
            return com.count(path)

    def test_opaque_magenta_pixel_counts_as_one(self):
        result = self.count_pixels([[(227, 0, 195, 255)]])
        self.assertEqual(result, (1, 1))

    def test_alpha_128_is_not_opaque(self):
        result = self.count_pixels([[(227, 0, 195, 128)]])
        self.assertEqual(result, (0, 1))

    def test_alpha_129_is_opaque(self):
        result = self.count_pixels([[(227, 0, 195, 129)]])
        self.assertEqual(result, (1, 1))

    def test_strict_threshold_r_200_is_no_hit(self):
        result = self.count_pixels([[(200, 0, 195, 255)]])
        self.assertEqual(result, (0, 0))

    def test_strict_threshold_201_151_59_is_hit(self):
        result = self.count_pixels([[(201, 59, 151, 255)]])
        self.assertEqual(result, (1, 1))

    def test_strict_threshold_g_60_is_no_hit(self):
        result = self.count_pixels([[(201, 60, 151, 255)]])
        self.assertEqual(result, (0, 0))

    def test_two_by_two_with_one_opaque_magenta_pixel(self):
        pixels = [
            [(227, 0, 195, 255), (0, 0, 0, 255)],
            [(255, 255, 255, 255), (0, 0, 0, 255)],
        ]
        result = self.count_pixels(pixels)
        self.assertEqual(result, (1, 1))


class TestMain(unittest.TestCase):
    def test_temp_directory_output_and_return_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "one.png")
            write_png(
                path,
                [[(227, 0, 195, 255), (227, 0, 195, 128)]],
            )
            rc, out, err = run_main([tmp])
        self.assertEqual(rc, 0)
        self.assertEqual(err, "")
        self.assertIn(
            "1 Dateien, deckendes Magenta 1, Magenta inkl. Teilalpha 2", out
        )
        self.assertIn("deckend", out)
        self.assertIn("gesamt", out)
        self.assertIn("one.png", out)

    def test_missing_path_prints_fehlT_on_stderr_and_returns_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = os.path.join(tmp, "fehlt.png")
            rc, out, err = run_main([missing])
        self.assertEqual(rc, 1)
        self.assertEqual(out, "")
        self.assertIn("FEHLT:", err)
        self.assertIn(missing, err)

    def test_top_one_prints_at_most_one_detail_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            small = os.path.join(tmp, "a_small.png")
            big = os.path.join(tmp, "b_big.png")
            write_png(
                small,
                [[(227, 0, 195, 255)]],
            )
            write_png(
                big,
                [[(227, 0, 195, 255), (227, 0, 195, 255)]],
            )
            rc, out, err = run_main(["--top", "1", tmp])
        self.assertEqual(rc, 0)
        self.assertEqual(err, "")
        lines = out.strip().splitlines()
        self.assertEqual(len(lines), 2)
        details = [line for line in lines if "deckend" in line and "gesamt" in line]
        self.assertEqual(len(details), 1)
        self.assertIn("b_big.png", details[0])
        self.assertIn("2 deckend", details[0])


if __name__ == "__main__":
    unittest.main()
