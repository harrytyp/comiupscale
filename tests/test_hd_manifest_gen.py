#!/usr/bin/env python3
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

from PIL import Image

SCRIPTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import hd_manifest_gen


def write_png(path, width, height):
    Image.new("RGB", (width, height)).save(path)


def run_main(bg_dir, hd_dir, output):
    argv = [
        "hd_manifest_gen.py",
        "--bg-dir",
        bg_dir,
        "--hd-dir",
        hd_dir,
        "--output",
        output,
    ]
    buf = io.StringIO()
    with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(buf):
        rc = hd_manifest_gen.main()
    return rc, buf.getvalue()


class ExtractRoomIdTests(unittest.TestCase):
    def test_four_digit_prefix(self):
        self.assertEqual(hd_manifest_gen.extract_room_id("0001_logo.png"), "0001")

    def test_multi_digit_prefix_is_not_limited_to_four(self):
        self.assertEqual(hd_manifest_gen.extract_room_id("12_x.png"), "12")

    def test_non_numeric_prefix_returns_none(self):
        self.assertIsNone(hd_manifest_gen.extract_room_id("abc_1.png"))

    def test_filename_without_prefix_returns_none(self):
        self.assertIsNone(hd_manifest_gen.extract_room_id("logo.png"))


class MainManifestTests(unittest.TestCase):
    def test_missing_bg_dir_returns_one_and_prints_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = os.path.join(tmp, "gibt-es-nicht")
            output = os.path.join(tmp, "manifest.json")
            rc, out = run_main(missing, "assets/upscaled/backgrounds", output)
            self.assertEqual(rc, 1)
            self.assertIn("Error: background directory not found", out)
            self.assertFalse(os.path.exists(output))

    def test_two_rooms_generate_expected_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            bg_dir = os.path.join(tmp, "bg")
            os.makedirs(bg_dir)
            write_png(os.path.join(bg_dir, "0001_logo.png"), 10, 20)
            write_png(os.path.join(bg_dir, "0002_tal.png"), 6, 8)
            hd_dir = "assets/upscaled/backgrounds"
            output = os.path.join(tmp, "out", "hd_manifest.json")
            rc, out = run_main(bg_dir, hd_dir, output)
            self.assertEqual(rc, 0)
            self.assertIn("Generated manifest with 2 rooms", out)
            with open(output, encoding="utf-8") as f:
                manifest = json.load(f)
            self.assertEqual(manifest["version"], 1)
            self.assertEqual(manifest["scale"], 4)
            self.assertEqual(manifest["engine"], "scumm")
            self.assertEqual(manifest["metadata"]["total_rooms"], 2)
            self.assertEqual(
                manifest["backgrounds"]["0001"],
                {"file": f"{hd_dir}/bg_0001.png", "w": 40, "h": 80},
            )
            self.assertEqual(
                manifest["backgrounds"]["0002"],
                {"file": f"{hd_dir}/bg_0002.png", "w": 24, "h": 32},
            )

    def test_non_png_files_and_files_without_room_id_are_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            bg_dir = os.path.join(tmp, "bg")
            os.makedirs(bg_dir)
            write_png(os.path.join(bg_dir, "0001_logo.png"), 10, 20)
            with open(os.path.join(bg_dir, "notes.txt"), "w", encoding="utf-8") as f:
                f.write("kein bild\n")
            with open(os.path.join(bg_dir, "0003_ohne"), "w", encoding="utf-8") as f:
                f.write("keine endung\n")
            write_png(os.path.join(bg_dir, "abc_1.png"), 3, 3)
            output = os.path.join(tmp, "manifest.json")
            rc, _ = run_main(bg_dir, "assets/upscaled/backgrounds", output)
            self.assertEqual(rc, 0)
            with open(output, encoding="utf-8") as f:
                manifest = json.load(f)
            self.assertEqual(sorted(manifest["backgrounds"].keys()), ["0001"])
            self.assertEqual(manifest["metadata"]["total_rooms"], 1)

    def test_uppercase_png_extension_is_counted(self):
        with tempfile.TemporaryDirectory() as tmp:
            bg_dir = os.path.join(tmp, "bg")
            os.makedirs(bg_dir)
            write_png(os.path.join(bg_dir, "0004_HAUS.PNG"), 5, 7)
            output = os.path.join(tmp, "manifest.json")
            rc, _ = run_main(bg_dir, "assets/upscaled/backgrounds", output)
            self.assertEqual(rc, 0)
            with open(output, encoding="utf-8") as f:
                manifest = json.load(f)
            self.assertEqual(manifest["metadata"]["total_rooms"], 1)
            self.assertEqual(manifest["backgrounds"]["0004"]["w"], 20)
            self.assertEqual(manifest["backgrounds"]["0004"]["h"], 28)

    def test_hd_dir_backslashes_are_normalized_in_file_field(self):
        with tempfile.TemporaryDirectory() as tmp:
            bg_dir = os.path.join(tmp, "bg")
            os.makedirs(bg_dir)
            write_png(os.path.join(bg_dir, "0001_logo.png"), 10, 20)
            output = os.path.join(tmp, "manifest.json")
            rc, _ = run_main(bg_dir, r"C:\hd", output)
            self.assertEqual(rc, 0)
            with open(output, encoding="utf-8") as f:
                manifest = json.load(f)
            self.assertEqual(manifest["backgrounds"]["0001"]["file"], "C:/hd/bg_0001.png")
            self.assertEqual(manifest["asset_dirs"]["backgrounds"], "C:/hd")

    def test_empty_bg_dir_yields_zero_rooms_and_return_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            bg_dir = os.path.join(tmp, "bg")
            os.makedirs(bg_dir)
            output = os.path.join(tmp, "manifest.json")
            rc, out = run_main(bg_dir, "assets/upscaled/backgrounds", output)
            self.assertEqual(rc, 0)
            self.assertIn("Generated manifest with 0 rooms", out)
            with open(output, encoding="utf-8") as f:
                manifest = json.load(f)
            self.assertEqual(manifest["metadata"]["total_rooms"], 0)
            self.assertEqual(manifest["backgrounds"], {})


if __name__ == "__main__":
    unittest.main()
