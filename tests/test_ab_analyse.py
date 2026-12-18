#!/usr/bin/env python3
import os
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

HARNESS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "harness")
if HARNESS_DIR not in sys.path:
    sys.path.insert(0, HARNESS_DIR)

import ab_analyse


class BlockinessTests(unittest.TestCase):
    def test_blockiness_block_doubled_image_all_true(self):
        base = np.array(
            [[[10, 20, 30], [40, 50, 60]], [[70, 80, 90], [100, 110, 120]]],
            dtype=np.uint8,
        )
        hd = np.repeat(np.repeat(base, 2, axis=0), 2, axis=1)
        mask = ab_analyse.blockiness(hd, 2)
        self.assertEqual(mask.shape, (4, 4))
        self.assertEqual(mask.dtype, bool)
        self.assertTrue(mask.all())

    def test_blockiness_marks_deviating_pixel_false(self):
        base = np.array(
            [[[10, 20, 30], [40, 50, 60]], [[70, 80, 90], [100, 110, 120]]],
            dtype=np.uint8,
        )
        hd = np.repeat(np.repeat(base, 2, axis=0), 2, axis=1)
        hd[3, 3] = (101, 110, 120)
        mask = ab_analyse.blockiness(hd, 2)
        self.assertEqual(np.argwhere(~mask).tolist(), [[3, 3]])

    def test_blockiness_truncates_to_factor_multiple(self):
        base = np.array(
            [[[10, 20, 30], [40, 50, 60]], [[70, 80, 90], [100, 110, 120]]],
            dtype=np.uint8,
        )
        hd = np.repeat(np.repeat(base, 2, axis=0), 2, axis=1)
        hd = np.concatenate([hd, np.zeros((1, 4, 3), dtype=np.uint8)], axis=0)
        mask = ab_analyse.blockiness(hd, 2)
        self.assertEqual(mask.shape, (4, 4))
        self.assertTrue(mask.all())


class BoxesTests(unittest.TestCase):
    def test_boxes_single_block_below_min_area_returns_empty(self):
        mask = np.zeros((3, 3), dtype=bool)
        mask[1, 2] = True
        self.assertEqual(ab_analyse.boxes(mask, min_area=3), [])

    def test_boxes_single_block_min_area_one_returns_rect(self):
        mask = np.zeros((3, 3), dtype=bool)
        mask[1, 2] = True
        self.assertEqual(
            ab_analyse.boxes(mask, min_area=1),
            [(2 * 16, 1 * 16, 16, 16)],
        )

    def test_boxes_two_separate_blocks_larger_first(self):
        mask = np.zeros((5, 5), dtype=bool)
        mask[0, 0] = True
        mask[2, 2] = True
        mask[2, 3] = True
        mask[3, 2] = True
        mask[3, 3] = True
        self.assertEqual(
            ab_analyse.boxes(mask, min_area=1),
            [(2 * 16, 2 * 16, 2 * 16, 2 * 16), (0, 0, 16, 16)],
        )


class SeverityTests(unittest.TestCase):
    def test_severity_without_reliable_ignores_offset(self):
        r = {"ohne_hd": 2.0, "verdeckt": 1.0, "versatz": (0, 0)}
        self.assertEqual(ab_analyse.severity(r, False), 5.0)

    def test_severity_with_reliable_adds_offset(self):
        r = {"ohne_hd": 2.0, "verdeckt": 1.0, "versatz": (3, 1)}
        self.assertEqual(ab_analyse.severity(r, True), 35.0)


class ClassifyTests(unittest.TestCase):
    def _result(self, **overrides):
        r = {"versatz": (0, 0), "ohne_hd": 0.0, "verdeckt": 0.0}
        r.update(overrides)
        return r

    def test_classify_alignment_only_when_reliable(self):
        r = self._result(versatz=(3, 1))
        self.assertEqual(ab_analyse.classify(r, True), "ausrichtung")
        self.assertEqual(ab_analyse.classify(r, False), "nicht_bewertbar")

    def test_classify_alignment_requires_offset_above_two(self):
        r = self._result(versatz=(2, 2))
        self.assertEqual(ab_analyse.classify(r, True), "unauffaellig")
        r = self._result(versatz=(-3, 0))
        self.assertEqual(ab_analyse.classify(r, True), "ausrichtung")

    def test_classify_ohne_hd_at_threshold(self):
        r = self._result(ohne_hd=2.0)
        self.assertEqual(ab_analyse.classify(r, True), "ohne_hd")
        r = self._result(ohne_hd=1.9)
        self.assertEqual(ab_analyse.classify(r, True), "unauffaellig")

    def test_classify_verdeckt_at_threshold(self):
        r = self._result(verdeckt=1.0)
        self.assertEqual(ab_analyse.classify(r, True), "verdeckt")
        r = self._result(verdeckt=0.9)
        self.assertEqual(ab_analyse.classify(r, True), "unauffaellig")

    def test_classify_unauffaellig_and_nicht_bewertbar(self):
        r = self._result()
        self.assertEqual(ab_analyse.classify(r, True), "unauffaellig")
        self.assertEqual(ab_analyse.classify(r, False), "nicht_bewertbar")

    def test_classify_combines_hits_with_comma(self):
        r = self._result(versatz=(3, 0), ohne_hd=2.0, verdeckt=1.0)
        self.assertEqual(
            ab_analyse.classify(r, True),
            "ausrichtung,ohne_hd,verdeckt",
        )


class AnalyseTests(unittest.TestCase):
    def test_analyse_synthetic_ppms_returns_expected_structure(self):
        with tempfile.TemporaryDirectory() as tmp:
            ref_path = os.path.join(tmp, "raum_ref.ppm")
            hd_path = os.path.join(tmp, "raum_hd.ppm")
            ref_arr = np.full((32, 32, 3), (30, 60, 90), dtype=np.uint8)
            hd_arr = np.full((64, 64, 3), (30, 60, 90), dtype=np.uint8)
            Image.fromarray(ref_arr).save(ref_path)
            Image.fromarray(hd_arr).save(hd_path)

            result, mark, ref, hd_al = ab_analyse.analyse(ref_path, hd_path)

        self.assertEqual(
            set(result.keys()),
            {
                "versatz",
                "guete",
                "ohne_hd",
                "verdeckt",
                "markiert",
                "rueck",
                "ohne_boxes",
                "verdeckt_boxes",
            },
        )
        self.assertEqual(mark.shape, (64, 64))
        self.assertEqual(mark.dtype, np.uint8)
        self.assertEqual(ref.shape, (32, 32, 3))
        self.assertEqual(hd_al.shape, (64, 64, 3))
        self.assertEqual(result["versatz"], (0, 0))
        self.assertEqual(result["ohne_hd"], 0.0)
        self.assertEqual(result["verdeckt"], 0.0)
        self.assertFalse(mark.any())


if __name__ == "__main__":
    unittest.main()
