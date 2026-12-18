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

import add_object_alpha_v4 as aoa


PALETTE = [0] * 768
PALETTE[7 * 3:7 * 3 + 3] = [10, 20, 30]
PALETTE[255 * 3:255 * 3 + 3] = [255, 0, 255]


def write_indexed_png(path, rows):
    height = len(rows)
    width = len(rows[0])
    image = Image.new("P", (width, height))
    image.putpalette(PALETTE)
    image.putdata([value for row in rows for value in row])
    image.save(path)


def write_rgb_png(path, size, color=(1, 2, 3)):
    Image.new("RGB", size, color).save(path)


class TestProcess(unittest.TestCase):
    def test_missing_hd_path_returns_false(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src.png")
            hd = os.path.join(tmp, "missing.png")
            write_indexed_png(src, [[255, 255], [255, 255]])
            self.assertFalse(aoa.process(src, hd))
            self.assertFalse(os.path.exists(hd))

    def test_rgb_source_returns_false_and_leaves_hd_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src.png")
            hd = os.path.join(tmp, "hd.png")
            Image.new("RGB", (2, 2), (4, 5, 6)).save(src)
            Image.new("RGB", (2, 2), (9, 8, 7)).save(hd)
            self.assertFalse(aoa.process(src, hd))
            with Image.open(hd) as result:
                self.assertEqual(result.mode, "RGB")
                self.assertEqual(result.size, (2, 2))
                self.assertEqual(result.getpixel((0, 0)), (9, 8, 7))

    def test_palette_border_background_alpha_and_hd_rgb(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src.png")
            hd = os.path.join(tmp, "hd.png")
            write_indexed_png(
                src,
                [
                    [255, 255, 255, 255],
                    [255, 7, 7, 255],
                    [255, 7, 7, 255],
                    [255, 255, 255, 255],
                ],
            )
            hd_pixels = np.arange(4 * 4 * 3, dtype=np.uint8).reshape(4, 4, 3)
            Image.fromarray(hd_pixels, mode="RGB").save(hd)
            self.assertTrue(aoa.process(src, hd))
            with Image.open(hd) as result:
                self.assertEqual(result.mode, "RGBA")
                self.assertEqual(result.size, (4, 4))
                rgba = np.array(result)
            alpha = rgba[:, :, 3]
            self.assertEqual(alpha[0, 0], 0)
            self.assertEqual(alpha[0, 3], 0)
            self.assertEqual(alpha[3, 0], 0)
            self.assertEqual(alpha[3, 3], 0)
            self.assertEqual(alpha[1, 1], 255)
            self.assertEqual(alpha[1, 2], 255)
            self.assertEqual(alpha[2, 1], 255)
            self.assertEqual(alpha[2, 2], 255)
            np.testing.assert_array_equal(rgba[1:3, 1:3, :3], hd_pixels[1:3, 1:3])

    def test_all_background_palette_gives_zero_alpha_everywhere(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src.png")
            hd = os.path.join(tmp, "hd.png")
            write_indexed_png(src, [[255, 255], [255, 255]])
            hd_pixels = np.full((4, 4, 3), (11, 22, 33), dtype=np.uint8)
            Image.fromarray(hd_pixels, mode="RGB").save(hd)
            self.assertTrue(aoa.process(src, hd))
            with Image.open(hd) as result:
                self.assertEqual(result.mode, "RGBA")
                self.assertEqual(result.size, (4, 4))
                rgba = np.array(result)
            self.assertTrue(np.all(rgba[:, :, 3] == 0))
            np.testing.assert_array_equal(rgba[:, :, :3], hd_pixels)

    def test_mask_is_scaled_up_to_hd_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "src.png")
            hd = os.path.join(tmp, "hd.png")
            write_indexed_png(src, [[7, 255], [255, 255]])
            write_rgb_png(hd, (4, 4), (20, 30, 40))
            self.assertTrue(aoa.process(src, hd))
            with Image.open(hd) as result:
                self.assertEqual(result.mode, "RGBA")
                self.assertEqual(result.size, (4, 4))
                rgba = np.array(result)
            self.assertEqual(rgba[0, 0, 3], 255)
            self.assertEqual(rgba[0, 3, 3], 0)
            self.assertEqual(rgba[3, 3, 3], 0)


class TestProcessDir(unittest.TestCase):
    def test_missing_src_dir_returns_zero_and_creates_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            src_dir = os.path.join(tmp, "missing_src")
            hd_dir = os.path.join(tmp, "new_hd")
            self.assertEqual(aoa.process_dir(src_dir, hd_dir), 0)
            self.assertFalse(os.path.exists(hd_dir))

    def test_two_pngs_counted_and_text_file_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            src_dir = os.path.join(tmp, "src")
            hd_dir = os.path.join(tmp, "hd")
            os.makedirs(src_dir)
            os.makedirs(hd_dir)
            write_indexed_png(os.path.join(src_dir, "a.png"), [[255, 255], [255, 255]])
            write_indexed_png(os.path.join(src_dir, "b.png"), [[7, 255], [255, 255]])
            with open(os.path.join(src_dir, "note.txt"), "w", encoding="utf-8") as handle:
                handle.write("not an image")
            write_rgb_png(os.path.join(hd_dir, "a.png"), (4, 4))
            write_rgb_png(os.path.join(hd_dir, "b.png"), (4, 4))
            self.assertEqual(aoa.process_dir(src_dir, hd_dir), 2)
            self.assertFalse(os.path.exists(os.path.join(hd_dir, "note.txt")))
            for name in ("a.png", "b.png"):
                with Image.open(os.path.join(hd_dir, name)) as result:
                    self.assertEqual(result.mode, "RGBA")

    def test_png_without_hd_counterpart_is_not_counted(self):
        with tempfile.TemporaryDirectory() as tmp:
            src_dir = os.path.join(tmp, "src")
            hd_dir = os.path.join(tmp, "hd")
            os.makedirs(src_dir)
            os.makedirs(hd_dir)
            write_indexed_png(os.path.join(src_dir, "a.png"), [[255, 255], [255, 255]])
            write_indexed_png(os.path.join(src_dir, "b.png"), [[255, 255], [255, 255]])
            write_rgb_png(os.path.join(hd_dir, "a.png"), (4, 4))
            self.assertEqual(aoa.process_dir(src_dir, hd_dir), 1)
            self.assertTrue(os.path.exists(os.path.join(hd_dir, "a.png")))
            self.assertFalse(os.path.exists(os.path.join(hd_dir, "b.png")))

    def test_creates_missing_hd_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            src_dir = os.path.join(tmp, "src")
            hd_dir = os.path.join(tmp, "nested", "hd")
            os.makedirs(src_dir)
            write_indexed_png(os.path.join(src_dir, "a.png"), [[255, 255], [255, 255]])
            self.assertEqual(aoa.process_dir(src_dir, hd_dir), 0)
            self.assertTrue(os.path.isdir(hd_dir))
            self.assertEqual(os.listdir(hd_dir), [])

    def test_overwrites_existing_hd_file_in_place_as_rgba(self):
        with tempfile.TemporaryDirectory() as tmp:
            src_dir = os.path.join(tmp, "src")
            hd_dir = os.path.join(tmp, "hd")
            os.makedirs(src_dir)
            os.makedirs(hd_dir)
            write_indexed_png(os.path.join(src_dir, "a.png"), [[7, 255], [255, 255]])
            hd_path = os.path.join(hd_dir, "a.png")
            write_rgb_png(hd_path, (4, 4), (50, 60, 70))
            before = os.stat(hd_path)
            self.assertEqual(aoa.process_dir(src_dir, hd_dir), 1)
            after = os.stat(hd_path)
            self.assertEqual(after.st_ino, before.st_ino)
            with Image.open(hd_path) as result:
                self.assertEqual(result.mode, "RGBA")
                self.assertEqual(result.size, (4, 4))

    def test_rgb_source_png_is_not_counted(self):
        with tempfile.TemporaryDirectory() as tmp:
            src_dir = os.path.join(tmp, "src")
            hd_dir = os.path.join(tmp, "hd")
            os.makedirs(src_dir)
            os.makedirs(hd_dir)
            Image.new("RGB", (2, 2), (1, 2, 3)).save(os.path.join(src_dir, "a.png"))
            write_rgb_png(os.path.join(hd_dir, "a.png"), (2, 2), (8, 9, 10))
            self.assertEqual(aoa.process_dir(src_dir, hd_dir), 0)
            with Image.open(os.path.join(hd_dir, "a.png")) as result:
                self.assertEqual(result.mode, "RGB")
                self.assertEqual(result.getpixel((0, 0)), (8, 9, 10))


if __name__ == "__main__":
    unittest.main()
