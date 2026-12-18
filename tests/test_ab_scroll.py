#!/usr/bin/env python3
import os
import sys
import tempfile
import unittest
from unittest import mock

HARNESS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "harness")
if HARNESS_DIR not in sys.path:
    sys.path.insert(0, HARNESS_DIR)

import numpy as np
from PIL import Image

import ab_scroll


HEADER = "raum;bilder;versatz_max;drift_x;drift_y;ohne_hd_max;ohne_hd_mit;kanten_max"


def make_pattern(height, width, seed=7):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 256, size=(height, width, 3), dtype=np.uint8)


def save_ppm(path, image):
    Image.fromarray(image).save(path, format="PPM")


class RoomOfTests(unittest.TestCase):
    def test_room_of_extracts_number_from_ref_and_hd_names(self):
        cases = [
            ("ref_raum41_a.ppm", 41),
            ("hd_raum9_x.ppm", 9),
            ("ref_raum82_h12.ppm", 82),
        ]
        for name, expected in cases:
            with self.subTest(name=name):
                self.assertEqual(ab_scroll.room_of(name), expected)

    def test_room_of_returns_minus_one_without_pattern(self):
        for name in ["ohne_nummer.ppm", "ref_room41.ppm", "a.ppm", ""]:
            with self.subTest(name=name):
                self.assertEqual(ab_scroll.room_of(name), -1)


class FrameNoTests(unittest.TestCase):
    def test_frame_no_extracts_leading_letter_and_digits(self):
        cases = [
            ("h00060.ppm", 60),
            ("ref/r00030.ppm", 30),
            ("/tmp/ref/h5.ppm", 5),
        ]
        for name, expected in cases:
            with self.subTest(name=name):
                self.assertEqual(ab_scroll.frame_no(name), expected)

    def test_frame_no_returns_zero_without_leading_letter_and_digits(self):
        for name in ["ref.ppm", "123.ppm", ".ppm", "r.ppm"]:
            with self.subTest(name=name):
                self.assertEqual(ab_scroll.frame_no(name), 0)

    def test_frame_no_uses_basename_only(self):
        self.assertEqual(ab_scroll.frame_no("/tmp/ref/h00060.ppm"), ab_scroll.frame_no("h00060.ppm"))
        self.assertEqual(ab_scroll.frame_no("/tmp/ref/h00060.ppm"), 60)
        self.assertEqual(ab_scroll.frame_no("/tmp/ref/r00030.ppm"), ab_scroll.frame_no("r00030.ppm"))


class AnalysePairTests(unittest.TestCase):
    def test_analyse_pair_identical_images_has_zero_shift_and_valid_ranges(self):
        image = make_pattern(24, 32)
        with tempfile.TemporaryDirectory() as tmp:
            ref_path = os.path.join(tmp, "r00010_raum41.ppm")
            hd_path = os.path.join(tmp, "h00010_raum41.ppm")
            save_ppm(ref_path, image)
            save_ppm(hd_path, image)
            metrics, images = ab_scroll.analyse_pair(ref_path, hd_path)

        self.assertEqual(metrics["dx"], 0)
        self.assertEqual(metrics["dy"], 0)
        self.assertGreaterEqual(metrics["ohne_hd"], 0.0)
        self.assertLessEqual(metrics["ohne_hd"], 100.0)
        self.assertGreaterEqual(metrics["kanten"], 0.0)
        self.assertLessEqual(metrics["kanten"], 100.0)
        self.assertIsInstance(metrics["ohne_hd"], float)
        self.assertIsInstance(metrics["kanten"], float)

        ref_up, hd, diff, nohd_full = images
        self.assertEqual(ref_up.shape, hd.shape)
        self.assertEqual(diff.shape, hd.shape)
        self.assertEqual(nohd_full.shape, hd.shape[:2])
        self.assertEqual(nohd_full.dtype, np.bool_)

    def test_analyse_pair_upscales_ref_to_hd_height_and_width(self):
        ref_image = make_pattern(12, 16, seed=3)
        hd_image = make_pattern(24, 32, seed=4)
        with tempfile.TemporaryDirectory() as tmp:
            ref_path = os.path.join(tmp, "r00020_raum41.ppm")
            hd_path = os.path.join(tmp, "h00020_raum41.ppm")
            save_ppm(ref_path, ref_image)
            save_ppm(hd_path, hd_image)
            _, images = ab_scroll.analyse_pair(ref_path, hd_path)

        ref_up, hd, _, _ = images
        self.assertEqual(ref_up.shape[:2], hd.shape[:2])
        self.assertEqual(ref_up.shape, (24, 32, 3))

    def test_analyse_pair_shifted_hd_differs_from_unshifted(self):
        image = make_pattern(24, 32, seed=11)
        shifted_image = np.roll(image, 4, axis=1)
        with tempfile.TemporaryDirectory() as tmp:
            ref_path = os.path.join(tmp, "r00030_raum41.ppm")
            plain_path = os.path.join(tmp, "h00030_raum41.ppm")
            moved_path = os.path.join(tmp, "h00031_raum41.ppm")
            save_ppm(ref_path, image)
            save_ppm(plain_path, image)
            save_ppm(moved_path, shifted_image)
            plain, _ = ab_scroll.analyse_pair(ref_path, plain_path)
            moved, _ = ab_scroll.analyse_pair(ref_path, moved_path)

        offset_or_quality_changed = (
            moved["dx"] != 0
            or moved["dy"] != 0
            or moved["guete"] != plain["guete"]
        )
        self.assertTrue(offset_or_quality_changed)


class MainTests(unittest.TestCase):
    def test_main_with_fewer_than_four_arguments_returns_one_and_skips_analysis(self):
        with mock.patch.object(ab_scroll.sys, "argv", ["ab_scroll.py", "ref", "hd"]), \
                mock.patch.object(ab_scroll, "analyse_pair") as analyse:
            self.assertEqual(ab_scroll.main(), 1)
            analyse.assert_not_called()

    def test_main_with_empty_dirs_returns_one_and_prints_keine_paare(self):
        with tempfile.TemporaryDirectory() as tmp:
            refdir = os.path.join(tmp, "ref")
            hddir = os.path.join(tmp, "hd")
            csv = os.path.join(tmp, "out.csv")
            os.mkdir(refdir)
            os.mkdir(hddir)
            argv = ["ab_scroll.py", refdir, hddir, csv]
            with mock.patch.object(ab_scroll.sys, "argv", argv), \
                    mock.patch("builtins.print") as printed:
                self.assertEqual(ab_scroll.main(), 1)

            output = " ".join(str(arg) for call in printed.call_args_list for arg in call.args)
            self.assertIn("keine Paare", output)
            self.assertFalse(os.path.exists(csv))

    def test_main_with_matching_ppm_pair_writes_csv_header_and_row(self):
        image = make_pattern(24, 32, seed=5)
        with tempfile.TemporaryDirectory() as tmp:
            refdir = os.path.join(tmp, "ref")
            hddir = os.path.join(tmp, "hd")
            os.mkdir(refdir)
            os.mkdir(hddir)
            name = "r00040_raum41.ppm"
            save_ppm(os.path.join(refdir, name), image)
            save_ppm(os.path.join(hddir, name), image)
            csv = os.path.join(tmp, "out.csv")
            argv = ["ab_scroll.py", refdir, hddir, csv]
            with mock.patch.object(ab_scroll.sys, "argv", argv):
                self.assertEqual(ab_scroll.main(), 0)

            with open(csv, encoding="utf-8") as handle:
                lines = handle.read().splitlines()
            self.assertEqual(lines[0], HEADER)
            self.assertEqual(len(lines), 2)
            self.assertTrue(lines[1].startswith("41;1;"))

    def test_main_with_patched_analysis_and_videodir_calls_montage(self):
        with tempfile.TemporaryDirectory() as tmp:
            refdir = os.path.join(tmp, "ref")
            hddir = os.path.join(tmp, "hd")
            videodir = os.path.join(tmp, "video")
            os.mkdir(refdir)
            os.mkdir(hddir)
            name = "r00050_raum41.ppm"
            save_ppm(os.path.join(refdir, name), make_pattern(24, 32))
            save_ppm(os.path.join(hddir, name), make_pattern(24, 32))
            csv = os.path.join(tmp, "out.csv")
            metrics = dict(dx=0, dy=0, guete=10.0, ohne_hd=0.0, kanten=0.0)
            images = (np.zeros((24, 32, 3), dtype=np.uint8),) * 4
            argv = ["ab_scroll.py", refdir, hddir, csv, videodir]
            with mock.patch.object(ab_scroll.sys, "argv", argv), \
                    mock.patch.object(ab_scroll, "analyse_pair", return_value=(metrics, images)) as analyse, \
                    mock.patch.object(ab_scroll, "montage") as montage:
                self.assertEqual(ab_scroll.main(), 0)
                analyse.assert_called_once()
                montage.assert_called_once()

            self.assertTrue(os.path.isdir(videodir))
            self.assertTrue(os.path.exists(csv))


if __name__ == "__main__":
    unittest.main()
