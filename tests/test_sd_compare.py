#!/usr/bin/env python3
"""Selbsttest fuer harness/sd_compare.py (stdlib unittest).

Aufruf:  ./venv/bin/python3 tests/test_sd_compare.py

Legt alle Bilder und Ausgaben in tempfile.TemporaryDirectory() an und oeffnet
keine echten Raumbilder.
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

import sd_compare as mod  # noqa: E402


def write_pair(folder, name="probe"):
    """Zwei 64x48-PNGs mit klarer Struktur: weicher Verlauf mit Block rechts."""
    sd = np.zeros((48, 64, 3), dtype=np.uint8)
    for y in range(48):
        for x in range(64):
            if x < 32:
                sd[y, x] = (20 + y * 2, 60 + x, 100)
            else:
                sd[y, x] = (200, 40 + y * 3, 180 - x)
    hd = sd.copy()
    sd_path = os.path.join(folder, f"{name}_sd.png")
    hd_path = os.path.join(folder, f"{name}_hd.png")
    Image.fromarray(sd).save(sd_path)
    Image.fromarray(hd).save(hd_path)
    return sd_path, hd_path


class ConstantsTest(unittest.TestCase):
    def test_constants(self):
        self.assertEqual(mod.TILE, 128)
        self.assertEqual(mod.STRUCT_STD, 8.0)
        self.assertEqual(mod.EMPTY_STD, 3.0)
        self.assertEqual(mod.LOCAL_LIMIT, 4)


class EdgeTest(unittest.TestCase):
    def test_edge_constant_image_has_no_true(self):
        img = np.full((32, 32, 3), 100, dtype=np.uint8)
        result = mod.edge(img)
        self.assertEqual(result.shape, (32, 32))
        self.assertFalse(bool(result.any()))

    def test_edge_vertical_step_only_at_boundary(self):
        img = np.zeros((32, 64, 3), dtype=np.uint8)
        img[:, 32:] = 255
        result = mod.edge(img, thr=28.0)
        self.assertTrue(bool(result[10, 31]))
        self.assertTrue(bool(result[10, 32]))
        self.assertFalse(bool(result[10, 5]))
        self.assertFalse(bool(result[10, 50]))
        self.assertFalse(bool(result[0, 5]))

    def test_edge_threshold_is_monotonic(self):
        img = np.zeros((32, 64, 3), dtype=np.uint8)
        img[:, 32:] = 255
        counts = [int(mod.edge(img, thr=t).sum()) for t in (1.0, 28.0, 100.0, 300.0)]
        self.assertTrue(counts[0] >= counts[1] >= counts[2] >= counts[3])
        self.assertGreater(counts[0], 0)


class ComparePairTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = self._tmp.name
        self.sd_path, self.hd_path = write_pair(self.tmp)
        self.outdir = os.path.join(self.tmp, "out")

    def call(self, name="probe"):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            row = mod.compare_pair(self.sd_path, self.hd_path, self.outdir, name)
        return row

    def test_compare_pair_writes_images_and_returns_row(self):
        row = self.call()
        self.assertTrue(os.path.isfile(os.path.join(self.outdir, "probe_sd_ab.png")))
        self.assertTrue(os.path.isfile(os.path.join(self.outdir, "probe_sd_mark.png")))
        self.assertTrue(os.path.isfile(os.path.join(self.outdir, "sd_befunde.csv")))
        self.assertIsInstance(row, dict)

    def test_compare_pair_row_has_csv_keys(self):
        row = self.call()
        expected = {"name", "versatz", "guete", "fehlt", "verrutscht", "abweichend"}
        self.assertEqual(set(row.keys()), expected)
        self.assertEqual(row["name"], "probe")

    def test_compare_pair_csv_appends_rows_and_header_once(self):
        self.call("probe")
        csv_path = os.path.join(self.outdir, "sd_befunde.csv")
        with open(csv_path, encoding="utf-8") as f:
            lines = f.read().splitlines()
        self.assertEqual(len(lines), 2)
        self.assertEqual(lines[0], "name;versatz;guete;fehlt%;verrutscht%;abweichend%")
        self.assertTrue(lines[1].startswith("probe;"))

        self.call("probe2")
        with open(csv_path, encoding="utf-8") as f:
            lines = f.read().splitlines()
        self.assertEqual(len(lines), 3)
        self.assertEqual(lines.count("name;versatz;guete;fehlt%;verrutscht%;abweichend%"), 1)
        self.assertTrue(lines[2].startswith("probe2;"))
        self.assertEqual(len(lines[1].split(";")), 6)
        self.assertEqual(len(lines[2].split(";")), 6)


class MainTest(unittest.TestCase):
    def run_main(self, argv, compare_pair=None):
        out = io.StringIO()
        with mock.patch.object(sys, "argv", argv), \
                contextlib.redirect_stdout(out):
            if compare_pair is None:
                rc = mod.main()
            else:
                with mock.patch.object(mod, "compare_pair", compare_pair) as cp:
                    rc = mod.main()
                return rc, cp, out.getvalue()
        return rc, None, out.getvalue()

    def test_main_without_arguments_returns_1(self):
        rc, cp, _ = self.run_main(["sd_compare.py"], compare_pair=mock.Mock())
        self.assertEqual(rc, 1)

    def test_main_with_three_argv_entries_returns_1(self):
        rc, cp, _ = self.run_main(["sd_compare.py", "sd.ppm", "hd.ppm"],
                                  compare_pair=mock.Mock())
        self.assertEqual(rc, 1)

    def test_main_with_name_passes_name_and_returns_0(self):
        sd_path = "/tmp/raum41_f1_sd.ppm"
        hd_path = "/tmp/raum41_f1_hd.ppm"
        outdir = "/tmp/ausgabe"
        cp = mock.Mock()
        rc, cp, _ = self.run_main(
            ["sd_compare.py", sd_path, hd_path, outdir, "eigen"], compare_pair=cp)
        self.assertEqual(rc, 0)
        cp.assert_called_once_with(sd_path, hd_path, outdir, "eigen")

    def test_main_without_name_derives_basename_before_first_dot(self):
        sd_path = "/tmp/raum41_f1_sd.ppm"
        hd_path = "/tmp/raum41_f1_hd.ppm"
        outdir = "/tmp/ausgabe"
        cp = mock.Mock()
        rc, cp, _ = self.run_main(
            ["sd_compare.py", sd_path, hd_path, outdir], compare_pair=cp)
        self.assertEqual(rc, 0)
        cp.assert_called_once_with(sd_path, hd_path, outdir, "raum41_f1_sd")


if __name__ == "__main__":
    unittest.main()
