#!/usr/bin/env python3
import contextlib
import io
import os
import sys
import tempfile
import unittest

from PIL import Image

SCRIPTS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"
)
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import fix_shipcom_width

TARGET_SIZE = (4992, 4800)


def png_bytes(width, height, colour=(10, 20, 30)):
    buffer = io.BytesIO()
    Image.new("RGB", (width, height), colour).save(buffer, format="PNG")
    return buffer.getvalue()


class TestFixShipcomWidth(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.BIG_PNG = png_bytes(*TARGET_SIZE)
        cls.SMALL_PNG = png_bytes(4, 4)
        cls.DOT_PNG = png_bytes(1, 1)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.bg = tmp.name

        self.addCleanup(setattr, fix_shipcom_width, "BG", fix_shipcom_width.BG)
        self.addCleanup(setattr, fix_shipcom_width, "ROOMS", fix_shipcom_width.ROOMS)
        self.addCleanup(setattr, fix_shipcom_width, "SCALE", fix_shipcom_width.SCALE)
        self.addCleanup(setattr, sys, "argv", sys.argv)

        fix_shipcom_width.BG = self.bg
        fix_shipcom_width.ROOMS = [40]
        sys.argv = ["fix_shipcom_width.py"]

    def write_png(self, name, data):
        path = os.path.join(self.bg, name)
        with open(path, "wb") as fh:
            fh.write(data)
        return path

    def read_bytes(self, path):
        with open(path, "rb") as fh:
            return fh.read()

    def image_size(self, path):
        with Image.open(path) as im:
            return im.size

    def run_main(self, dry=False, rooms=None):
        if rooms is not None:
            fix_shipcom_width.ROOMS = rooms
        sys.argv = ["fix_shipcom_width.py"] + (["--dry-run"] if dry else [])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            fix_shipcom_width.main()
        return out.getvalue()

    def test_normal_run_resizes_4x4_to_4992x4800(self):
        path = self.write_png("0040_a.png", self.SMALL_PNG)
        out = self.run_main()
        self.assertEqual(self.image_size(path), TARGET_SIZE)
        self.assertIn("0040_a.png 4x4 -> 4992x4800", out)
        self.assertIn("Geaenderte Dateien: 1", out)

    def test_dry_run_keeps_file_bytes_and_reports_probe(self):
        path = self.write_png("0040_a.png", self.SMALL_PNG)
        before = self.read_bytes(path)
        out = self.run_main(dry=True)
        self.assertEqual(self.read_bytes(path), before)
        self.assertEqual(self.image_size(path), (4, 4))
        self.assertIn("(Probe)", out)
        self.assertIn("Geaenderte Dateien: 0", out)

    def test_already_target_size_reports_ist_schon_and_keeps_file(self):
        path = self.write_png("0040_a.png", self.BIG_PNG)
        before = self.read_bytes(path)
        stat_before = os.stat(path)
        out = self.run_main()
        self.assertIn("ist schon", out)
        self.assertIn("Geaenderte Dateien: 0", out)
        self.assertEqual(self.read_bytes(path), before)
        stat_after = os.stat(path)
        self.assertEqual(stat_after.st_mtime_ns, stat_before.st_mtime_ns)

    def test_empty_dir_reports_missing_file(self):
        out = self.run_main()
        self.assertIn("Raum 40: keine Datei gefunden", out)
        self.assertIn("Geaenderte Dateien: 0", out)

    def test_two_files_in_same_room_both_resized(self):
        path_a = self.write_png("0040_a.png", self.SMALL_PNG)
        path_b = self.write_png("0040_b.png", self.SMALL_PNG)
        out = self.run_main()
        self.assertEqual(self.image_size(path_a), TARGET_SIZE)
        self.assertEqual(self.image_size(path_b), TARGET_SIZE)
        self.assertIn("Geaenderte Dateien: 2", out)

    def test_other_room_file_not_touched(self):
        path = self.write_png("0041_x.png", self.SMALL_PNG)
        before = self.read_bytes(path)
        out = self.run_main(rooms=[40])
        self.assertEqual(self.read_bytes(path), before)
        self.assertEqual(self.image_size(path), (4, 4))
        self.assertIn("Raum 40: keine Datei gefunden", out)
        self.assertIn("Geaenderte Dateien: 0", out)

    def test_1x1_png_resized_to_target(self):
        path = self.write_png("0040_a.png", self.DOT_PNG)
        out = self.run_main()
        self.assertEqual(self.image_size(path), TARGET_SIZE)
        self.assertIn("Geaenderte Dateien: 1", out)
        self.assertIn("0040_a.png 1x1 -> 4992x4800", out)

    def test_multiple_rooms_each_counted(self):
        path_40 = self.write_png("0040_a.png", self.SMALL_PNG)
        path_41 = self.write_png("0041_a.png", self.SMALL_PNG)
        out = self.run_main(rooms=[40, 41])
        self.assertEqual(self.image_size(path_40), TARGET_SIZE)
        self.assertEqual(self.image_size(path_41), TARGET_SIZE)
        self.assertIn("Raum 40: 0040_a.png 4x4 -> 4992x4800", out)
        self.assertIn("Raum 41: 0041_a.png 4x4 -> 4992x4800", out)
        self.assertIn("Geaenderte Dateien: 2", out)

    def test_target_size_and_small_file_mixed_counts_only_changed(self):
        path_big = self.write_png("0040_a.png", self.BIG_PNG)
        path_small = self.write_png("0040_b.png", self.SMALL_PNG)
        before_big = self.read_bytes(path_big)
        out = self.run_main()
        self.assertEqual(self.read_bytes(path_big), before_big)
        self.assertEqual(self.image_size(path_big), TARGET_SIZE)
        self.assertEqual(self.image_size(path_small), TARGET_SIZE)
        self.assertIn("ist schon", out)
        self.assertIn("Geaenderte Dateien: 1", out)

    def test_dry_run_with_two_files_counts_zero_and_keeps_both(self):
        path_a = self.write_png("0040_a.png", self.SMALL_PNG)
        path_b = self.write_png("0040_b.png", self.SMALL_PNG)
        before_a = self.read_bytes(path_a)
        before_b = self.read_bytes(path_b)
        out = self.run_main(dry=True)
        self.assertEqual(self.read_bytes(path_a), before_a)
        self.assertEqual(self.read_bytes(path_b), before_b)
        self.assertEqual(out.count("(Probe)"), 2)
        self.assertIn("Geaenderte Dateien: 0", out)

    def test_unmatched_filenames_are_ignored(self):
        paths = [
            self.write_png("0040_a.jpg", self.SMALL_PNG),
            self.write_png("040_a.png", self.SMALL_PNG),
            self.write_png("00400_a.png", self.SMALL_PNG),
        ]
        before = [self.read_bytes(path) for path in paths]
        out = self.run_main(rooms=[40])
        self.assertIn("Raum 40: keine Datei gefunden", out)
        self.assertIn("Geaenderte Dateien: 0", out)
        for path, old in zip(paths, before):
            self.assertEqual(self.read_bytes(path), old)
            self.assertEqual(self.image_size(path), (4, 4))

    def test_scale_is_applied_to_target_size(self):
        fix_shipcom_width.SCALE = 2
        path = self.write_png("0040_a.png", self.SMALL_PNG)
        out = self.run_main(rooms=[40])
        self.assertEqual(self.image_size(path), (2496, 2400))
        self.assertIn("0040_a.png 4x4 -> 2496x2400", out)
        self.assertIn("Geaenderte Dateien: 1", out)


if __name__ == "__main__":
    unittest.main()
