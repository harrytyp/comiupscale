#!/usr/bin/env python3
import os
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(REPO_ROOT, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

with tempfile.TemporaryDirectory() as _import_tmp:
    _prev_cwd = os.getcwd()
    os.chdir(_import_tmp)
    try:
        import add_object_alpha_v5 as aoa

        IMPORT_CREATED = sorted(os.listdir(_import_tmp))
    finally:
        os.chdir(_prev_cwd)


def write_p_image(path, indices):
    arr = np.array(indices, dtype=np.uint8)
    image = Image.fromarray(arr, mode="P")
    image.putpalette([i for i in range(256) for _ in range(3)])
    image.save(path)


def write_rgb_image(path, rgb):
    arr = np.array(rgb, dtype=np.uint8)
    Image.fromarray(arr, mode="RGB").save(path)


def rgb_pattern(width, height):
    pixels = []
    for y in range(height):
        row = []
        for x in range(width):
            row.append((10 + x * 20, 20 + y * 20, 30 + (x + y) * 10))
        pixels.append(row)
    return pixels


class TestProcess(unittest.TestCase):
    def test_process_missing_hd_returns_false(self):
        with tempfile.TemporaryDirectory() as tmp:
            src_path = os.path.join(tmp, "src.png")
            hd_path = os.path.join(tmp, "missing.png")
            write_p_image(src_path, [[255, 255], [255, 255]])

            self.assertFalse(aoa.process(src_path, hd_path))

    def test_process_rgb_source_returns_false_and_leaves_hd_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            src_path = os.path.join(tmp, "src.png")
            hd_path = os.path.join(tmp, "hd.png")
            rgb = rgb_pattern(4, 4)
            Image.fromarray(np.array(rgb, dtype=np.uint8), mode="RGB").save(src_path)
            write_rgb_image(hd_path, rgb)

            with open(hd_path, "rb") as handle:
                before = handle.read()

            self.assertFalse(aoa.process(src_path, hd_path))

            with open(hd_path, "rb") as handle:
                after = handle.read()
            self.assertEqual(before, after)
            with Image.open(hd_path) as image:
                self.assertEqual(image.mode, "RGB")

    def test_process_p_source_writes_rgba_with_alpha_mask(self):
        with tempfile.TemporaryDirectory() as tmp:
            src_path = os.path.join(tmp, "src.png")
            hd_path = os.path.join(tmp, "hd.png")
            write_p_image(
                src_path,
                [
                    [255, 255, 255, 255],
                    [255, 7, 7, 255],
                    [255, 7, 7, 255],
                    [255, 255, 255, 255],
                ],
            )
            rgb = rgb_pattern(4, 4)
            write_rgb_image(hd_path, rgb)

            self.assertTrue(aoa.process(src_path, hd_path))

            with Image.open(hd_path) as image:
                self.assertEqual(image.mode, "RGBA")
                self.assertEqual(image.size, (4, 4))
                result = np.array(image)

            self.assertEqual(result[0, 0, 3], 0)
            self.assertEqual(result[0, 3, 3], 0)
            self.assertEqual(result[3, 0, 3], 0)
            self.assertEqual(result[3, 3, 3], 0)
            self.assertEqual(int(result[1, 1, 3]), 255)
            self.assertEqual(int(result[1, 2, 3]), 255)
            self.assertEqual(int(result[2, 1, 3]), 255)
            self.assertEqual(int(result[2, 2, 3]), 255)
            self.assertTrue(np.array_equal(result[:, :, :3], np.array(rgb, dtype=np.uint8)))

    def test_process_scales_2x2_to_4x4(self):
        with tempfile.TemporaryDirectory() as tmp:
            src_path = os.path.join(tmp, "src.png")
            hd_path = os.path.join(tmp, "hd.png")
            write_p_image(src_path, [[255, 255], [255, 7]])
            rgb = rgb_pattern(4, 4)
            write_rgb_image(hd_path, rgb)

            self.assertTrue(aoa.process(src_path, hd_path))

            with Image.open(hd_path) as image:
                self.assertEqual(image.mode, "RGBA")
                self.assertEqual(image.size, (4, 4))
                result = np.array(image)

            self.assertEqual(result[0, 0, 3], 0)
            self.assertTrue(np.array_equal(result[:, :, :3], np.array(rgb, dtype=np.uint8)))

    def test_process_all_background_gives_zero_alpha(self):
        with tempfile.TemporaryDirectory() as tmp:
            src_path = os.path.join(tmp, "src.png")
            hd_path = os.path.join(tmp, "hd.png")
            write_p_image(src_path, [[255, 255], [255, 255]])
            write_rgb_image(hd_path, rgb_pattern(4, 4))

            self.assertTrue(aoa.process(src_path, hd_path))

            with Image.open(hd_path) as image:
                result = np.array(image)
            self.assertTrue(np.all(result[:, :, 3] == 0))

    def test_process_overwrites_hd_in_place_same_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            src_path = os.path.join(tmp, "src.png")
            hd_path = os.path.join(tmp, "hd.png")
            write_p_image(src_path, [[255, 255], [255, 7]])
            write_rgb_image(hd_path, rgb_pattern(4, 4))
            before_inode = os.stat(hd_path).st_ino

            self.assertTrue(aoa.process(src_path, hd_path))

            self.assertTrue(os.path.exists(hd_path))
            self.assertEqual(before_inode, os.stat(hd_path).st_ino)
            self.assertEqual(sorted(os.listdir(tmp)), ["hd.png", "src.png"])
            with Image.open(hd_path) as image:
                self.assertEqual(image.mode, "RGBA")

    def test_process_uses_most_frequent_border_index_as_background(self):
        with tempfile.TemporaryDirectory() as tmp:
            src_path = os.path.join(tmp, "src.png")
            hd_path = os.path.join(tmp, "hd.png")
            write_p_image(
                src_path,
                [
                    [3, 3, 3, 3],
                    [3, 7, 7, 3],
                    [3, 7, 7, 3],
                    [3, 3, 3, 3],
                ],
            )
            write_rgb_image(hd_path, rgb_pattern(4, 4))

            self.assertTrue(aoa.process(src_path, hd_path))

            with Image.open(hd_path) as image:
                result = np.array(image)
            self.assertEqual(result[0, 0, 3], 0)
            self.assertEqual(int(result[1, 1, 3]), 255)


class TestProcessDir(unittest.TestCase):
    def test_process_dir_missing_src_returns_zero_and_does_not_create_hd(self):
        with tempfile.TemporaryDirectory() as tmp:
            src_dir = os.path.join(tmp, "missing_src")
            hd_dir = os.path.join(tmp, "hd_out")

            self.assertEqual(aoa.process_dir(src_dir, hd_dir, "objects"), 0)
            self.assertFalse(os.path.exists(hd_dir))

    def test_process_dir_counts_two_pngs_and_ignores_txt(self):
        with tempfile.TemporaryDirectory() as tmp:
            src_dir = os.path.join(tmp, "src")
            hd_dir = os.path.join(tmp, "hd")
            os.makedirs(src_dir)
            os.makedirs(hd_dir)
            p_indices = [[255, 255], [255, 7]]
            for name in ("a.png", "b.png"):
                write_p_image(os.path.join(src_dir, name), p_indices)
                write_rgb_image(os.path.join(hd_dir, name), rgb_pattern(4, 4))
            with open(os.path.join(src_dir, "notes.txt"), "w", encoding="utf-8") as handle:
                handle.write("not an image\n")
            with open(os.path.join(hd_dir, "notes.txt"), "w", encoding="utf-8") as handle:
                handle.write("untouched target\n")

            self.assertEqual(aoa.process_dir(src_dir, hd_dir, "objects"), 2)
            with Image.open(os.path.join(hd_dir, "a.png")) as image:
                self.assertEqual(image.mode, "RGBA")
            with Image.open(os.path.join(hd_dir, "b.png")) as image:
                self.assertEqual(image.mode, "RGBA")
            with open(os.path.join(hd_dir, "notes.txt"), encoding="utf-8") as handle:
                self.assertEqual(handle.read(), "untouched target\n")

    def test_process_dir_skips_png_without_hd_counterpart(self):
        with tempfile.TemporaryDirectory() as tmp:
            src_dir = os.path.join(tmp, "src")
            hd_dir = os.path.join(tmp, "hd")
            os.makedirs(src_dir)
            os.makedirs(hd_dir)
            p_indices = [[255, 255], [255, 7]]
            write_p_image(os.path.join(src_dir, "with_hd.png"), p_indices)
            write_rgb_image(os.path.join(hd_dir, "with_hd.png"), rgb_pattern(4, 4))
            write_p_image(os.path.join(src_dir, "without_hd.png"), p_indices)

            self.assertEqual(aoa.process_dir(src_dir, hd_dir, "objects"), 1)
            self.assertTrue(os.path.exists(os.path.join(hd_dir, "with_hd.png")))
            self.assertFalse(os.path.exists(os.path.join(hd_dir, "without_hd.png")))

    def test_process_dir_creates_target_dir_for_empty_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            src_dir = os.path.join(tmp, "src")
            hd_dir = os.path.join(tmp, "nested", "hd")
            os.makedirs(src_dir)

            self.assertEqual(aoa.process_dir(src_dir, hd_dir, "objects"), 0)
            self.assertTrue(os.path.isdir(hd_dir))

    def test_process_dir_label_objects_and_layers_behave_the_same(self):
        with tempfile.TemporaryDirectory() as tmp:
            results = {}
            for label in ("objects", "layers"):
                src_dir = os.path.join(tmp, "src_" + label)
                hd_dir = os.path.join(tmp, "hd_" + label)
                os.makedirs(src_dir)
                os.makedirs(hd_dir)
                write_p_image(
                    os.path.join(src_dir, "one.png"),
                    [[255, 255, 255, 255], [255, 7, 7, 255], [255, 255, 255, 255], [255, 255, 255, 255]],
                )
                write_rgb_image(os.path.join(hd_dir, "one.png"), rgb_pattern(4, 4))
                count = aoa.process_dir(src_dir, hd_dir, label)
                with Image.open(os.path.join(hd_dir, "one.png")) as image:
                    results[label] = (count, image.mode, np.array(image))

            self.assertEqual(results["objects"][0], 1)
            self.assertEqual(results["layers"][0], 1)
            self.assertEqual(results["objects"][1], "RGBA")
            self.assertEqual(results["layers"][1], "RGBA")
            self.assertTrue(np.array_equal(results["objects"][2], results["layers"][2]))

    def test_import_created_nothing_in_working_directory(self):
        self.assertEqual(IMPORT_CREATED, [])
        self.assertFalse(os.path.isabs(aoa.SRC))
        self.assertFalse(os.path.isabs(aoa.HD))
        self.assertFalse(os.path.isabs(aoa.SRC_L))
        self.assertFalse(os.path.isabs(aoa.HD_L))


if __name__ == "__main__":
    unittest.main(verbosity=2)
