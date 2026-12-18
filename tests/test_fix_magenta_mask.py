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

import fix_magenta_mask
from fix_magenta_mask import clean, magenta_amount

TEMP_ROOT = "/opt/data/cache/scratch"


def read_bytes(path):
    with open(path, "rb") as handle:
        return handle.read()


def write_rgba(path, pixels):
    height = len(pixels)
    width = len(pixels[0])
    image = Image.new("RGBA", (width, height))
    for y, row in enumerate(pixels):
        for x, pixel in enumerate(row):
            image.putpixel((x, y), pixel)
    image.save(path)


class TestMagentaAmount(unittest.TestCase):
    def test_typical_magenta_returns_minus_green(self):
        rgb = np.array([[[200, 0, 200]]], dtype=np.uint8)
        self.assertEqual(int(magenta_amount(rgb)[0, 0]), 200)

    def test_green_larger_than_channels_clips_to_zero(self):
        rgb = np.array([[[200, 250, 200]]], dtype=np.uint8)
        self.assertEqual(int(magenta_amount(rgb)[0, 0]), 0)

    def test_mixed_pixel_returns_thirty(self):
        rgb = np.array([[[150, 100, 130]]], dtype=np.uint8)
        self.assertEqual(int(magenta_amount(rgb)[0, 0]), 30)

    def test_full_magenta_returns_255(self):
        rgb = np.array([[[255, 0, 255]]], dtype=np.uint8)
        self.assertEqual(int(magenta_amount(rgb)[0, 0]), 255)


class TestClean(unittest.TestCase):
    def make_magenta_png(self, directory):
        path = os.path.join(directory, "obj.png")
        write_rgba(
            path,
            [
                [(230, 10, 220, 255), (100, 120, 90, 255)],
                [(100, 120, 90, 255), (100, 120, 90, 255)],
            ],
        )
        return path

    def test_dry_run_reports_magenta_and_keeps_file_bytes(self):
        with tempfile.TemporaryDirectory(dir=TEMP_ROOT) as tmp:
            path = self.make_magenta_png(tmp)
            before = read_bytes(path)
            rep = clean(path, False)
            after = read_bytes(path)
            self.assertEqual(rep["file"], "obj.png")
            self.assertEqual(rep["size"], (2, 2))
            self.assertEqual(rep["opaque_before"], 4)
            self.assertEqual(rep["magenta_pixels"], 1)
            self.assertEqual(rep["magenta_opaque"], 1)
            self.assertEqual(rep["status"], "dry-run")
            self.assertNotEqual(rep["status"], "sauber")
            self.assertEqual(rep["opaque_after"], 3)
            self.assertEqual(before, after)

    def test_apply_writes_transparency_and_preserves_other_pixels(self):
        with tempfile.TemporaryDirectory(dir=TEMP_ROOT) as tmp:
            path = self.make_magenta_png(tmp)
            before = read_bytes(path)
            rep = clean(path, True)
            after = read_bytes(path)
            self.assertEqual(rep["status"], "geschrieben")
            self.assertEqual(rep["magenta_opaque"], 1)
            self.assertEqual(rep["opaque_before"], 4)
            self.assertLess(rep["opaque_after"], rep["opaque_before"])
            self.assertEqual(rep["pixel_geaendert"], 1)
            self.assertNotEqual(before, after)
            with Image.open(path) as img:
                self.assertEqual(img.mode, "RGBA")
                magenta_pixel = img.getpixel((0, 0))
                other_pixel = img.getpixel((0, 1))
            self.assertLess(magenta_pixel[3], 255)
            self.assertEqual(magenta_pixel[:3], (230, 10, 220))
            self.assertEqual(other_pixel, (100, 120, 90, 255))

    def test_plain_background_is_sauber_without_pixel_geaendert(self):
        with tempfile.TemporaryDirectory(dir=TEMP_ROOT) as tmp:
            path = os.path.join(tmp, "plain.png")
            write_rgba(
                path,
                [
                    [(100, 120, 90, 255), (100, 120, 90, 255)],
                    [(100, 120, 90, 255), (100, 120, 90, 255)],
                ],
            )
            rep = clean(path, False)
            self.assertEqual(rep["status"], "sauber")
            self.assertEqual(rep["magenta_pixels"], 0)
            self.assertEqual(rep["magenta_opaque"], 0)
            self.assertNotIn("pixel_geaendert", rep)

    def test_pale_magenta_over_green_plus_40_is_detected(self):
        with tempfile.TemporaryDirectory(dir=TEMP_ROOT) as tmp:
            path = os.path.join(tmp, "pale.png")
            write_rgba(path, [[(200, 145, 190, 255)]])
            rep = clean(path, False)
            self.assertEqual(rep["magenta_pixels"], 1)
            self.assertEqual(rep["magenta_opaque"], 1)
            self.assertEqual(rep["status"], "dry-run")

    def test_pale_magenta_at_exact_green_plus_40_is_not_detected(self):
        with tempfile.TemporaryDirectory(dir=TEMP_ROOT) as tmp:
            path = os.path.join(tmp, "pale_boundary.png")
            write_rgba(path, [[(200, 150, 190, 255)]])
            rep = clean(path, False)
            self.assertEqual(rep["magenta_pixels"], 0)
            self.assertEqual(rep["magenta_opaque"], 0)
            self.assertEqual(rep["status"], "sauber")

    def test_gold_brown_is_not_magenta(self):
        with tempfile.TemporaryDirectory(dir=TEMP_ROOT) as tmp:
            path = os.path.join(tmp, "gold.png")
            write_rgba(path, [[(160, 120, 100, 255)]])
            rep = clean(path, False)
            self.assertEqual(rep["magenta_pixels"], 0)
            self.assertEqual(rep["magenta_opaque"], 0)
            self.assertEqual(rep["status"], "sauber")

    def test_fully_transparent_pixels_do_not_count_as_opaque(self):
        with tempfile.TemporaryDirectory(dir=TEMP_ROOT) as tmp:
            path = os.path.join(tmp, "clear.png")
            write_rgba(
                path,
                [
                    [(230, 10, 220, 0), (230, 10, 220, 0)],
                    [(230, 10, 220, 0), (230, 10, 220, 0)],
                ],
            )
            rep = clean(path, False)
            self.assertEqual(rep["opaque_before"], 0)
            self.assertEqual(rep["magenta_pixels"], 4)
            self.assertEqual(rep["magenta_opaque"], 0)


class TestMain(unittest.TestCase):
    def make_png(self, directory):
        path = os.path.join(directory, "obj.png")
        write_rgba(
            path,
            [
                [(230, 10, 220, 255), (100, 120, 90, 255)],
                [(100, 120, 90, 255), (100, 120, 90, 255)],
            ],
        )
        return path

    def test_dry_run_with_backup_dir_flag_creates_no_backup(self):
        with tempfile.TemporaryDirectory(dir=TEMP_ROOT) as tmp:
            path = self.make_png(tmp)
            backup_dir = os.path.join(tmp, "backup")
            before = read_bytes(path)
            out = io.StringIO()
            argv = ["fix_magenta_mask.py", "--backup-dir", backup_dir, path]
            with mock.patch.object(sys, "argv", argv):
                with contextlib.redirect_stdout(out):
                    fix_magenta_mask.main()
            self.assertFalse(os.path.exists(backup_dir))
            self.assertEqual(read_bytes(path), before)
            self.assertIn("status=dry-run", out.getvalue())
            self.assertNotIn("Sicherung nach", out.getvalue())

    def test_apply_without_backup_dir_writes_without_backup(self):
        with tempfile.TemporaryDirectory(dir=TEMP_ROOT) as tmp:
            path = self.make_png(tmp)
            before = read_bytes(path)
            out = io.StringIO()
            argv = ["fix_magenta_mask.py", "--apply", path]
            with mock.patch.object(sys, "argv", argv):
                with contextlib.redirect_stdout(out):
                    fix_magenta_mask.main()
            self.assertEqual(os.listdir(tmp), ["obj.png"])
            self.assertNotEqual(read_bytes(path), before)
            self.assertIn("status=geschrieben", out.getvalue())
            self.assertNotIn("Sicherung nach", out.getvalue())

    def test_apply_with_backup_dir_creates_backup_and_writes(self):
        with tempfile.TemporaryDirectory(dir=TEMP_ROOT) as tmp:
            path = self.make_png(tmp)
            backup_dir = os.path.join(tmp, "backup")
            before = read_bytes(path)
            out = io.StringIO()
            argv = [
                "fix_magenta_mask.py",
                "--apply",
                "--backup-dir",
                backup_dir,
                path,
            ]
            with mock.patch.object(sys, "argv", argv):
                with contextlib.redirect_stdout(out):
                    fix_magenta_mask.main()
            backup_path = os.path.join(backup_dir, "obj.png")
            self.assertTrue(os.path.isfile(backup_path))
            self.assertEqual(read_bytes(backup_path), before)
            self.assertNotEqual(read_bytes(path), before)
            output = out.getvalue()
            self.assertIn("Sicherung nach", output)
            self.assertIn("status=geschrieben", output)


if __name__ == "__main__":
    unittest.main()
