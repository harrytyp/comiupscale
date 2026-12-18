#!/usr/bin/env python3
"""Selbsttest fuer scripts/sd_vs_hd_diff.py (stdlib unittest, kein pytest noetig).

Aufruf:  venv/bin/python3 tests/test_sd_hd_diff.py

Braucht Pillow (Save-PNG-Pfad); die System-Python hat keines.
Legt alle Raw-Dateien in temporaeren Verzeichnissen an und raeumt sie wieder auf.
"""
import contextlib
import io
import os
import struct
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import sd_vs_hd_diff  # noqa: E402


def rgba_rows(width, height, fill=(128, 128, 128, 255)):
    return [[fill for _ in range(width)] for _ in range(height)]


def raw_bytes(pixels):
    return bytes(channel for row in pixels for pixel in row for channel in pixel)


class SdHdDiffTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = self._tmp.name

    def write_raw(self, name, data):
        path = os.path.join(self.tmp, name)
        with open(path, "wb") as f:
            f.write(data)
        return path

    def test_load_raw_rgba_too_short_returns_none(self):
        path = self.write_raw("short.raw", b"\x00" * 15)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertIsNone(sd_vs_hd_diff.load_raw_rgba(path, 2, 2))

    def test_load_raw_rgba_4x2_returns_two_rows_of_four_tuples(self):
        pixels = [
            [(1, 2, 3, 4), (5, 6, 7, 8), (9, 10, 11, 12), (13, 14, 15, 16)],
            [(17, 18, 19, 20), (21, 22, 23, 24), (25, 26, 27, 28), (29, 30, 31, 32)],
        ]
        data = raw_bytes(pixels)
        self.assertEqual(len(data), 32)
        path = self.write_raw("4x2.raw", data)
        loaded = sd_vs_hd_diff.load_raw_rgba(path, 4, 2)
        self.assertEqual(len(loaded), 2)
        self.assertEqual(len(loaded[0]), 4)
        self.assertEqual(loaded, pixels)

    def test_analyze_diff_all_gray(self):
        gray = (128, 128, 128, 255)
        diff_path = self.write_raw("diff.raw", raw_bytes(rgba_rows(8, 8, gray)))
        sd_path = self.write_raw("sd.raw", raw_bytes(rgba_rows(8, 8, gray)))
        result = sd_vs_hd_diff.analyze_diff(diff_path, sd_path, 8, 8)
        self.assertIsNotNone(result)
        self.assertEqual(result["changed"], 0)
        self.assertEqual(result["unchanged"], 64)
        self.assertEqual(result["total"], 64)
        self.assertEqual(result["pct"], 0.0)
        self.assertIsNone(result["bbox"])

    def test_analyze_diff_single_red_pixel(self):
        gray = (128, 128, 128, 255)
        pixels = rgba_rows(8, 8, gray)
        pixels[1][3] = (255, 0, 0, 255)
        diff_path = self.write_raw("diff.raw", raw_bytes(pixels))
        sd_path = self.write_raw("sd.raw", raw_bytes(rgba_rows(8, 8, gray)))
        result = sd_vs_hd_diff.analyze_diff(diff_path, sd_path, 8, 8)
        self.assertIsNotNone(result)
        self.assertEqual(result["changed"], 1)
        self.assertEqual(result["unchanged"], 63)
        self.assertEqual(result["pct"], 1.5625)
        self.assertEqual(result["bbox"], (3, 1, 3, 1))
        self.assertEqual(result["grid"][0][1], 1)
        self.assertEqual(sum(sum(row) for row in result["grid"]), 1)
        self.assertEqual(sum(sum(row) for row in result["grid_total"]), 64)

    def test_analyze_diff_red_threshold_boundary(self):
        gray = (128, 128, 128, 255)
        pixels = rgba_rows(8, 8, gray)
        pixels[0][0] = (200, 50, 50, 255)
        pixels[0][1] = (201, 49, 49, 255)
        diff_path = self.write_raw("diff.raw", raw_bytes(pixels))
        sd_path = self.write_raw("sd.raw", raw_bytes(rgba_rows(8, 8, gray)))
        result = sd_vs_hd_diff.analyze_diff(diff_path, sd_path, 8, 8)
        self.assertIsNotNone(result)
        self.assertEqual(result["changed"], 1)
        self.assertEqual(result["bbox"], (1, 0, 1, 0))

    def test_analyze_diff_short_file_returns_none(self):
        gray = (128, 128, 128, 255)
        good = raw_bytes(rgba_rows(8, 8, gray))
        short = good[:-1]
        with contextlib.redirect_stdout(io.StringIO()):
            result_diff_short = sd_vs_hd_diff.analyze_diff(
                self.write_raw("short_diff.raw", short),
                self.write_raw("sd.raw", good),
                8,
                8,
            )
            result_sd_short = sd_vs_hd_diff.analyze_diff(
                self.write_raw("diff.raw", good),
                self.write_raw("short_sd.raw", short),
                8,
                8,
            )
        self.assertIsNone(result_diff_short)
        self.assertIsNone(result_sd_short)

    def test_print_report_none_shows_keine_daten(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            sd_vs_hd_diff.print_report(30, None, 8, 8)
        self.assertIn("KEINE DATEN", out.getvalue())

    def test_print_report_with_result_shows_bbox_and_grid(self):
        gray = (128, 128, 128, 255)
        pixels = rgba_rows(8, 8, gray)
        pixels[1][3] = (255, 0, 0, 255)
        diff_path = self.write_raw("diff.raw", raw_bytes(pixels))
        sd_path = self.write_raw("sd.raw", raw_bytes(rgba_rows(8, 8, gray)))
        result = sd_vs_hd_diff.analyze_diff(diff_path, sd_path, 8, 8)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            sd_vs_hd_diff.print_report(7, result, 8, 8)
        text = out.getvalue()
        self.assertIn("SD vs HD DIFF: Frame 7", text)
        self.assertIn("(3,1)", text)
        self.assertIn("1.6%", text)

    def test_save_png_writes_2x2_png(self):
        pixels = [
            [(255, 0, 0, 255), (0, 255, 0, 255)],
            [(0, 0, 255, 255), (255, 255, 255, 255)],
        ]
        path = os.path.join(self.tmp, "out.png")
        with contextlib.redirect_stdout(io.StringIO()):
            ok = sd_vs_hd_diff.save_png(pixels, path, 2, 2)
        self.assertTrue(ok)
        self.assertTrue(os.path.exists(path))
        with open(path, "rb") as f:
            data = f.read()
        self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"))
        width, height = struct.unpack(">II", data[16:24])
        self.assertEqual((width, height), (2, 2))


if __name__ == "__main__":
    unittest.main()
