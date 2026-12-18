#!/usr/bin/env python3
"""Selbsttest fuer harness/sd_pair.py (stdlib unittest).

Aufruf:  ./venv/bin/python3 tests/test_sd_pair.py
Baut kleine PPM/PNG-Bilder in tempfile.TemporaryDirectory(); echte Aufnahmen
unter /opt/data/projects/... werden nicht gelesen.
"""
import contextlib
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HARNESS_DIR = os.path.join(ROOT, "harness")
if HARNESS_DIR not in sys.path:
    sys.path.insert(0, HARNESS_DIR)

import sd_pair  # noqa: E402


def pattern(height, width):
    ys, xs = np.mgrid[0:height, 0:width]
    r = (xs * 37 + ys * 17 + (xs * ys) % 251) % 256
    g = (xs * 11 + ys * 53 + 7) % 256
    b = ((xs ^ ys) * 29 + 3) % 256
    return np.stack([r, g, b], axis=2).astype(np.uint8)


def solid(height, width, value):
    return np.full((height, width, 3), value, dtype=np.uint8)


def save_ppm(path, image):
    Image.fromarray(image).save(path, format="PPM")


def save_png(path, image):
    Image.fromarray(image).save(path, format="PNG")


def run_main(argv):
    buf = io.StringIO()
    with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(buf):
        rc = sd_pair.main()
    return rc, buf.getvalue()


class MatchTests(unittest.TestCase):
    def test_min_quality_is_2_5(self):
        self.assertEqual(sd_pair.MIN_QUALITY, 2.5)

    def test_match_sorted_descending_with_paths_from_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            hd_path = os.path.join(tmp, "hd.ppm")
            sd_low = os.path.join(tmp, "low.ppm")
            sd_high = os.path.join(tmp, "high.ppm")
            save_ppm(hd_path, solid(32, 32, 60))
            save_ppm(sd_low, solid(32, 32, 20))
            save_ppm(sd_high, solid(32, 32, 40))

            def fake_shift(sd_small, hd_small):
                mean = float(sd_small.mean())
                if mean < 30:
                    return 1, -2, 3.0
                return 4, 5, 7.25

            with mock.patch.object(sd_pair, "best_shift", side_effect=fake_shift):
                result = sd_pair.match(hd_path, [sd_low, sd_high])

        self.assertEqual(len(result), 2)
        self.assertEqual(result[0], (7.25, sd_high, 4, 5))
        self.assertEqual(result[1], (3.0, sd_low, 1, -2))
        for entry in result:
            self.assertEqual(len(entry), 4)
            self.assertIsInstance(entry[0], float)
            self.assertIn(entry[1], [sd_low, sd_high])
        self.assertGreaterEqual(result[0][0], result[1][0])

    def test_match_identical_pair_has_zero_shift(self):
        with tempfile.TemporaryDirectory() as tmp:
            hd_path = os.path.join(tmp, "hd.ppm")
            sd_path = os.path.join(tmp, "sd.ppm")
            image = pattern(64, 64)
            save_ppm(hd_path, image)
            save_ppm(sd_path, image)
            result = sd_pair.match(hd_path, [sd_path])

        self.assertEqual(len(result), 1)
        q, path, dx, dy = result[0]
        self.assertEqual(path, sd_path)
        self.assertIsInstance(q, float)
        self.assertEqual(dx, 0)
        self.assertEqual(dy, 0)

    def test_match_uses_quarter_size_for_best_shift(self):
        seen = []

        def fake_load(path):
            if path == "hd":
                return solid(48, 64, 80)
            return solid(48, 64, 40)

        def fake_shift(sd_small, hd_small):
            seen.append((sd_small.shape, hd_small.shape))
            return 0, 0, 4.0

        with mock.patch.object(sd_pair, "load_rgb", side_effect=fake_load):
            with mock.patch.object(sd_pair, "best_shift", side_effect=fake_shift):
                result = sd_pair.match("hd", ["sd"])

        self.assertEqual(len(seen), 1)
        self.assertEqual(seen[0][0], (12, 16, 3))
        self.assertEqual(seen[0][1], (12, 16, 3))
        self.assertEqual(result, [(4.0, "sd", 0, 0)])


class MainArgumentTests(unittest.TestCase):
    def test_main_too_few_arguments_returns_1_and_prints_doc(self):
        rc, out = run_main(["sd_pair.py", "a", "b", "c"])
        self.assertEqual(rc, 1)
        self.assertIn("sd_pair.py", out)

    def test_main_empty_dirs_returns_1_and_reports_no_images(self):
        with tempfile.TemporaryDirectory() as tmp:
            hd_dir = os.path.join(tmp, "hd")
            sd_dir = os.path.join(tmp, "sd")
            out_dir = os.path.join(tmp, "out")
            os.makedirs(hd_dir)
            os.makedirs(sd_dir)
            rc, out = run_main(["sd_pair.py", hd_dir, sd_dir, out_dir, "test"])

        self.assertEqual(rc, 1)
        self.assertIn("keine Bilder", out)


class MainSelectionTests(unittest.TestCase):
    def test_main_count_2_calls_compare_pair_twice(self):
        with tempfile.TemporaryDirectory() as tmp:
            hd_dir = os.path.join(tmp, "hd")
            sd_dir = os.path.join(tmp, "sd")
            out_dir = os.path.join(tmp, "out")
            os.makedirs(hd_dir)
            os.makedirs(sd_dir)
            hd_a = os.path.join(hd_dir, "a.ppm")
            hd_b = os.path.join(hd_dir, "b.ppm")
            sd1 = os.path.join(sd_dir, "s1.png")
            sd2 = os.path.join(sd_dir, "s2.png")
            save_ppm(hd_a, solid(8, 8, 20))
            save_ppm(hd_b, solid(8, 8, 30))
            save_png(sd1, solid(8, 8, 20))
            save_png(sd2, solid(8, 8, 30))

            mapping = {hd_a: sd1, hd_b: sd2}

            def fake_match(hd_path, sd_paths):
                return [(5.0, mapping[hd_path], 0, 0)]

            with mock.patch.object(sd_pair, "match", side_effect=fake_match):
                with mock.patch.object(sd_pair, "compare_pair") as compare:
                    rc, out = run_main(
                        ["sd_pair.py", hd_dir, sd_dir, out_dir, "test", "2"]
                    )

        self.assertEqual(rc, 0)
        self.assertEqual(compare.call_count, 2)
        names = [c.args[3] for c in compare.call_args_list]
        self.assertEqual(names, ["test_f1", "test_f2"])

    def test_main_below_min_quality_skips_compare_pair(self):
        with tempfile.TemporaryDirectory() as tmp:
            hd_path = os.path.join(tmp, "hd.ppm")
            sd_dir = os.path.join(tmp, "sd")
            out_dir = os.path.join(tmp, "out")
            os.makedirs(sd_dir)
            sd_path = os.path.join(sd_dir, "s.png")
            save_ppm(hd_path, solid(8, 8, 20))
            save_png(sd_path, solid(8, 8, 20))

            with mock.patch.object(
                sd_pair, "match", return_value=[(1.25, sd_path, 0, 0)]
            ):
                with mock.patch.object(sd_pair, "compare_pair") as compare:
                    rc, out = run_main(
                        ["sd_pair.py", hd_path, sd_dir, out_dir, "test"]
                    )

        self.assertEqual(rc, 0)
        compare.assert_not_called()
        self.assertIn("keine passende SD-Aufnahme", out)

    def test_main_count_1_stops_after_one_comparison(self):
        with tempfile.TemporaryDirectory() as tmp:
            hd_dir = os.path.join(tmp, "hd")
            sd_dir = os.path.join(tmp, "sd")
            out_dir = os.path.join(tmp, "out")
            os.makedirs(hd_dir)
            os.makedirs(sd_dir)
            hd_a = os.path.join(hd_dir, "a.ppm")
            hd_b = os.path.join(hd_dir, "b.ppm")
            sd1 = os.path.join(sd_dir, "s1.png")
            sd2 = os.path.join(sd_dir, "s2.png")
            for path, value in ((hd_a, 20), (hd_b, 30), (sd1, 20), (sd2, 30)):
                if path.endswith(".png"):
                    save_png(path, solid(8, 8, value))
                else:
                    save_ppm(path, solid(8, 8, value))

            mapping = {hd_a: sd1, hd_b: sd2}

            def fake_match(hd_path, sd_paths):
                return [(6.0, mapping[hd_path], 0, 0)]

            with mock.patch.object(sd_pair, "match", side_effect=fake_match) as match:
                with mock.patch.object(sd_pair, "compare_pair") as compare:
                    rc, out = run_main(
                        ["sd_pair.py", hd_dir, sd_dir, out_dir, "test", "1"]
                    )

        self.assertEqual(rc, 0)
        self.assertEqual(match.call_count, 1)
        self.assertEqual(compare.call_count, 1)
        self.assertEqual(compare.call_args.args[3], "test_f1")

    def test_main_same_sd_file_is_not_used_twice(self):
        with tempfile.TemporaryDirectory() as tmp:
            hd_dir = os.path.join(tmp, "hd")
            sd_dir = os.path.join(tmp, "sd")
            out_dir = os.path.join(tmp, "out")
            os.makedirs(hd_dir)
            os.makedirs(sd_dir)
            hd_a = os.path.join(hd_dir, "a.ppm")
            hd_b = os.path.join(hd_dir, "b.ppm")
            sd1 = os.path.join(sd_dir, "s1.png")
            save_ppm(hd_a, solid(8, 8, 20))
            save_ppm(hd_b, solid(8, 8, 30))
            save_png(sd1, solid(8, 8, 20))

            with mock.patch.object(
                sd_pair, "match", return_value=[(5.0, sd1, 0, 0)]
            ) as match:
                with mock.patch.object(sd_pair, "compare_pair") as compare:
                    rc, out = run_main(
                        ["sd_pair.py", hd_dir, sd_dir, out_dir, "test", "2"]
                    )

        self.assertEqual(rc, 0)
        self.assertEqual(match.call_count, 2)
        self.assertEqual(compare.call_count, 1)
        self.assertEqual(compare.call_args.args[3], "test_f1")

    def test_main_default_count_is_3(self):
        with tempfile.TemporaryDirectory() as tmp:
            hd_dir = os.path.join(tmp, "hd")
            sd_dir = os.path.join(tmp, "sd")
            out_dir = os.path.join(tmp, "out")
            os.makedirs(hd_dir)
            os.makedirs(sd_dir)
            mapping = {}
            for i in range(4):
                hd_path = os.path.join(hd_dir, f"h{i}.ppm")
                sd_path = os.path.join(sd_dir, f"s{i}.png")
                save_ppm(hd_path, solid(8, 8, 20 + i))
                save_png(sd_path, solid(8, 8, 20 + i))
                mapping[hd_path] = sd_path

            def fake_match(hd_path, sd_paths):
                return [(5.0, mapping[hd_path], 0, 0)]

            argv = ["sd_pair.py", hd_dir, sd_dir, out_dir, "test"]
            self.assertEqual(len(argv), 5)
            with mock.patch.object(sd_pair, "match", side_effect=fake_match):
                with mock.patch.object(sd_pair, "compare_pair") as compare:
                    rc, out = run_main(argv)

        self.assertEqual(rc, 0)
        self.assertEqual(compare.call_count, 3)
        names = [c.args[3] for c in compare.call_args_list]
        self.assertEqual(names, ["test_f1", "test_f2", "test_f3"])


if __name__ == "__main__":
    unittest.main()
