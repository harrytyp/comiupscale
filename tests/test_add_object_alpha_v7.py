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

import add_object_alpha_v7 as mod


def rgb_pixel(value):
    return np.array([[value]], dtype=np.uint8)


def write_rgba(path, arr):
    Image.fromarray(arr.astype(np.uint8), mode="RGBA").save(path)


def write_palette(path, arr):
    image = Image.fromarray(arr.astype(np.uint8), mode="P")
    image.putpalette([i % 256 for i in range(768)])
    image.save(path)


class TestMagentaMask(unittest.TestCase):
    def test_sat_pixel_141_50_121_is_true(self):
        mask = mod.magenta_mask(rgb_pixel((141, 50, 121)))
        self.assertTrue(bool(mask[0, 0]))

    def test_sat_red_boundary_140_is_false(self):
        mask = mod.magenta_mask(rgb_pixel((140, 50, 121)))
        self.assertFalse(bool(mask[0, 0]))

    def test_sat_green_boundary_100_is_false(self):
        mask = mod.magenta_mask(rgb_pixel((141, 100, 121)))
        self.assertFalse(bool(mask[0, 0]))

    def test_sat_blue_boundary_120_is_false(self):
        mask = mod.magenta_mask(rgb_pixel((141, 50, 120)))
        self.assertFalse(bool(mask[0, 0]))

    def test_real_pink_250_154_207_alone_is_false(self):
        mask = mod.magenta_mask(rgb_pixel((250, 154, 207)))
        self.assertFalse(bool(mask[0, 0]))

    def test_blend_only_colour_is_true_within_radius_of_sat(self):
        rgb = np.full((25, 25, 3), (10, 20, 30), dtype=np.uint8)
        rgb[2, 2] = (141, 50, 121)
        rgb[2, 4] = (140, 100, 135)
        rgb[22, 22] = (140, 100, 135)
        mask = mod.magenta_mask(rgb)
        self.assertTrue(bool(mask[2, 2]))
        self.assertTrue(bool(mask[2, 4]))
        self.assertFalse(bool(mask[22, 22]))

    def test_blend_only_colour_alone_is_false(self):
        rgb = np.full((5, 5, 3), (140, 100, 135), dtype=np.uint8)
        mask = mod.magenta_mask(rgb)
        self.assertFalse(bool(mask.any()))

    def test_pixel_200_80_180_satisfies_sat_thresholds(self):
        mask = mod.magenta_mask(rgb_pixel((200, 80, 180)))
        self.assertTrue(bool(mask[0, 0]))


class TestNear(unittest.TestCase):
    def test_radius_one_dilates_center_to_cross(self):
        mask = np.zeros((5, 5), dtype=bool)
        mask[2, 2] = True
        out = mod._near(mask, 1)
        self.assertEqual(out.shape, mask.shape)
        self.assertEqual(out.dtype, bool)
        self.assertEqual(int(out.sum()), 5)
        self.assertTrue(bool(out[2, 2]))
        self.assertTrue(bool(out[1, 2]))
        self.assertTrue(bool(out[3, 2]))
        self.assertTrue(bool(out[2, 1]))
        self.assertTrue(bool(out[2, 3]))
        self.assertFalse(bool(out[0, 0]))
        self.assertFalse(bool(out[1, 1]))

    def test_radius_zero_returns_unchanged_copy(self):
        mask = np.zeros((3, 4), dtype=bool)
        mask[1, 2] = True
        out = mod._near(mask, 0)
        self.assertIsNot(out, mask)
        self.assertTrue(np.array_equal(out, mask))
        self.assertEqual(out.dtype, bool)
        self.assertEqual(out.shape, mask.shape)

    def test_does_not_modify_input(self):
        mask = np.zeros((5, 5), dtype=bool)
        mask[2, 2] = True
        before = mask.copy()
        out = mod._near(mask, 1)
        self.assertTrue(np.array_equal(mask, before))
        self.assertEqual(int(mask.sum()), 1)
        self.assertEqual(int(out.sum()), 5)


class TestMaskFromSource(unittest.TestCase):
    def test_missing_path_returns_none(self):
        self.assertIsNone(mod.mask_from_source(None, (4, 4)))
        self.assertIsNone(mod.mask_from_source("", (4, 4)))
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(mod.mask_from_source(os.path.join(tmp, "fehlt.png"), (4, 4)))

    def test_palette_border_majority_255_is_background(self):
        a = np.full((4, 4), 7, dtype=np.uint8)
        a[0, :] = 255
        a[-1, :] = 255
        a[:, 0] = 255
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "source_p.png")
            write_palette(path, a)
            mask = mod.mask_from_source(path, (4, 4))
        self.assertIsNotNone(mask)
        self.assertEqual(mask.shape, (4, 4))
        self.assertEqual(int(mask[0, 0]), 0)
        self.assertEqual(int(mask[0, 3]), 0)
        self.assertEqual(int(mask[3, 3]), 0)
        self.assertEqual(int(mask[2, 2]), 255)
        self.assertEqual(int(mask[1, 3]), 255)

    def test_rgba_source_uses_alpha_threshold(self):
        a = np.zeros((4, 4, 4), dtype=np.uint8)
        a[:, :, :3] = (10, 20, 30)
        a[:, :2, 3] = 0
        a[:, 2:, 3] = 255
        a[0, 2, 3] = 128
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "source_a.png")
            Image.fromarray(a, mode="RGBA").save(path)
            mask = mod.mask_from_source(path, (4, 4))
        self.assertIsNotNone(mask)
        self.assertEqual(int(mask[0, 0]), 0)
        self.assertEqual(int(mask[0, 1]), 0)
        self.assertEqual(int(mask[0, 2]), 0)
        self.assertEqual(int(mask[0, 3]), 255)

    def test_rgb_source_marks_sat_magenta_transparent(self):
        a = np.full((4, 4, 3), (141, 50, 121), dtype=np.uint8)
        a[0, 0] = (10, 20, 30)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "source_rgb.png")
            Image.fromarray(a, mode="RGB").save(path)
            mask = mod.mask_from_source(path, (4, 4))
        self.assertIsNotNone(mask)
        self.assertEqual(int(mask[0, 0]), 255)
        self.assertEqual(int(mask[1, 1]), 0)
        self.assertEqual(int(mask[3, 3]), 0)

    def test_result_shape_matches_requested_size(self):
        a = np.full((4, 4, 3), (10, 20, 30), dtype=np.uint8)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "source_rgb.png")
            Image.fromarray(a, mode="RGB").save(path)
            mask = mod.mask_from_source(path, (6, 8))
        self.assertIsNotNone(mask)
        self.assertEqual(mask.shape, (8, 6))
        self.assertEqual(mask.dtype, np.uint8)


class TestProcess(unittest.TestCase):
    def tempdir(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        return tmp.name

    def magenta_image(self, path):
        arr = np.full((4, 4, 4), (10, 20, 30, 255), dtype=np.uint8)
        arr[1, 1] = (141, 50, 121, 255)
        write_rgba(path, arr)

    def test_dry_run_reports_and_leaves_file_byte_identical(self):
        tmp = self.tempdir()
        path = os.path.join(tmp, "asset.png")
        self.magenta_image(path)
        with open(path, "rb") as fh:
            before = fh.read()
        report = mod.process(path, apply_changes=False)
        with open(path, "rb") as fh:
            after = fh.read()
        self.assertEqual(report["status"], "dry-run")
        self.assertFalse(report["src_mask"])
        self.assertEqual(report["file"], "asset.png")
        self.assertEqual(report["size"], "4x4")
        self.assertEqual(report["magenta_pixel"], 1)
        self.assertEqual(report["davon_opak"], 1)
        self.assertEqual(report["opak_vorher"], 16)
        self.assertEqual(report["opak_nachher"], 15)
        self.assertEqual(report["pixel_geaendert"], 1)
        self.assertEqual(report["andere_toene_geaendert"], 0)
        self.assertEqual(after, before)

    def test_report_contains_expected_keys(self):
        tmp = self.tempdir()
        path = os.path.join(tmp, "asset.png")
        self.magenta_image(path)
        report = mod.process(path, apply_changes=False)
        self.assertEqual(
            set(report.keys()),
            {
                "file",
                "size",
                "src_mask",
                "magenta_pixel",
                "davon_opak",
                "opak_vorher",
                "opak_nachher",
                "pixel_geaendert",
                "andere_toene_geaendert",
                "status",
            },
        )

    def test_apply_true_writes_and_removes_magenta_alpha(self):
        tmp = self.tempdir()
        path = os.path.join(tmp, "asset.png")
        self.magenta_image(path)
        report = mod.process(path, apply_changes=True)
        self.assertEqual(report["status"], "geschrieben")
        self.assertEqual(report["davon_opak"], 1)
        self.assertEqual(report["pixel_geaendert"], 1)
        self.assertEqual(report["andere_toene_geaendert"], 0)
        with Image.open(path) as image:
            self.assertEqual(image.mode, "RGBA")
            arr = np.array(image)
        self.assertEqual(int(arr[1, 1, 3]), 0)
        self.assertEqual(int(arr[0, 0, 3]), 255)

    def test_image_without_magenta_is_sauber(self):
        tmp = self.tempdir()
        path = os.path.join(tmp, "clean.png")
        arr = np.full((4, 4, 4), (10, 20, 30, 255), dtype=np.uint8)
        write_rgba(path, arr)
        with open(path, "rb") as fh:
            before = fh.read()
        report = mod.process(path, apply_changes=True)
        with open(path, "rb") as fh:
            after = fh.read()
        self.assertEqual(report["status"], "sauber")
        self.assertEqual(report["magenta_pixel"], 0)
        self.assertEqual(report["pixel_geaendert"], 0)
        self.assertEqual(report["andere_toene_geaendert"], 0)
        self.assertEqual(after, before)

    def test_palette_source_sets_src_mask_and_center_keeps_alpha(self):
        tmp = self.tempdir()
        path = os.path.join(tmp, "asset.png")
        src_path = os.path.join(tmp, "source.png")
        arr = np.full((3, 3, 4), (10, 20, 30, 200), dtype=np.uint8)
        write_rgba(path, arr)
        palette = np.full((3, 3), 255, dtype=np.uint8)
        palette[1, 1] = 7
        write_palette(src_path, palette)
        report = mod.process(path, src_path, apply_changes=False)
        self.assertTrue(report["src_mask"])
        self.assertEqual(report["opak_vorher"], 9)
        self.assertEqual(report["opak_nachher"], 1)
        self.assertEqual(report["pixel_geaendert"], 8)
        self.assertEqual(report["andere_toene_geaendert"], 8)
        self.assertEqual(report["status"], "ABBRUCH: fremde Pixel betroffen")


if __name__ == "__main__":
    unittest.main()
