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

SCRIPTS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import compare_upscale_result


def save_rgba(path, array):
    Image.fromarray(np.asarray(array, dtype=np.uint8), "RGBA").save(path)


def run_main(old_dir, new_dir, sheet_path, limit=None):
    argv = [
        "compare_upscale_result.py",
        "--old",
        old_dir,
        "--new",
        new_dir,
        "--sheet",
        sheet_path,
    ]
    if limit is not None:
        argv.extend(["--limit", str(limit)])
    buf = io.StringIO()
    with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(buf):
        rc = compare_upscale_result.main()
    return rc, buf.getvalue()


class CompareUpscaleResultLoadTests(unittest.TestCase):
    def test_load_reads_rgba_png_shape_and_dtype(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "bild.png")
            array = np.zeros((5, 7, 4), dtype=np.uint8)
            array[:, :, 3] = 255
            save_rgba(path, array)

            loaded = compare_upscale_result.load(path)
            self.assertEqual(loaded.shape, (5, 7, 4))
            self.assertEqual(loaded.dtype, np.uint8)


class CompareUpscaleResultMetricsTests(unittest.TestCase):
    def test_visible_metrics_fully_opaque_8x8_keeps_all_64_pixels(self):
        # np.roll wickelt am Arrayrand; die 3 Erosionsrunden nehmen dort nichts weg.
        array = np.zeros((8, 8, 4), dtype=np.uint8)
        array[:, :, :3] = 100
        array[:, :, 3] = 255

        metrics = compare_upscale_result.visible_metrics(array)
        self.assertIsNotNone(metrics)
        self.assertEqual(metrics["pixels"], 64)
        self.assertEqual(
            set(metrics.keys()),
            {"detail", "edge", "magenta", "pixels"},
        )

    def test_visible_metrics_translucent_image_returns_none(self):
        array = np.zeros((8, 8, 4), dtype=np.uint8)
        array[:, :, :3] = 100
        array[:, :, 3] = 128

        self.assertIsNone(compare_upscale_result.visible_metrics(array))

    def test_visible_metrics_counts_magenta_pixel(self):
        array = np.zeros((8, 8, 4), dtype=np.uint8)
        array[:, :, :3] = 100
        array[:, :, 3] = 255
        array[3, 3] = (227, 0, 195, 255)

        metrics = compare_upscale_result.visible_metrics(array)
        self.assertGreaterEqual(metrics["magenta"], 1)

    def test_visible_metrics_green_60_is_not_magenta(self):
        array = np.zeros((8, 8, 4), dtype=np.uint8)
        array[:, :, :3] = 100
        array[:, :, 3] = 255
        array[3, 3] = (227, 60, 195, 255)

        metrics = compare_upscale_result.visible_metrics(array)
        self.assertEqual(metrics["magenta"], 0)

    def test_visible_metrics_brightness_jump_has_positive_edge(self):
        array = np.zeros((8, 8, 4), dtype=np.uint8)
        array[:, :, 3] = 255
        array[:, :4, :3] = 0
        array[:, 4:, :3] = 255

        metrics = compare_upscale_result.visible_metrics(array)
        self.assertGreater(metrics["edge"], 0.0)

    def test_visible_metrics_solid_image_has_zero_edge_and_detail(self):
        array = np.zeros((8, 8, 4), dtype=np.uint8)
        array[:, :, :3] = 100
        array[:, :, 3] = 255

        metrics = compare_upscale_result.visible_metrics(array)
        self.assertEqual(metrics["edge"], 0.0)
        self.assertEqual(metrics["detail"], 0.0)

    def test_visible_metrics_checkerboard_has_positive_detail(self):
        array = np.zeros((8, 8, 4), dtype=np.uint8)
        array[:, :, 3] = 255
        for y in range(8):
            for x in range(8):
                value = 255 if (x + y) % 2 == 0 else 0
                array[y, x, :3] = value

        metrics = compare_upscale_result.visible_metrics(array)
        self.assertGreater(metrics["detail"], 0.0)


class CompareUpscaleResultMainTests(unittest.TestCase):
    def test_main_compares_pair_prints_row_and_writes_sheet(self):
        with tempfile.TemporaryDirectory() as tmp:
            old_dir = os.path.join(tmp, "old")
            new_dir = os.path.join(tmp, "new")
            os.makedirs(old_dir)
            os.makedirs(new_dir)
            array = np.zeros((8, 8, 4), dtype=np.uint8)
            array[:, :, :3] = 100
            array[:, :, 3] = 255
            save_rgba(os.path.join(old_dir, "textur.png"), array)
            save_rgba(os.path.join(new_dir, "textur.png"), array)
            sheet = os.path.join(tmp, "blatt.png")

            rc, out = run_main(old_dir, new_dir, sheet)
            self.assertIsNone(rc)
            self.assertIn("Datei", out)
            self.assertIn("Detail", out)
            self.assertIn("Kant", out)
            self.assertTrue(os.path.exists(sheet))

    def test_main_empty_news_folder_raises_keine_neuen_texturen(self):
        with tempfile.TemporaryDirectory() as tmp:
            old_dir = os.path.join(tmp, "old")
            new_dir = os.path.join(tmp, "new")
            os.makedirs(old_dir)
            os.makedirs(new_dir)
            sheet = os.path.join(tmp, "blatt.png")

            with self.assertRaises(SystemExit) as ctx:
                run_main(old_dir, new_dir, sheet)
            self.assertIn("keine neuen Texturen", str(ctx.exception))

    def test_main_mismatched_shapes_raises_keine_vergleichbaren_dateien(self):
        with tempfile.TemporaryDirectory() as tmp:
            old_dir = os.path.join(tmp, "old")
            new_dir = os.path.join(tmp, "new")
            os.makedirs(old_dir)
            os.makedirs(new_dir)
            old_array = np.zeros((8, 8, 4), dtype=np.uint8)
            old_array[:, :, :3] = 100
            old_array[:, :, 3] = 255
            new_array = np.zeros((9, 8, 4), dtype=np.uint8)
            new_array[:, :, :3] = 100
            new_array[:, :, 3] = 255
            save_rgba(os.path.join(old_dir, "textur.png"), old_array)
            save_rgba(os.path.join(new_dir, "textur.png"), new_array)
            sheet = os.path.join(tmp, "blatt.png")

            with self.assertRaises(SystemExit) as ctx:
                run_main(old_dir, new_dir, sheet)
            self.assertIn("keine vergleichbaren Dateien", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
